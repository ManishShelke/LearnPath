"""Adaptive quiz generation and rubric-based evaluation engine.

Supports MCQ, True/False, Fill in the blank, Short answer, Conceptual,
Coding, and Scenario questions. Difficulty adapts using rolling mastery
evidence (never a single isolated response). Answers are hidden before submission.
"""

from __future__ import annotations

import random
import re
from typing import Any, Dict, List, Optional, Tuple

from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.security import utcnow
from app.models.curriculum import Course, Topic
from app.models.learning import Assessment, AssessmentResponse, Question, TopicMastery
from app.models.tutor import DocumentChunk, UploadedDocument
from app.services.ai.provider import llm_adapter
from app.services.notifications.service import create_notification, record_study_activity
from app.services.performance.analyzer import update_topic_mastery_from_responses
from app.services.revision.scheduler import sync_revision_from_assessment
from app.utils.sanitize import extract_keywords


class LLMQuestionDraft(BaseModel):
    question_type: str = "mcq"
    question_text: str
    options: Optional[List[str]] = None
    correct_answer: str
    explanation: str
    learning_objective: str = ""
    difficulty: str = "beginner"


class LLMQuizPayload(BaseModel):
    questions: List[LLMQuestionDraft] = Field(default_factory=list)


# Rich curated question templates keyed by topic keyword fragments (used when no LLM key is configured)
QUESTION_BANK: List[Dict[str, Any]] = [
    # Python Variables / Data Types
    {
        "match": ["variable", "data type", "operator"],
        "difficulty": "beginner",
        "question_type": "mcq",
        "question_text": "Which Python data type is immutable once created?",
        "options": ["list", "dict", "tuple", "set"],
        "correct_answer": "tuple",
        "explanation": "Tuples cannot be modified in place after creation, unlike lists, dictionaries, and sets.",
        "learning_objective": "Distinguish mutable and immutable built-in Python types.",
    },
    {
        "match": ["variable", "data type"],
        "difficulty": "beginner",
        "question_type": "true_false",
        "question_text": "In Python, variable names are statically bound to a single type for their entire lifetime.",
        "options": ["True", "False"],
        "correct_answer": "False",
        "explanation": "Python is dynamically typed—a variable name can be rebound to objects of different types.",
        "learning_objective": "Explain dynamic typing in Python.",
    },
    # Loops / Control Flow
    {
        "match": ["loop", "control flow", "condition"],
        "difficulty": "beginner",
        "question_type": "mcq",
        "question_text": "Which statement immediately skips the rest of the current loop iteration and moves to the next iteration?",
        "options": ["break", "continue", "pass", "return"],
        "correct_answer": "continue",
        "explanation": "`continue` jumps to the next iteration, whereas `break` terminates the entire loop.",
        "learning_objective": "Control loop execution using break and continue.",
    },
    {
        "match": ["loop", "control flow"],
        "difficulty": "intermediate",
        "question_type": "coding",
        "question_text": "What does `sum(i for i in range(5) if i % 2 == 0)` evaluate to?",
        "options": ["4", "6", "10", "2"],
        "correct_answer": "6",
        "explanation": "The even numbers in range(5) are 0, 2, and 4, whose sum is 6.",
        "learning_objective": "Trace conditional iteration and generator expressions.",
    },
    # Functions
    {
        "match": ["function", "scope", "parameter"],
        "difficulty": "beginner",
        "question_type": "mcq",
        "question_text": "What value does a Python function return if it finishes without executing a `return` statement?",
        "options": ["0", "False", "None", "''"],
        "correct_answer": "None",
        "explanation": "Functions without an explicit return expression implicitly return `None`.",
        "learning_objective": "Understand function return semantics.",
    },
    {
        "match": ["function", "scope"],
        "difficulty": "intermediate",
        "question_type": "scenario",
        "question_text": "You write `def add_item(x, items=[]): items.append(x); return items`. Calling it twice yields `[1]` then `[1, 2]`. Why?",
        "options": [
            "Default mutable arguments are evaluated once at function definition time.",
            "Python shares all local lists globally.",
            "`append` automatically caches previous arguments.",
            "Calling `return` modifies the caller scope.",
        ],
        "correct_answer": "Default mutable arguments are evaluated once at function definition time.",
        "explanation": "The default list is created once when `def` runs. Use `items=None` and initialize inside the function.",
        "learning_objective": "Avoid the mutable default argument pitfall.",
    },
    # OOP
    {
        "match": ["oop", "object-oriented", "class", "inheritance", "polymorphism"],
        "difficulty": "intermediate",
        "question_type": "mcq",
        "question_text": "Which OOP principle lets different subclasses provide distinct implementations of the same method name?",
        "options": ["Encapsulation", "Polymorphism", "Serialization", "Recursion"],
        "correct_answer": "Polymorphism",
        "explanation": "Polymorphism allows callers to interact with objects through a shared interface while subclasses customize behavior.",
        "learning_objective": "Explain polymorphism in object-oriented design.",
    },
    {
        "match": ["oop", "class", "inheritance"],
        "difficulty": "beginner",
        "question_type": "fill_blank",
        "question_text": "In Python classes, the special method used to initialize a new instance's attributes is `____`.",
        "options": None,
        "correct_answer": "__init__",
        "explanation": "`__init__(self, ...)` runs automatically right after an instance is created.",
        "learning_objective": "Initialize object state using __init__.",
    },
    # File Handling
    {
        "match": ["file", "exception", "i/o"],
        "difficulty": "beginner",
        "question_type": "mcq",
        "question_text": "Why is using `with open(...) as f:` preferred over calling `open()` and `close()` manually?",
        "options": [
            "It guarantees the file is closed even if an exception occurs.",
            "It automatically compresses the file.",
            "It converts text files to JSON.",
            "It bypasses OS file permissions.",
        ],
        "correct_answer": "It guarantees the file is closed even if an exception occurs.",
        "explanation": "The context manager protocol invokes `__exit__` to release the file descriptor reliably.",
        "learning_objective": "Use context managers for safe resource handling.",
    },
    # SQL / Databases
    {
        "match": ["sql", "database", "query", "normalization", "index", "join"],
        "difficulty": "intermediate",
        "question_type": "mcq",
        "question_text": "Which SQL JOIN returns all rows from the left table and matched rows from the right table (NULL when unmatched)?",
        "options": ["INNER JOIN", "LEFT JOIN", "CROSS JOIN", "SELF JOIN"],
        "correct_answer": "LEFT JOIN",
        "explanation": "LEFT OUTER JOIN preserves every row from the left table regardless of whether a match exists on the right.",
        "learning_objective": "Select the appropriate relational join type.",
    },
    {
        "match": ["sql", "database", "normalization", "index"],
        "difficulty": "intermediate",
        "question_type": "true_false",
        "question_text": "Adding an index on every column of a write-heavy table always improves overall database performance.",
        "options": ["True", "False"],
        "correct_answer": "False",
        "explanation": "Every index adds write amplification and storage overhead on INSERT/UPDATE/DELETE operations.",
        "learning_objective": "Evaluate indexing trade-offs between reads and writes.",
    },
    # ML / AI / Data Science
    {
        "match": ["machine learning", "supervised", "regression", "classification", "overfitting", "evaluation", "gradient"],
        "difficulty": "intermediate",
        "question_type": "mcq",
        "question_text": "A model achieves 99% training accuracy but only 62% validation accuracy. Which issue is most likely?",
        "options": ["Underfitting", "Overfitting", "Zero variance", "Label leakage in test set"],
        "correct_answer": "Overfitting",
        "explanation": "High training accuracy paired with poor generalization on unseen validation data is classic overfitting.",
        "learning_objective": "Diagnose overfitting from train vs. validation metrics.",
    },
    {
        "match": ["machine learning", "evaluation", "precision", "recall", "classification"],
        "difficulty": "advanced",
        "question_type": "short_answer",
        "question_text": "Briefly explain why accuracy can be misleading on a highly imbalanced classification dataset (e.g. 98% negative, 2% positive).",
        "options": None,
        "correct_answer": "A trivial model predicting only the majority class achieves 98% accuracy while missing all positive cases; precision, recall, or F1-score better measure performance.",
        "grading_rubric": {"keywords": ["majority", "imbalanced", "recall", "precision", "f1", "minority", "positive"]},
        "explanation": "When one class dominates, accuracy hides failure on the minority class. Precision, recall, F1, and PR-AUC are more informative.",
        "learning_objective": "Choose appropriate evaluation metrics under class imbalance.",
    },
    # DSA / Algorithms
    {
        "match": ["algorithm", "complexity", "array", "hash", "tree", "graph", "sorting", "search"],
        "difficulty": "intermediate",
        "question_type": "mcq",
        "question_text": "What is the time complexity of binary search on a sorted array of n elements?",
        "options": ["O(1)", "O(log n)", "O(n)", "O(n log n)"],
        "correct_answer": "O(log n)",
        "explanation": "Binary search halves the remaining search space on each comparison.",
        "learning_objective": "Analyze logarithmic search complexity.",
    },
    # Math / Statistics / Linear Algebra / Probability
    {
        "match": ["vector", "matrix", "linear algebra", "probability", "statistics", "calculus", "bayes"],
        "difficulty": "intermediate",
        "question_type": "mcq",
        "question_text": "If two vectors are orthogonal in Euclidean space, what is their dot product?",
        "options": ["1", "-1", "0", "Infinity"],
        "correct_answer": "0",
        "explanation": "a · b = ||a|| ||b|| cos(θ). When θ = 90°, cos(90°) = 0.",
        "learning_objective": "Connect geometric orthogonality with the dot product.",
    },
    # Networking / OS
    {
        "match": ["http", "tcp", "network", "dns", "routing", "socket"],
        "difficulty": "beginner",
        "question_type": "mcq",
        "question_text": "Which transport protocol provides reliable, ordered, connection-oriented byte streams?",
        "options": ["UDP", "TCP", "ICMP", "ARP"],
        "correct_answer": "TCP",
        "explanation": "TCP uses sequence numbers, acknowledgments, and retransmissions to ensure reliable ordered delivery.",
        "learning_objective": "Contrast TCP and UDP reliability guarantees.",
    },
    {
        "match": ["process", "thread", "deadlock", "scheduling", "memory", "operating system"],
        "difficulty": "intermediate",
        "question_type": "mcq",
        "question_text": "Which of the following is NOT one of the four Coffman conditions required for deadlock?",
        "options": ["Mutual exclusion", "Hold and wait", "Preemption", "Circular wait"],
        "correct_answer": "Preemption",
        "explanation": "Deadlock requires *no* preemption, meaning resources cannot be forcibly taken away.",
        "learning_objective": "Identify the four necessary conditions for deadlock.",
    },
]


def resolve_adaptive_difficulty(db: Session, user_id: int, topic_ids: List[int], requested: str) -> str:
    """Adapt difficulty using rolling mastery history across topics (not a single isolated answer)."""
    if requested != "adaptive":
        return requested
    if not topic_ids:
        return "beginner"
    records = (
        db.query(TopicMastery)
        .filter(TopicMastery.user_id == user_id, TopicMastery.topic_id.in_(topic_ids))
        .all()
    )
    # Require >= 2 evidence points before shifting above beginner or reacting strongly
    assessed = [r for r in records if r.evidence_count >= 2]
    if not assessed:
        return "beginner"
    avg = sum(r.mastery_score for r in assessed) / len(assessed)
    if avg >= 82.0:
        return "advanced"
    if avg >= 60.0:
        return "intermediate"
    return "beginner"


def _make_document_question(chunk: DocumentChunk, doc: UploadedDocument, idx: int, difficulty: str) -> Dict[str, Any]:
    text = chunk.chunk_text
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if len(s.strip()) >= 35]
    kws = extract_keywords(text, limit=6)
    target_kw = kws[0] if kws else "concept"
    if sentences:
        sent = sentences[0]
        masked = re.sub(re.escape(target_kw), "____", sent, count=1, flags=re.I)
        if masked != sent:
            return {
                "question_type": "fill_blank",
                "question_text": f"Complete the key term from your uploaded material ({doc.filename}): \"{masked[:280]}\"",
                "options": None,
                "correct_answer": target_kw,
                "explanation": f"From {doc.filename}" + (f" (page {chunk.page_number})" if chunk.page_number else "") + f": \"{sent[:220]}\"",
                "learning_objective": f"Recall key terminology from {doc.filename}.",
                "difficulty": difficulty,
                "source_reference": {
                    "document_id": doc.id,
                    "document_name": doc.filename,
                    "page_number": chunk.page_number,
                    "section_title": chunk.section_title,
                },
            }
    return {
        "question_type": "short_answer",
        "question_text": f"Based on your uploaded document '{doc.filename}', summarize the main idea discussed in section {chunk.section_title or idx + 1}.",
        "options": None,
        "correct_answer": text[:220],
        "grading_rubric": {"keywords": kws[:5]},
        "explanation": f"Key points from {doc.filename}: {text[:240]}",
        "learning_objective": f"Synthesize core ideas from {doc.filename}.",
        "difficulty": difficulty,
        "source_reference": {
            "document_id": doc.id,
            "document_name": doc.filename,
            "page_number": chunk.page_number,
            "section_title": chunk.section_title,
        },
    }


def _make_topic_template_question(topic: Topic, idx: int, difficulty: str, q_type_hint: Optional[str] = None) -> Dict[str, Any]:
    objectives = topic.learning_objectives or [f"Understand the core principles of {topic.title}."]
    obj = objectives[idx % len(objectives)]
    kws = topic.keywords or extract_keywords(f"{topic.title} {topic.description} {topic.summary_notes}", 5)

    # Rotate clean question formats
    q_mode = q_type_hint or (["mcq", "true_false", "short_answer", "conceptual"][idx % 4])
    if q_mode == "true_false":
        return {
            "question_type": "true_false",
            "question_text": f"True or False: Mastering '{topic.title}' helps achieve the objective: \"{obj}\"",
            "options": ["True", "False"],
            "correct_answer": "True",
            "explanation": f"Yes — {obj} is one of the primary learning objectives for {topic.title}.",
            "learning_objective": obj,
            "difficulty": difficulty,
        }
    if q_mode in {"short_answer", "conceptual"}:
        return {
            "question_type": q_mode,
            "question_text": f"In your own words, explain how you would demonstrate mastery of **{topic.title}** ({obj}). Mention at least one key term or example.",
            "options": None,
            "correct_answer": topic.summary_notes[:240] or f"A strong answer addresses {obj} and applies key concepts such as {', '.join(kws[:3]) or topic.title}.",
            "grading_rubric": {"keywords": [k.lower() for k in kws[:5]] or [topic.title.lower().split()[0]]},
            "explanation": topic.summary_notes[:260] or f"Focus on: {obj}",
            "learning_objective": obj,
            "difficulty": difficulty,
        }
    distractors = [
        "Ignoring prerequisite rules and relying solely on memorization.",
        "Treating page-view duration as proof of understanding.",
        "Skipping verification of inputs, edge cases, or assumptions.",
    ]
    correct_opt = f"{obj}"
    opts = [correct_opt, *distractors]
    random.Random(f"{topic.id}-{idx}").shuffle(opts)
    return {
        "question_type": "mcq",
        "question_text": f"Which statement best reflects a core learning outcome of **{topic.title}**?",
        "options": opts,
        "correct_answer": correct_opt,
        "explanation": topic.summary_notes[:260] or f"{topic.title} targets: {obj}",
        "learning_objective": obj,
        "difficulty": difficulty,
    }


def generate_quiz(
    db: Session,
    user_id: int,
    course_id: Optional[int] = None,
    subject_id: Optional[int] = None,
    topic_id: Optional[int] = None,
    topic_ids: Optional[List[int]] = None,
    difficulty: str = "adaptive",
    question_count: int = 6,
    assessment_type: str = "adaptive_quiz",
    question_types: Optional[List[str]] = None,
    time_limit_minutes: Optional[int] = None,
    document_id: Optional[int] = None,
) -> Assessment:
    """Create a persisted assessment with topic-mapped or document-grounded questions."""
    topics: List[Topic] = []
    if topic_id:
        t = db.query(Topic).filter(Topic.id == topic_id).first()
        if t:
            topics = [t]
            course_id = course_id or t.course_id
    elif topic_ids:
        topics = db.query(Topic).filter(Topic.id.in_(topic_ids)).order_by(Topic.order_index).all()
        if topics and not course_id:
            course_id = topics[0].course_id
    elif course_id:
        topics = db.query(Topic).filter(Topic.course_id == course_id).order_by(Topic.order_index).all()
    elif subject_id:
        courses = db.query(Course).filter(Course.subject_id == subject_id).all()
        c_ids = [c.id for c in courses]
        if c_ids:
            topics = db.query(Topic).filter(Topic.course_id.in_(c_ids)).order_by(Topic.order_index).all()
            course_id = c_ids[0]
    else:
        topics = db.query(Topic).order_by(Topic.id).limit(8).all()

    resolved_diff = resolve_adaptive_difficulty(db, user_id, [t.id for t in topics], difficulty)
    title_scope = topics[0].title if len(topics) == 1 else (
        db.query(Course).filter(Course.id == course_id).first().title
        if course_id and db.query(Course).filter(Course.id == course_id).first()
        else "General Knowledge Check"
    )
    prefix = "Diagnostic" if assessment_type == "diagnostic" else (
        "Revision Quiz" if assessment_type == "revision_quiz" else "Adaptive Quiz"
    )

    drafts: List[Tuple[Optional[int], Dict[str, Any]]] = []

    # 1. Try LLM generation if configured
    if llm_adapter.is_available and topics:
        topic_desc = "\n".join(f"- {t.title}: {t.description}" for t in topics[:6])
        payload = llm_adapter.generate_json(
            system_prompt=(
                f"Generate {question_count} educational quiz questions at {resolved_diff} difficulty. "
                "Include clear explanations and learning objectives. Mix MCQ, true_false, fill_blank, and short_answer."
            ),
            user_prompt=f"Topics:\n{topic_desc}",
            schema=LLMQuizPayload,
            max_tokens=1600,
        )
        if payload and payload.questions:
            for i, q in enumerate(payload.questions[:question_count]):
                t_assign = topics[i % len(topics)].id
                drafts.append((t_assign, q.model_dump()))

    # 2. Grounded questions from uploaded document if requested
    if document_id and len(drafts) < question_count:
        doc = db.query(UploadedDocument).filter(
            UploadedDocument.id == document_id, UploadedDocument.user_id == user_id
        ).first()
        if doc:
            chunks = (
                db.query(DocumentChunk)
                .filter(DocumentChunk.document_id == doc.id)
                .order_by(DocumentChunk.chunk_index)
                .limit(question_count)
                .all()
            )
            t_assign = topics[0].id if topics else None
            for i, ch in enumerate(chunks):
                if len(drafts) >= question_count:
                    break
                drafts.append((t_assign, _make_document_question(ch, doc, i, resolved_diff)))

    # 3. Curated question bank matched to selected topics
    if len(drafts) < question_count and topics:
        used_texts = {d[1]["question_text"] for d in drafts}
        for topic in topics:
            hay = f"{topic.title} {topic.description} {' '.join(topic.keywords or [])}".lower()
            for q in QUESTION_BANK:
                if len(drafts) >= question_count:
                    break
                if q["question_text"] in used_texts:
                    continue
                if question_types and q["question_type"] not in question_types:
                    continue
                if any(tok in hay for tok in q["match"]):
                    drafts.append((topic.id, q))
                    used_texts.add(q["question_text"])

    # 4. Deterministic objective-based questions to fill remaining count
    i = 0
    while len(drafts) < question_count:
        if topics:
            t = topics[i % len(topics)]
            hint = question_types[i % len(question_types)] if question_types else None
            drafts.append((t.id, _make_topic_template_question(t, i, resolved_diff, hint)))
        else:
            drafts.append((None, QUESTION_BANK[i % len(QUESTION_BANK)]))
        i += 1

    assessment = Assessment(
        user_id=user_id,
        course_id=course_id,
        topic_id=topic_id,
        title=f"{prefix}: {title_scope}"[:220],
        assessment_type=assessment_type,
        difficulty=resolved_diff,
        total_questions=len(drafts),
        time_limit_minutes=time_limit_minutes,
        status="in_progress",
    )
    db.add(assessment)
    db.flush()

    for idx, (tid, qd) in enumerate(drafts):
        db.add(
            Question(
                assessment_id=assessment.id,
                topic_id=tid,
                order_index=idx,
                question_type=qd.get("question_type", "mcq"),
                question_text=qd["question_text"],
                options=qd.get("options"),
                correct_answer=str(qd["correct_answer"]),
                grading_rubric=qd.get("grading_rubric"),
                explanation=qd.get("explanation", ""),
                learning_objective=qd.get("learning_objective", ""),
                difficulty=qd.get("difficulty", resolved_diff),
                source_reference=qd.get("source_reference"),
            )
        )
    db.commit()
    db.refresh(assessment)
    return assessment


def _grade_single(question: Question, answer_raw: str) -> Tuple[Optional[bool], float, str, bool]:
    ans = (answer_raw or "").strip()
    correct = (question.correct_answer or "").strip()
    if not ans:
        return False, 0.0, "No answer submitted.", False

    if question.question_type in {"mcq", "true_false", "coding", "scenario", "fill_blank"}:
        is_ok = ans.lower() == correct.lower() or ans.strip("`'\" ").lower() == correct.strip("`'\" ").lower()
        fb = "Correct!" if is_ok else f"Expected: {correct}."
        return is_ok, (1.0 if is_ok else 0.0), fb, False

    # Subjective: rubric keyword evaluation; mark uncertain answers for manual review
    rubric = question.grading_rubric or {}
    kws = [str(k).lower() for k in rubric.get("keywords", []) if k]
    if not kws:
        return None, 0.5, "Recorded for self-review against the model answer and rubric.", True
    low = ans.lower()
    matched = [k for k in kws if k in low]
    ratio = len(matched) / len(kws)
    if len(ans.split()) >= 5 and ratio >= 0.4:
        score = round(min(1.0, 0.5 + ratio * 0.5), 2)
        return True, score, f"Good coverage of rubric concepts ({', '.join(matched)}).", False
    if len(ans.split()) >= 4 and ratio >= 0.2:
        return None, 0.5, f"Partial match ({', '.join(matched)}); flagged for manual/self review against the explanation.", True
    return False, 0.15, f"Key rubric concepts not yet detected (look for: {', '.join(kws[:4])}). Compare with the explanation.", False


def submit_quiz(
    db: Session,
    user_id: int,
    assessment: Assessment,
    answers: List[Dict[str, Any]],
) -> Assessment:
    """Grade answers, update mastery, schedule spaced revision, and record streak/notification."""
    ans_map = {int(a["question_id"]): a for a in answers}
    questions = db.query(Question).filter(Question.assessment_id == assessment.id).order_by(Question.order_index).all()

    db.query(AssessmentResponse).filter(
        AssessmentResponse.assessment_id == assessment.id, AssessmentResponse.user_id == user_id
    ).delete()

    graded_pairs: List[tuple[Question, AssessmentResponse]] = []
    score_sum = 0.0
    correct_count = 0
    manual_review_count = 0

    for q in questions:
        entry = ans_map.get(q.id, {})
        raw_ans = str(entry.get("answer", ""))
        q.flagged_for_review = bool(entry.get("flagged_for_review", False))
        is_ok, score, fb, needs_review = _grade_single(q, raw_ans)
        if is_ok:
            correct_count += 1
        if needs_review:
            manual_review_count += 1
        score_sum += score
        resp = AssessmentResponse(
            user_id=user_id,
            assessment_id=assessment.id,
            question_id=q.id,
            answer=raw_ans,
            is_correct=is_ok,
            score=score,
            feedback=fb,
            needs_manual_review=needs_review,
        )
        db.add(resp)
        graded_pairs.append((q, resp))

    total = max(1, len(questions))
    pct = round((score_sum / total) * 100.0, 1)
    assessment.status = "submitted"
    assessment.score_percent = pct
    assessment.correct_count = correct_count
    assessment.submitted_at = utcnow()
    note = f" ({manual_review_count} subjective answer(s) marked for review.)" if manual_review_count else ""
    if pct >= 80:
        assessment.feedback_summary = f"Strong work ({pct:.1f}%). Ready to advance difficulty on these topics.{note}"
    elif pct >= 55:
        assessment.feedback_summary = f"Solid progress ({pct:.1f}%). Review missed explanations and try focused practice.{note}"
    else:
        assessment.feedback_summary = f"Baseline gap identified ({pct:.1f}%). Revisit prerequisite concepts and use the AI Tutor before retrying.{note}"

    db.flush()
    update_topic_mastery_from_responses(db, user_id, assessment, graded_pairs)
    sync_revision_from_assessment(db, user_id, graded_pairs)
    record_study_activity(db, user_id)
    create_notification(
        db,
        user_id=user_id,
        title=f"Quiz Graded: {assessment.title[:60]}",
        message=f"You scored {pct:.1f}% ({correct_count}/{len(questions)} correct). Mastery indicators updated.",
        category="quiz",
        link_url=f"/quizzes/{assessment.id}",
    )
    db.commit()
    db.refresh(assessment)
    return assessment
