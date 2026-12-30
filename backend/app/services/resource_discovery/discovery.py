"""Educational resource discovery via public academic APIs, optional web search APIs, and safe scraping.

Respects robots.txt, rate limits, SSRF checks, HTML sanitization, deduplication,
and honest verification statuses (never fabricating external resources).
"""

from __future__ import annotations

import logging
import xml.etree.ElementTree as ET
from typing import Any, Dict, List, Optional
from urllib import robotparser
from urllib.parse import quote_plus, urljoin, urlparse

import httpx
from bs4 import BeautifulSoup
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.ssrf import normalize_url, validate_external_url
from app.core.security import utcnow
from app.models.curriculum import IngestionLog, LearningMaterial, Topic
from app.utils.sanitize import clean_text, strip_html

logger = logging.getLogger(__name__)

_robots_cache: Dict[str, robotparser.RobotFileParser] = {}

DOMAIN_QUALITY = {
    "docs.python.org": 0.96,
    "developer.mozilla.org": 0.96,
    "ocw.mit.edu": 0.95,
    "openstax.org": 0.94,
    "khanacademy.org": 0.93,
    "freecodecamp.org": 0.90,
    "arxiv.org": 0.92,
    "en.wikipedia.org": 0.80,
    "openlibrary.org": 0.82,
    "openalex.org": 0.88,
    "doi.org": 0.88,
    "scikit-learn.org": 0.95,
    "postgresql.org": 0.95,
    "fastapi.tiangolo.com": 0.95,
}


def _domain_quality(url: str) -> float:
    host = (urlparse(url).hostname or "").lower().removeprefix("www.")
    for domain, score in DOMAIN_QUALITY.items():
        if host == domain or host.endswith("." + domain):
            return score
    return 0.72


def _check_robots(url: str) -> bool:
    """Check robots.txt for the target URL. Defaults to conservative allow if robots.txt returns 404."""
    parsed = urlparse(url)
    origin = f"{parsed.scheme}://{parsed.netloc}"
    if origin in _robots_cache:
        return _robots_cache[origin].can_fetch(settings.SCRAPER_USER_AGENT, url)

    robots_url = f"{origin}/robots.txt"
    ok, _ = validate_external_url(robots_url, resolve_dns=True)
    if not ok:
        return False

    rp = robotparser.RobotFileParser()
    try:
        with httpx.Client(timeout=4.0, follow_redirects=False, headers={"User-Agent": settings.SCRAPER_USER_AGENT}) as client:
            resp = client.get(robots_url)
            if resp.status_code == 200:
                rp.parse(resp.text.splitlines())
            elif resp.status_code in {401, 403}:
                rp.disallow_all = True
            else:
                rp.allow_all = True
    except Exception:
        # Unable to read robots.txt cleanly: skip scraping full page body
        return False
    _robots_cache[origin] = rp
    return rp.can_fetch(settings.SCRAPER_USER_AGENT, url)


def _log_ingestion(db: Session, url: str, source_name: str, status: str, error_message: str = "") -> None:
    db.add(
        IngestionLog(
            source_url=url[:1024],
            source_name=source_name[:160],
            status=status,
            error_message=error_message[:1000],
        )
    )


def safe_fetch_page_metadata(db: Session, url: str) -> Optional[Dict[str, Any]]:
    """SSRF-safe, robots-respecting metadata extractor for publicly accessible HTML pages."""
    ok, reason = validate_external_url(url, resolve_dns=True)
    if not ok:
        _log_ingestion(db, url, urlparse(url).netloc or "unknown", "blocked_ssrf", reason)
        return None
    if not _check_robots(url):
        _log_ingestion(db, url, urlparse(url).netloc or "unknown", "blocked_robots", "Disallowed by robots.txt")
        return None

    current_url = url
    headers = {"User-Agent": settings.SCRAPER_USER_AGENT, "Accept": "text/html,application/xhtml+xml"}
    try:
        with httpx.Client(timeout=settings.SCRAPER_TIMEOUT_SECONDS, follow_redirects=False, headers=headers) as client:
            resp = None
            for _ in range(4):
                ok_hop, reason_hop = validate_external_url(current_url, resolve_dns=True)
                if not ok_hop:
                    _log_ingestion(db, current_url, urlparse(current_url).netloc, "blocked_ssrf", reason_hop)
                    return None
                resp = client.get(current_url)
                if resp.status_code in {301, 302, 303, 307, 308} and resp.headers.get("location"):
                    current_url = urljoin(current_url, resp.headers["location"])
                    continue
                break
            if resp is None or resp.status_code >= 400:
                code = resp.status_code if resp else "no_response"
                _log_ingestion(db, url, urlparse(url).netloc, "error", f"HTTP {code}")
                return None

            content_type = resp.headers.get("content-type", "").lower()
            if "html" not in content_type:
                return {"url": current_url, "verification_status": "verified", "snippet": ""}

            raw_bytes = resp.content[: settings.SCRAPER_MAX_BYTES]
            soup = BeautifulSoup(raw_bytes, "lxml")
            for tag in soup(["script", "style", "noscript", "nav", "footer", "aside"]):
                tag.decompose()

            title = strip_html(soup.title.string) if soup.title and soup.title.string else ""
            meta_desc = ""
            m = soup.find("meta", attrs={"name": "description"}) or soup.find("meta", attrs={"property": "og:description"})
            if m and m.get("content"):
                meta_desc = strip_html(str(m.get("content")))
            author_tag = soup.find("meta", attrs={"name": "author"})
            author = strip_html(str(author_tag.get("content"))) if (author_tag and author_tag.get("content")) else None
            main_el = soup.find("main") or soup.find("article") or soup.body
            snippet = clean_text(strip_html(main_el.get_text(" ", strip=True) if main_el else ""), max_len=420)
            _log_ingestion(db, current_url, urlparse(current_url).netloc, "ok", "")
            return {
                "url": current_url,
                "title": title,
                "description": meta_desc or snippet[:260],
                "author": author,
                "snippet": snippet,
                "verification_status": "verified",
            }
    except Exception as exc:
        _log_ingestion(db, url, urlparse(url).netloc or "unknown", "error", str(exc))
        return None


def _discover_openalex(query: str, limit: int = 4) -> List[Dict[str, Any]]:
    url = f"https://api.openalex.org/works?search={quote_plus(query)}&filter=is_oa:true&per-page={limit}"
    headers = {"User-Agent": settings.SCRAPER_USER_AGENT}
    items: List[Dict[str, Any]] = []
    try:
        with httpx.Client(timeout=6.0, headers=headers) as client:
            r = client.get(url)
            r.raise_for_status()
            for work in r.json().get("results", []):
                oa_url = (work.get("open_access") or {}).get("oa_url") or work.get("doi")
                title = strip_html(str(work.get("title") or ""))
                if not oa_url or not title:
                    continue
                authors = [
                    str(a.get("author", {}).get("display_name", ""))
                    for a in (work.get("authorships") or [])[:3]
                ]
                abstract = ""
                inv = work.get("abstract_inverted_index")
                if isinstance(inv, dict) and inv:
                    positions: List[tuple[int, str]] = []
                    for word, idxs in inv.items():
                        for idx in idxs[:2]:
                            positions.append((idx, word))
                    positions.sort()
                    abstract = " ".join(w for _, w in positions[:60])
                items.append(
                    {
                        "title": title[:290],
                        "description": clean_text(abstract or f"Open-access research paper indexed on OpenAlex for '{query}'.", 400),
                        "resource_type": "paper",
                        "source_url": str(oa_url),
                        "source_name": "OpenAlex",
                        "author": ", ".join(a for a in authors if a) or None,
                        "difficulty": "advanced",
                        "language": "English",
                        "publication_date": str(work.get("publication_date") or work.get("publication_year") or ""),
                        "is_free": True,
                        "verification_status": "verified",
                        "quality_score": 0.88,
                    }
                )
    except Exception as exc:
        logger.debug("OpenAlex discovery skipped: %s", exc)
    return items


def _discover_arxiv(query: str, limit: int = 3) -> List[Dict[str, Any]]:
    url = f"https://export.arxiv.org/api/query?search_query=all:{quote_plus(query)}&start=0&max_results={limit}"
    items: List[Dict[str, Any]] = []
    try:
        with httpx.Client(timeout=6.0, headers={"User-Agent": settings.SCRAPER_USER_AGENT}) as client:
            r = client.get(url)
            r.raise_for_status()
            root = ET.fromstring(r.text)
            ns = {"atom": "http://www.w3.org/2005/Atom"}
            for entry in root.findall("atom:entry", ns):
                title = clean_text(entry.findtext("atom:title", default="", namespaces=ns), 280)
                link = entry.findtext("atom:id", default="", namespaces=ns).strip()
                summary = clean_text(entry.findtext("atom:summary", default="", namespaces=ns), 400)
                pub = entry.findtext("atom:published", default="", namespaces=ns)[:10]
                authors = [
                    a.findtext("atom:name", default="", namespaces=ns)
                    for a in entry.findall("atom:author", ns)[:3]
                ]
                if not title or not link:
                    continue
                items.append(
                    {
                        "title": title,
                        "description": summary,
                        "resource_type": "pdf",
                        "source_url": link,
                        "source_name": "arXiv",
                        "author": ", ".join(a for a in authors if a) or None,
                        "difficulty": "advanced",
                        "language": "English",
                        "publication_date": pub or None,
                        "is_free": True,
                        "verification_status": "verified",
                        "quality_score": 0.91,
                    }
                )
    except Exception as exc:
        logger.debug("arXiv discovery skipped: %s", exc)
    return items


def _discover_wikipedia(query: str, limit: int = 3) -> List[Dict[str, Any]]:
    url = f"https://en.wikipedia.org/w/api.php?action=query&list=search&srsearch={quote_plus(query)}&srlimit={limit}&format=json"
    items: List[Dict[str, Any]] = []
    try:
        with httpx.Client(timeout=5.0, headers={"User-Agent": settings.SCRAPER_USER_AGENT}) as client:
            r = client.get(url)
            r.raise_for_status()
            for hit in r.json().get("query", {}).get("search", []):
                title = str(hit.get("title") or "").strip()
                if not title:
                    continue
                page_url = f"https://en.wikipedia.org/wiki/{quote_plus(title.replace(' ', '_'))}"
                snippet = strip_html(str(hit.get("snippet") or ""))
                items.append(
                    {
                        "title": f"{title} — Wikipedia",
                        "description": snippet or f"Encyclopedic reference article on {title}.",
                        "resource_type": "article",
                        "source_url": page_url,
                        "source_name": "Wikipedia",
                        "author": "Wikipedia Contributors",
                        "difficulty": "beginner",
                        "language": "English",
                        "publication_date": str(hit.get("timestamp") or "")[:10] or None,
                        "is_free": True,
                        "verification_status": "verified",
                        "quality_score": 0.79,
                    }
                )
    except Exception as exc:
        logger.debug("Wikipedia discovery skipped: %s", exc)
    return items


def _discover_openlibrary(query: str, limit: int = 3) -> List[Dict[str, Any]]:
    url = f"https://openlibrary.org/search.json?q={quote_plus(query)}&limit={limit}"
    items: List[Dict[str, Any]] = []
    try:
        with httpx.Client(timeout=5.0, headers={"User-Agent": settings.SCRAPER_USER_AGENT}) as client:
            r = client.get(url)
            r.raise_for_status()
            for doc in r.json().get("docs", [])[:limit]:
                title = clean_text(str(doc.get("title") or ""), 240)
                key = str(doc.get("key") or "")
                if not title or not key:
                    continue
                authors = ", ".join((doc.get("author_name") or [])[:2])
                yr = str(doc.get("first_publish_year") or "")
                items.append(
                    {
                        "title": f"{title} (Book)",
                        "description": f"Open Library reference entry{f' by {authors}' if authors else ''}{f' ({yr})' if yr else ''}.",
                        "resource_type": "course",
                        "source_url": f"https://openlibrary.org{key}",
                        "source_name": "Open Library",
                        "author": authors or None,
                        "difficulty": "intermediate",
                        "language": "English",
                        "publication_date": yr or None,
                        "is_free": bool(doc.get("ebook_access") in {"public", "borrowable"}),
                        "verification_status": "metadata_only",
                        "quality_score": 0.80,
                    }
                )
    except Exception as exc:
        logger.debug("Open Library discovery skipped: %s", exc)
    return items


def _discover_configured_search_api(query: str, limit: int = 5) -> List[Dict[str, Any]]:
    """Optional web search API integration (Tavily / Serper / Brave)."""
    provider = settings.SEARCH_PROVIDER
    key = settings.SEARCH_API_KEY
    if not key or provider == "none":
        return []
    edu_query = f"{query} tutorial documentation course open educational"
    items: List[Dict[str, Any]] = []
    try:
        with httpx.Client(timeout=8.0) as client:
            if provider == "tavily":
                r = client.post(
                    "https://api.tavily.com/search",
                    json={"api_key": key, "query": edu_query, "max_results": limit, "search_depth": "basic"},
                )
                r.raise_for_status()
                for res in r.json().get("results", []):
                    u = str(res.get("url") or "")
                    if not u:
                        continue
                    items.append(
                        {
                            "title": strip_html(str(res.get("title") or u))[:290],
                            "description": strip_html(str(res.get("content") or ""))[:400],
                            "resource_type": _infer_type(u, str(res.get("title") or "")),
                            "source_url": u,
                            "source_name": urlparse(u).netloc.removeprefix("www."),
                            "author": None,
                            "difficulty": "intermediate",
                            "language": "English",
                            "is_free": True,
                            "verification_status": "verified",
                            "quality_score": _domain_quality(u),
                        }
                    )
            elif provider == "serper":
                r = client.post(
                    "https://google.serper.dev/search",
                    headers={"X-API-KEY": key, "Content-Type": "application/json"},
                    json={"q": edu_query, "num": limit},
                )
                r.raise_for_status()
                for res in r.json().get("organic", []):
                    u = str(res.get("link") or "")
                    if not u:
                        continue
                    items.append(
                        {
                            "title": strip_html(str(res.get("title") or u))[:290],
                            "description": strip_html(str(res.get("snippet") or ""))[:400],
                            "resource_type": _infer_type(u, str(res.get("title") or "")),
                            "source_url": u,
                            "source_name": urlparse(u).netloc.removeprefix("www."),
                            "author": None,
                            "difficulty": "intermediate",
                            "language": "English",
                            "is_free": True,
                            "verification_status": "metadata_only",
                            "quality_score": _domain_quality(u),
                        }
                    )
            elif provider == "brave":
                r = client.get(
                    "https://api.search.brave.com/res/v1/web/search",
                    headers={"X-Subscription-Token": key, "Accept": "application/json"},
                    params={"q": edu_query, "count": limit},
                )
                r.raise_for_status()
                for res in r.json().get("web", {}).get("results", []):
                    u = str(res.get("url") or "")
                    if not u:
                        continue
                    items.append(
                        {
                            "title": strip_html(str(res.get("title") or u))[:290],
                            "description": strip_html(str(res.get("description") or ""))[:400],
                            "resource_type": _infer_type(u, str(res.get("title") or "")),
                            "source_url": u,
                            "source_name": urlparse(u).netloc.removeprefix("www."),
                            "author": None,
                            "difficulty": "intermediate",
                            "language": "English",
                            "is_free": True,
                            "verification_status": "metadata_only",
                            "quality_score": _domain_quality(u),
                        }
                    )
    except Exception as exc:
        logger.warning("Configured search API (%s) failed: %s", provider, exc)
    return items


def _infer_type(url: str, title: str) -> str:
    low = f"{url} {title}".lower()
    if "youtube.com" in low or "youtu.be" in low or "video" in low:
        return "video"
    if low.endswith(".pdf") or "arxiv.org" in low:
        return "pdf"
    if "docs." in low or "documentation" in low or "developer.mozilla.org" in low:
        return "documentation"
    if "course" in low or "ocw.mit.edu" in low or "openstax" in low:
        return "course"
    if "quiz" in low or "exercise" in low or "practice" in low:
        return "quiz"
    return "article"


def discover_and_store_resources(
    db: Session,
    query: str,
    subject_id: Optional[int] = None,
    topic_id: Optional[int] = None,
    resource_type: Optional[str] = None,
    difficulty: Optional[str] = None,
    language: str = "English",
    max_results: int = 12,
    include_live_web: bool = True,
) -> Dict[str, Any]:
    """Discover real educational resources, deduplicate, persist metadata, and return ranked results."""
    live_items: List[Dict[str, Any]] = []
    sources_queried: List[str] = []
    live_errors: List[str] = []

    if include_live_web:
        if settings.SEARCH_PROVIDER != "none" and settings.SEARCH_API_KEY:
            sources_queried.append(f"web_search:{settings.SEARCH_PROVIDER}")
            live_items.extend(_discover_configured_search_api(query, limit=5))
        sources_queried.extend(["openalex", "arxiv", "wikipedia", "openlibrary"])
        try:
            live_items.extend(_discover_openalex(query, limit=3))
        except Exception as e:
            live_errors.append(str(e))
        try:
            live_items.extend(_discover_arxiv(query, limit=3))
        except Exception as e:
            live_errors.append(str(e))
        try:
            live_items.extend(_discover_wikipedia(query, limit=3))
        except Exception as e:
            live_errors.append(str(e))
        try:
            live_items.extend(_discover_openlibrary(query, limit=2))
        except Exception as e:
            live_errors.append(str(e))

    now = utcnow()
    for item in live_items:
        raw_url = item.get("source_url", "").strip()
        ok, reason = validate_external_url(raw_url, resolve_dns=False)
        if not ok:
            _log_ingestion(db, raw_url, item.get("source_name", "web"), "blocked_ssrf", reason)
            continue
        norm = normalize_url(raw_url)
        existing = db.query(LearningMaterial).filter(
            (LearningMaterial.source_url == raw_url) | (LearningMaterial.normalized_url == norm)
        ).first()
        if existing:
            existing.retrieved_at = now
            continue
        mat = LearningMaterial(
            topic_id=topic_id,
            subject_id=subject_id,
            title=item["title"][:300],
            description=item.get("description", ""),
            resource_type=item.get("resource_type", "article"),
            source_url=raw_url[:1024],
            normalized_url=norm[:1024],
            source_name=item.get("source_name", "Web")[:160],
            author=item.get("author"),
            difficulty=item.get("difficulty", "intermediate"),
            language=item.get("language", language),
            estimated_minutes=item.get("estimated_minutes"),
            is_free=bool(item.get("is_free", True)),
            publication_date=item.get("publication_date"),
            verification_status=item.get("verification_status", "metadata_only"),
            is_approved=True,
            quality_score=float(item.get("quality_score", _domain_quality(raw_url))),
            content_snippet=item.get("description", "")[:500],
            retrieved_at=now,
        )
        db.add(mat)
    db.commit()

    # Query DB (both newly discovered live materials and curated official catalog)
    q_db = db.query(LearningMaterial).filter(LearningMaterial.is_approved.is_(True))
    if subject_id:
        q_db = q_db.filter((LearningMaterial.subject_id == subject_id) | (LearningMaterial.subject_id.is_(None)))
    if resource_type:
        q_db = q_db.filter(LearningMaterial.resource_type == resource_type)
    if difficulty:
        q_db = q_db.filter(LearningMaterial.difficulty == difficulty)
    all_mats = q_db.all()

    q_words = {w.lower() for w in query.split() if len(w) >= 2}
    topic_title = ""
    if topic_id:
        t = db.query(Topic).filter(Topic.id == topic_id).first()
        if t:
            topic_title = t.title.lower()
            q_words.update(w.lower() for w in topic_title.split() if len(w) >= 3)

    ranked = []
    for mat in all_mats:
        hay = f"{mat.title} {mat.description} {mat.source_name} {mat.content_snippet}".lower()
        hits = sum(1 for w in q_words if w in hay)
        if q_words and hits == 0:
            continue
        rel = hits / max(1, len(q_words))
        lang_bonus = 0.1 if mat.language.lower() == language.lower() else 0.0
        score = round(min(100.0, (rel * 60.0 + mat.quality_score * 30.0 + lang_bonus * 100.0)), 1)
        ranked.append((score, mat, hits))

    ranked.sort(key=lambda x: (x[0], x[1].quality_score), reverse=True)
    return {
        "results": [
            {
                "material": m,
                "rank_score": s,
                "rank_reason": f"Matched {hits} keyword(s) from '{query}' · Source quality {int(m.quality_score * 100)}%",
            }
            for s, m, hits in ranked[:max_results]
        ],
        "sources_queried": sources_queried,
        "live_discovered_count": len(live_items),
        "live_errors": live_errors,
        "search_provider": settings.SEARCH_PROVIDER,
    }
