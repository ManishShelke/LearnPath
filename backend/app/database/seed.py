"""Idempotent seed catalog for subjects, courses, prerequisite-linked topics, and curated official docs.

Notice: ZERO fake student analytics, ZERO fake assessment scores, ZERO fabricated external links.
Every URL points to an authentic official documentation portal or open educational repository,
and is transparently labeled verification_status='curated_catalog' until live-checked.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password, utcnow
from app.core.ssrf import normalize_url
from app.models.curriculum import Course, LearningMaterial, Subject, Topic
from app.models.user import StudentProfile, User
from app.utils.sanitize import slugify

CATALOG = [
    {
        "name": "Programming",
        "category": "Computer Science",
        "icon": "Code2",
        "description": "Core programming fundamentals, Python software design, and problem-solving patterns.",
        "courses": [
            {
                "title": "Python Programming Foundations",
                "description": "Structured roadmap from variables and loops through functions, OOP, and file handling.",
                "difficulty": "beginner",
                "estimated_hours": 24.0,
                "topics": [
                    {
                        "title": "Variables & Data Types",
                        "description": "Dynamic typing, numeric/string/boolean primitives, lists, tuples, dicts, and sets.",
                        "difficulty": "beginner",
                        "estimated_minutes": 45,
                        "prereqs": [],
                        "objectives": [
                            "Distinguish mutable vs. immutable built-in Python types.",
                            "Convert safely between strings, ints, floats, and collections.",
                        ],
                        "keywords": ["variable", "data type", "operator", "tuple", "list", "dict"],
                        "summary_notes": "Variables bind names to objects dynamically in Python. Lists, dicts, and sets are mutable; ints, floats, strings, and tuples are immutable.",
                        "resources": [
                            ("Python Official Tutorial — An Informal Introduction", "https://docs.python.org/3/tutorial/introduction.html", "Python Docs", "documentation", "beginner", 35),
                            ("Python Built-in Types Reference", "https://docs.python.org/3/library/stdtypes.html", "Python Docs", "documentation", "beginner", 45),
                        ],
                    },
                    {
                        "title": "Control Flow & Loops",
                        "description": "Conditionals, for/while loops, break/continue, comprehensions, and iteration patterns.",
                        "difficulty": "beginner",
                        "estimated_minutes": 50,
                        "prereqs": ["Variables & Data Types"],
                        "objectives": [
                            "Trace nested loops and conditional branches accurately.",
                            "Apply break, continue, and range() safely without off-by-one bugs.",
                        ],
                        "keywords": ["loop", "control flow", "condition", "for", "while", "comprehension"],
                        "summary_notes": "Control flow directs execution using if/elif/else and iteration with for/while. Use continue to skip to the next iteration and break to exit early.",
                        "resources": [
                            ("Python Official Tutorial — More Control Flow Tools", "https://docs.python.org/3/tutorial/controlflow.html", "Python Docs", "documentation", "beginner", 40),
                        ],
                    },
                    {
                        "title": "Functions & Scope",
                        "description": "Parameters, return values, LEGB scope, default arguments, closures, and recursion.",
                        "difficulty": "intermediate",
                        "estimated_minutes": 60,
                        "prereqs": ["Control Flow & Loops"],
                        "objectives": [
                            "Write pure, reusable functions with clear parameters and return values.",
                            "Avoid mutable default arguments and explain LEGB scope lookup.",
                        ],
                        "keywords": ["function", "scope", "parameter", "return", "closure", "recursion"],
                        "summary_notes": "Functions encapsulate reusable logic. Functions without return evaluate to None. Mutable defaults are created once at definition time, so default to None instead.",
                        "resources": [
                            ("Python Tutorial — Defining Functions", "https://docs.python.org/3/tutorial/controlflow.html#defining-functions", "Python Docs", "documentation", "intermediate", 35),
                            ("freeCodeCamp Scientific Computing with Python", "https://www.freecodecamp.org/learn/scientific-computing-with-python/", "freeCodeCamp", "course", "beginner", 180),
                        ],
                    },
                    {
                        "title": "Object-Oriented Programming (OOP)",
                        "description": "Classes, instances, __init__, encapsulation, inheritance, composition, and polymorphism.",
                        "difficulty": "intermediate",
                        "estimated_minutes": 75,
                        "prereqs": ["Functions & Scope"],
                        "objectives": [
                            "Design clean classes with __init__ and meaningful methods.",
                            "Contrast inheritance vs. composition and explain polymorphism.",
                        ],
                        "keywords": ["oop", "object-oriented", "class", "inheritance", "polymorphism", "encapsulation"],
                        "summary_notes": "OOP models state and behavior together in classes. __init__ initializes new instances. Polymorphism lets different subclasses share a method interface with distinct implementations.",
                        "resources": [
                            ("Python Official Tutorial — Classes", "https://docs.python.org/3/tutorial/classes.html", "Python Docs", "documentation", "intermediate", 50),
                        ],
                    },
                    {
                        "title": "File Handling & Exceptions",
                        "description": "Reading/writing files with context managers, CSV/JSON serialization, and try/except/finally.",
                        "difficulty": "intermediate",
                        "estimated_minutes": 50,
                        "prereqs": ["Functions & Scope"],
                        "objectives": [
                            "Read and write UTF-8 text and JSON files safely using context managers.",
                            "Handle expected I/O errors cleanly without swallowing bugs.",
                        ],
                        "keywords": ["file", "exception", "i/o", "json", "csv", "context manager"],
                        "summary_notes": "Always open files with `with open(...) as f:` so descriptors close automatically even when exceptions occur. Catch specific exception types rather than bare except.",
                        "resources": [
                            ("Python Tutorial — Input and Output", "https://docs.python.org/3/tutorial/inputoutput.html", "Python Docs", "documentation", "intermediate", 35),
                            ("Python Tutorial — Errors and Exceptions", "https://docs.python.org/3/tutorial/errors.html", "Python Docs", "documentation", "intermediate", 30),
                        ],
                    },
                ],
            }
        ],
    },
    {
        "name": "Computer Science",
        "category": "Core CS",
        "icon": "Cpu",
        "description": "Data structures, algorithms, asymptotic complexity, and computational thinking.",
        "courses": [
            {
                "title": "Data Structures & Algorithms",
                "description": "Essential structures, searching, sorting, trees, graphs, and Big-O reasoning.",
                "difficulty": "intermediate",
                "estimated_hours": 30.0,
                "topics": [
                    {
                        "title": "Complexity Analysis & Big-O",
                        "description": "Time/space complexity, best/average/worst case, and growth rates.",
                        "difficulty": "beginner",
                        "estimated_minutes": 50,
                        "prereqs": [],
                        "objectives": [
                            "Classify common algorithms as O(1), O(log n), O(n), O(n log n), or O(n^2).",
                            "Compare memory trade-offs alongside runtime complexity.",
                        ],
                        "keywords": ["algorithm", "complexity", "big-o", "time", "space"],
                        "summary_notes": "Big-O captures upper-bound asymptotic growth as input size n grows, dropping constants and lower-order terms.",
                        "resources": [
                            ("MIT OpenCourseWare — Introduction to Algorithms", "https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/", "MIT OpenCourseWare", "course", "intermediate", 240),
                        ],
                    },
                    {
                        "title": "Arrays, Hashing & Binary Search",
                        "description": "Contiguous storage, hash maps/sets, two-pointer methods, and logarithmic search.",
                        "difficulty": "intermediate",
                        "estimated_minutes": 65,
                        "prereqs": ["Complexity Analysis & Big-O"],
                        "objectives": [
                            "Implement binary search accurately on sorted arrays in O(log n).",
                            "Use hash tables to reduce nested O(n^2) lookups to O(n).",
                        ],
                        "keywords": ["array", "hash", "search", "binary search", "sorting"],
                        "summary_notes": "Binary search halves the search interval on each comparison for O(log n) lookup. Hash maps provide O(1) expected-time lookup and insertion.",
                        "resources": [
                            ("Khan Academy — Algorithms", "https://www.khanacademy.org/computing/computer-science/algorithms", "Khan Academy", "course", "beginner", 120),
                        ],
                    },
                    {
                        "title": "Trees, Graphs & Traversals",
                        "description": "BFS, DFS, binary search trees, heaps, and shortest-path foundations.",
                        "difficulty": "advanced",
                        "estimated_minutes": 80,
                        "prereqs": ["Arrays, Hashing & Binary Search"],
                        "objectives": [
                            "Choose BFS for unweighted shortest paths and DFS for cycle detection/topological order.",
                            "Explain tree height balance and traversal orders (in/pre/post-order).",
                        ],
                        "keywords": ["tree", "graph", "bfs", "dfs", "traversal", "algorithm"],
                        "summary_notes": "BFS uses a queue to explore level by level; DFS uses a stack or recursion to explore depth first.",
                        "resources": [],
                    },
                ],
            }
        ],
    },
    {
        "name": "Machine Learning",
        "category": "AI & Data",
        "icon": "Brain",
        "description": "Supervised and unsupervised modeling, evaluation metrics, feature engineering, and generalization.",
        "courses": [
            {
                "title": "Applied Machine Learning",
                "description": "From train/test discipline and linear models to diagnosing overfitting and metric selection.",
                "difficulty": "intermediate",
                "estimated_hours": 26.0,
                "topics": [
                    {
                        "title": "Supervised Learning Fundamentals",
                        "description": "Regression vs. classification, features, labels, loss functions, and train/val/test splits.",
                        "difficulty": "beginner",
                        "estimated_minutes": 55,
                        "prereqs": [],
                        "objectives": [
                            "Separate training, validation, and test sets without data leakage.",
                            "Distinguish regression targets from classification labels.",
                        ],
                        "keywords": ["machine learning", "supervised", "regression", "classification", "overfitting"],
                        "summary_notes": "Supervised learning maps labeled inputs X to outputs y by minimizing a loss function while reserving held-out data to measure true generalization.",
                        "resources": [
                            ("scikit-learn User Guide — Supervised Learning", "https://scikit-learn.org/stable/supervised_learning.html", "scikit-learn Docs", "documentation", "intermediate", 60),
                        ],
                    },
                    {
                        "title": "Model Evaluation & Overfitting",
                        "description": "Bias-variance tradeoff, cross-validation, precision, recall, F1, ROC/PR-AUC.",
                        "difficulty": "intermediate",
                        "estimated_minutes": 65,
                        "prereqs": ["Supervised Learning Fundamentals"],
                        "objectives": [
                            "Diagnose overfitting when training accuracy far exceeds validation accuracy.",
                            "Select precision/recall/F1 instead of raw accuracy for imbalanced classes.",
                        ],
                        "keywords": ["evaluation", "precision", "recall", "f1", "overfitting", "classification"],
                        "summary_notes": "Overfitting happens when a model memorizes training noise and generalizes poorly. On imbalanced classes, raw accuracy is misleading—track precision, recall, and F1.",
                        "resources": [
                            ("scikit-learn — Metrics and Scoring", "https://scikit-learn.org/stable/modules/model_evaluation.html", "scikit-learn Docs", "documentation", "intermediate", 45),
                        ],
                    },
                    {
                        "title": "Gradient Descent & Regularization",
                        "description": "Iterative optimization, learning rates, L1/L2 penalties, and feature scaling.",
                        "difficulty": "advanced",
                        "estimated_minutes": 70,
                        "prereqs": ["Model Evaluation & Overfitting"],
                        "objectives": [
                            "Explain how learning rate affects convergence stability.",
                            "Apply L1/L2 regularization to reduce model variance.",
                        ],
                        "keywords": ["gradient", "regularization", "machine learning", "optimization"],
                        "summary_notes": "Gradient descent updates weights opposite the loss gradient. L2 shrinks large weights smoothly; L1 promotes sparsity.",
                        "resources": [],
                    },
                ],
            }
        ],
    },
    {
        "name": "Database Management",
        "category": "Data Systems",
        "icon": "Database",
        "description": "Relational modeling, SQL joins, normalization, indexing, and transactions.",
        "courses": [
            {
                "title": "Relational Databases & SQL",
                "description": "Practical schema design, query fluency, indexing trade-offs, and ACID guarantees.",
                "difficulty": "intermediate",
                "estimated_hours": 18.0,
                "topics": [
                    {
                        "title": "SQL Queries & Joins",
                        "description": "SELECT, WHERE, GROUP BY, HAVING, INNER/LEFT/OUTER joins, and subqueries.",
                        "difficulty": "beginner",
                        "estimated_minutes": 50,
                        "prereqs": [],
                        "objectives": [
                            "Choose correctly between INNER JOIN and LEFT JOIN.",
                            "Aggregate groups cleanly with GROUP BY and HAVING.",
                        ],
                        "keywords": ["sql", "database", "query", "join"],
                        "summary_notes": "INNER JOIN keeps only matched rows across tables; LEFT JOIN keeps all rows from the left table and fills unmatched right columns with NULL.",
                        "resources": [
                            ("PostgreSQL Official Documentation — The SQL Language", "https://www.postgresql.org/docs/current/sql.html", "PostgreSQL Docs", "documentation", "intermediate", 50),
                        ],
                    },
                    {
                        "title": "Normalization & Indexing",
                        "description": "1NF–3NF schema design, foreign keys, B-tree indexes, and read/write trade-offs.",
                        "difficulty": "intermediate",
                        "estimated_minutes": 60,
                        "prereqs": ["SQL Queries & Joins"],
                        "objectives": [
                            "Eliminate update anomalies with relational normalization.",
                            "Balance faster SELECT lookups against INSERT/UPDATE index maintenance costs.",
                        ],
                        "keywords": ["normalization", "index", "database", "sql"],
                        "summary_notes": "Normalization reduces redundant data anomalies. Indexes accelerate targeted reads at the cost of extra disk space and write overhead.",
                        "resources": [
                            ("PostgreSQL Documentation — Indexes", "https://www.postgresql.org/docs/current/indexes.html", "PostgreSQL Docs", "documentation", "intermediate", 40),
                        ],
                    },
                ],
            }
        ],
    },
    {
        "name": "Mathematics",
        "category": "Foundations",
        "icon": "Sigma",
        "description": "Linear algebra, probability, statistics, and calculus essentials for STEM and AI.",
        "courses": [
            {
                "title": "Linear Algebra & Probability",
                "description": "Vectors, dot products, matrices, distributions, and Bayes' theorem.",
                "difficulty": "intermediate",
                "estimated_hours": 22.0,
                "topics": [
                    {
                        "title": "Vectors, Dot Products & Matrices",
                        "description": "Vector norms, orthogonality, linear transformations, and matrix multiplication.",
                        "difficulty": "beginner",
                        "estimated_minutes": 55,
                        "prereqs": [],
                        "objectives": [
                            "Compute dot products and interpret orthogonality geometrically.",
                            "Perform matrix-vector multiplication and verify shape compatibility.",
                        ],
                        "keywords": ["vector", "matrix", "linear algebra", "orthogonal"],
                        "summary_notes": "The dot product measures directional alignment; two nonzero vectors are orthogonal precisely when their dot product equals 0.",
                        "resources": [
                            ("OpenStax — Precalculus & Math Library", "https://openstax.org/subjects/math", "OpenStax", "course", "beginner", 90),
                            ("MIT OCW — Linear Algebra", "https://ocw.mit.edu/courses/18-06-linear-algebra-spring-2010/", "MIT OpenCourseWare", "course", "intermediate", 240),
                        ],
                    },
                    {
                        "title": "Probability & Bayes' Theorem",
                        "description": "Conditional probability, independence, expectation, variance, and Bayesian updates.",
                        "difficulty": "intermediate",
                        "estimated_minutes": 60,
                        "prereqs": ["Vectors, Dot Products & Matrices"],
                        "objectives": [
                            "Apply Bayes' theorem to update beliefs from observed evidence.",
                            "Distinguish mutually exclusive events from statistically independent events.",
                        ],
                        "keywords": ["probability", "statistics", "bayes"],
                        "summary_notes": "Bayes' theorem relates P(A|B) = P(B|A)P(A)/P(B), letting you invert conditional probabilities carefully using base rates.",
                        "resources": [
                            ("Khan Academy — Statistics & Probability", "https://www.khanacademy.org/math/statistics-probability", "Khan Academy", "course", "beginner", 120),
                        ],
                    },
                ],
            }
        ],
    },
    {
        "name": "Computer Networks",
        "category": "Systems",
        "icon": "Network",
        "description": "TCP/IP, HTTP/HTTPS, DNS, routing, and reliable distributed communication.",
        "courses": [
            {
                "title": "Networking & Web Protocols",
                "description": "Layered internet architecture, TCP vs. UDP, DNS resolution, and HTTP APIs.",
                "difficulty": "beginner",
                "estimated_hours": 14.0,
                "topics": [
                    {
                        "title": "TCP, UDP & Transport Reliability",
                        "description": "Connection handshakes, ordering, flow control, and latency vs. reliability trade-offs.",
                        "difficulty": "beginner",
                        "estimated_minutes": 45,
                        "prereqs": [],
                        "objectives": [
                            "Explain when to choose TCP vs. UDP.",
                            "Describe how sequence numbers and ACKs prevent silent data loss.",
                        ],
                        "keywords": ["tcp", "udp", "network", "socket", "http", "dns"],
                        "summary_notes": "TCP offers reliable, ordered, connection-oriented byte streams; UDP is lightweight and connectionless for low-latency streams.",
                        "resources": [
                            ("MDN Web Docs — HTTP Overview", "https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Overview", "MDN Web Docs", "documentation", "beginner", 35),
                        ],
                    }
                ],
            }
        ],
    },
    {
        "name": "Operating Systems",
        "category": "Systems",
        "icon": "HardDrive",
        "description": "Processes, threads, CPU scheduling, deadlocks, and virtual memory.",
        "courses": [
            {
                "title": "Operating System Concepts",
                "description": "Concurrency primitives, deadlock avoidance, paging, and process isolation.",
                "difficulty": "intermediate",
                "estimated_hours": 20.0,
                "topics": [
                    {
                        "title": "Processes, Threads & Deadlocks",
                        "description": "Address spaces, mutexes, race conditions, and the four Coffman conditions.",
                        "difficulty": "intermediate",
                        "estimated_minutes": 60,
                        "prereqs": [],
                        "objectives": [
                            "Distinguish isolated process memory from shared thread memory.",
                            "Identify mutual exclusion, hold-and-wait, no-preemption, and circular wait.",
                        ],
                        "keywords": ["process", "thread", "deadlock", "scheduling", "memory", "operating system"],
                        "summary_notes": "Deadlock occurs only when all four Coffman conditions hold simultaneously: mutual exclusion, hold and wait, no preemption, and circular wait.",
                        "resources": [],
                    }
                ],
            }
        ],
    },
    {
        "name": "Web Development",
        "category": "Software Engineering",
        "icon": "Globe",
        "description": "Modern frontend accessibility, REST APIs, FastAPI, TypeScript, and web security.",
        "courses": [
            {
                "title": "Full-Stack APIs & Web Fundamentals",
                "description": "Semantic HTML, REST design, validation, authentication, and interactive UIs.",
                "difficulty": "beginner",
                "estimated_hours": 20.0,
                "topics": [
                    {
                        "title": "REST APIs & FastAPI",
                        "description": "HTTP verbs, status codes, Pydantic validation, OpenAPI schemas, and auth headers.",
                        "difficulty": "intermediate",
                        "estimated_minutes": 50,
                        "prereqs": [],
                        "objectives": [
                            "Design predictable CRUD REST endpoints with proper HTTP status codes.",
                            "Validate request payloads using strict schemas.",
                        ],
                        "keywords": ["api", "rest", "fastapi", "http"],
                        "summary_notes": "REST organizes resources around nouns and standard HTTP verbs (GET, POST, PATCH, DELETE) with explicit status codes.",
                        "resources": [
                            ("FastAPI Official Tutorial", "https://fastapi.tiangolo.com/tutorial/", "FastAPI Docs", "documentation", "intermediate", 60),
                            ("MDN Web Docs — Learn Web Development", "https://developer.mozilla.org/en-US/docs/Learn_web_development", "MDN Web Docs", "course", "beginner", 180),
                        ],
                    }
                ],
            }
        ],
    },
]


def seed_catalog(db: Session) -> None:
    """Idempotently populate subjects, courses, topics, and official curated documentation links."""
    now = utcnow()
    for s_data in CATALOG:
        subj = db.query(Subject).filter(Subject.name == s_data["name"]).first()
        if not subj:
            subj = Subject(
                name=s_data["name"],
                slug=slugify(s_data["name"]),
                description=s_data["description"],
                category=s_data["category"],
                icon=s_data["icon"],
                is_custom=False,
            )
            db.add(subj)
            db.flush()

        for c_data in s_data["courses"]:
            course = (
                db.query(Course)
                .filter(Course.subject_id == subj.id, Course.title == c_data["title"])
                .first()
            )
            if not course:
                course = Course(
                    subject_id=subj.id,
                    title=c_data["title"],
                    description=c_data["description"],
                    difficulty=c_data["difficulty"],
                    estimated_hours=c_data["estimated_hours"],
                    is_published=True,
                )
                db.add(course)
                db.flush()

            for idx, t_data in enumerate(c_data["topics"]):
                topic = (
                    db.query(Topic)
                    .filter(Topic.course_id == course.id, Topic.title == t_data["title"])
                    .first()
                )
                if not topic:
                    topic = Topic(
                        course_id=course.id,
                        title=t_data["title"],
                        description=t_data["description"],
                        order_index=idx,
                        difficulty=t_data["difficulty"],
                        estimated_minutes=t_data["estimated_minutes"],
                        prerequisite_data=t_data["prereqs"],
                        learning_objectives=t_data["objectives"],
                        keywords=t_data["keywords"],
                        summary_notes=t_data["summary_notes"],
                    )
                    db.add(topic)
                    db.flush()

                for r_title, r_url, r_source, r_type, r_diff, r_min in t_data.get("resources", []):
                    norm = normalize_url(r_url)
                    exists = (
                        db.query(LearningMaterial)
                        .filter((LearningMaterial.source_url == r_url) | (LearningMaterial.normalized_url == norm))
                        .first()
                    )
                    if not exists:
                        db.add(
                            LearningMaterial(
                                topic_id=topic.id,
                                subject_id=subj.id,
                                title=r_title,
                                description=f"Curated official learning reference from {r_source} for {t_data['title']}.",
                                resource_type=r_type,
                                source_url=r_url,
                                normalized_url=norm,
                                source_name=r_source,
                                difficulty=r_diff,
                                language="English",
                                estimated_minutes=r_min,
                                is_free=True,
                                verification_status="curated_catalog",
                                is_approved=True,
                                quality_score=0.94,
                                content_snippet=t_data["summary_notes"][:360],
                                retrieved_at=now,
                            )
                        )

    # Optional environment-configured admin user (never hardcoded insecure password)
    if settings.ADMIN_EMAIL and settings.ADMIN_PASSWORD:
        email = settings.ADMIN_EMAIL.strip().lower()
        admin = db.query(User).filter(User.email == email).first()
        if not admin:
            admin = User(
                name="Platform Administrator",
                email=email,
                password_hash=hash_password(settings.ADMIN_PASSWORD),
                role="admin",
                is_active=True,
            )
            db.add(admin)
            db.flush()
            db.add(StudentProfile(user_id=admin.id, onboarding_completed=True))

    db.commit()
