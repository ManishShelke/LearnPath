"""SSRF protection utilities for safe outbound HTTP fetching and URL validation."""

from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urlparse


ALLOWED_SCHEMES = {"http", "https"}


def _is_public_ip(ip_str: str) -> bool:
    try:
        ip = ipaddress.ip_address(ip_str)
    except ValueError:
        return False
    if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast:
        return False
    if ip.is_reserved or ip.is_unspecified:
        return False
    # Check IPv4-mapped IPv6
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
        return _is_public_ip(str(ip.ipv4_mapped))
    return True


def validate_external_url(url: str, resolve_dns: bool = True) -> tuple[bool, str]:
    """Validate URL scheme, host, and resolved IP addresses to prevent SSRF."""
    if not url or not isinstance(url, str):
        return False, "Empty URL"
    url = url.strip()
    if len(url) > 2048:
        return False, "URL exceeds maximum length"
    try:
        parsed = urlparse(url)
    except ValueError:
        return False, "Malformed URL"

    if parsed.scheme.lower() not in ALLOWED_SCHEMES:
        return False, f"Disallowed scheme: {parsed.scheme}"
    if not parsed.hostname:
        return False, "Missing hostname"
    if parsed.username or parsed.password:
        return False, "Credentials in URL are not allowed"

    host = parsed.hostname.lower().strip("[]")
    if host in {"localhost", "metadata.google.internal"} or host.endswith(".local") or host.endswith(".internal"):
        return False, f"Blocked host: {host}"

    # Direct IP literal check
    try:
        ipaddress.ip_address(host)
        if not _is_public_ip(host):
            return False, f"Blocked non-public IP: {host}"
        return True, ""
    except ValueError:
        pass

    if resolve_dns:
        try:
            infos = socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80))
        except socket.gaierror:
            return False, f"DNS resolution failed for {host}"
        if not infos:
            return False, f"No IP addresses resolved for {host}"
        for info in infos:
            addr = info[4][0]
            if not _is_public_ip(addr):
                return False, f"Host {host} resolved to non-public IP"
    return True, ""


def normalize_url(url: str) -> str:
    """Normalize URL for deduplication while preserving original destination."""
    parsed = urlparse(url.strip())
    scheme = parsed.scheme.lower()
    netloc = parsed.netloc.lower()
    path = parsed.path.rstrip("/") or "/"
    query = parsed.query
    # Remove common tracking parameters
    if query:
        kept = [
            part for part in query.split("&")
            if part and not part.lower().startswith(("utm_", "fbclid=", "gclid=", "ref="))
        ]
        query = "&".join(sorted(kept))
    out = f"{scheme}://{netloc}{path}"
    if query:
        out = f"{out}?{query}"
    return out
