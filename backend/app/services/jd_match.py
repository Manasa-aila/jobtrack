"""Score how well a resume covers a job description.

Pipeline: text -> terms -> canonical terms -> weighted coverage.

* Terms: multi-word skills ("Spring Boot", "CI/CD") are detected as single terms by
  longest-phrase matching against a skills dictionary; anything else falls back to single words.
* Canonical: synonyms/aliases ("k8s", "Postgres", "developer") map to one canonical term, and
  simple plurals fold, so matching is not purely literal.
* Weight: a term's weight is its count in the job description, times SKILL_WEIGHT when it is a
  known skill. The score is the share of total weight the resume covers.
* Role words ("engineer", "backend") are reported separately and excluded from the score.
"""

import re
from collections import Counter

# ---------------------------------------------------------------- vocabulary

STOP_WORDS = frozenset(
    """a about above after all also an and any are as at be been being but by can could do does
    each etc for from had has have having he her his how i if in into is it its may more most must
    no nor not of on one only or our out over own she should so some such than that the their them
    then there these they this those through to too under up us was we were what when where which
    while who will with within would you your able across among both either ensure including
    new per via well work working year years experience experienced role team teams join looking
    strong responsibilities requirements qualifications preferred required plus hiring hire hires
    seeking seek candidate candidates ability skills skill knowledge understanding familiarity
    proficiency proficient opportunity company environment excellent good great passion passionate
    based using use used help helps essential ideal like want need needs day days time
    build building design develop development write deliver support collaborate contribute
    maintain ensure responsible responsibility job position apply familiar needed requires wanted
    player players expected expect joining offer offers""".split()
)

# canonical skill -> other spellings. Plurals are folded automatically ("apis" -> "api").
SKILL_ALIASES: dict[str, list[str]] = {
    # languages
    "python": [],
    "java": [],
    "kotlin": [],
    "scala": [],
    "ruby": [],
    "php": [],
    "rust": [],
    "swift": [],
    "c++": ["cpp"],
    "c#": ["csharp", "c sharp"],
    "sql": [],
    "bash": ["shell scripting"],
    "javascript": ["js", "ecmascript", "es6"],
    "typescript": ["ts"],
    "go": ["golang"],
    # frontend
    "react": ["reactjs", "react.js"],
    "angular": ["angularjs"],
    "vue": ["vuejs", "vue.js"],
    "next.js": ["nextjs"],
    "html": ["html5"],
    "css": ["css3"],
    "tailwind": ["tailwind css"],
    "redux": [],
    "webpack": [],
    "vite": [],
    # backend
    "node.js": ["node", "nodejs"],
    "express": ["express.js", "expressjs"],
    "fastapi": [],
    "django": [],
    "flask": [],
    "spring boot": ["springboot"],
    "spring": ["spring framework"],
    "hibernate": [],
    ".net": ["dotnet", "dot net", ".net core"],
    "rails": ["ruby on rails"],
    "graphql": [],
    "grpc": [],
    "rest api": ["restful api", "restful", "rest service"],
    "api": [],
    "microservices": ["microservice", "micro services"],
    "kafka": ["apache kafka"],
    "rabbitmq": [],
    "celery": [],
    "redis": [],
    # data
    "postgresql": ["postgres", "psql"],
    "mysql": [],
    "mongodb": ["mongo"],
    "sqlite": [],
    "elasticsearch": ["elastic search"],
    "dynamodb": [],
    "snowflake": [],
    "spark": ["apache spark"],
    "airflow": ["apache airflow"],
    "pandas": [],
    "numpy": [],
    "etl": [],
    "machine learning": ["ml"],
    "deep learning": [],
    "data science": [],
    "nlp": ["natural language processing"],
    "tensorflow": [],
    "pytorch": [],
    # cloud / devops
    "aws": ["amazon web services"],
    "azure": ["microsoft azure"],
    "gcp": ["google cloud", "google cloud platform"],
    "docker": ["containerization", "containers"],
    "kubernetes": ["k8s"],
    "terraform": [],
    "ansible": [],
    "ci/cd": ["cicd", "ci cd", "continuous integration", "continuous delivery", "continuous deployment"],
    "github actions": [],
    "jenkins": [],
    "linux": [],
    "git": [],
    "nginx": [],
    "prometheus": [],
    "grafana": [],
    # practices
    "agile": ["scrum"],
    "tdd": ["test driven development"],
    "unit testing": ["unit test"],
    "pytest": [],
    "jest": [],
    "selenium": [],
    "playwright": [],
    "oauth": ["oauth2"],
    "jwt": [],
    "system design": [],
    "object oriented programming": ["oop", "object oriented"],
}

# Role words: matched by meaning, but they are low-signal (every posting has them), so they are
# reported separately and do not count toward the score.
ROLE_SYNONYMS: dict[str, list[str]] = {
    "engineer": ["developer", "programmer", "swe"],
    "backend": ["back end", "back-end"],
    "frontend": ["front end", "front-end"],
    "full stack": ["fullstack", "full-stack"],
}

SKILL_WEIGHT = 3
TOP_KEYWORDS = 25
MAX_PHRASE_WORDS = 3

# ---------------------------------------------------------------- lookup tables

SKILLS = frozenset(SKILL_ALIASES)
ROLES = frozenset(ROLE_SYNONYMS)

ALIASES: dict[str, str] = {}
for _canon, _others in {**SKILL_ALIASES, **ROLE_SYNONYMS}.items():
    ALIASES[_canon] = _canon
    for _alias in _others:
        ALIASES[_alias] = _canon

# Keep tech tokens such as c++, c#, node.js, ci/cd, .net intact.
_TOKEN = re.compile(r"\.?[a-z][a-z0-9+#]*(?:[./][a-z0-9+#]+)*|[0-9]+\+?", re.I)


_CONTRACTION = re.compile(r"['\u2019]\w*")  # "We're" -> "We", "don't" -> "don"


def _raw_tokens(text: str) -> list[str]:
    return [t.lower().rstrip(".") for t in _TOKEN.findall(_CONTRACTION.sub("", text))]


def _singular(word: str) -> str | None:
    if len(word) > 3 and word.isalpha() and word.endswith("s") and not word.endswith(("ss", "us")):
        return word[:-1]
    return None


def _forms(term: str) -> set[str]:
    """The term plus its singular, so "APIs" satisfies "API" (and back). Terms stay as written."""
    forms = {term}
    singular = _singular(term)
    if singular:
        forms.add(singular)
    return forms


def _lookup(phrase: str) -> str | None:
    """Canonical term for a known phrase/alias, trying the plural-folded form of the last word."""
    if phrase in ALIASES:
        return ALIASES[phrase]
    head, _, last = phrase.rpartition(" ")
    singular = _singular(last)
    if singular:
        folded = f"{head} {singular}" if head else singular
        return ALIASES.get(folded)
    return None


def tokenize(text: str) -> list[str]:
    """Single words with stop words, bare numbers and one-letter noise removed."""
    return [
        t
        for t in _raw_tokens(text)
        if t not in STOP_WORDS and not t.isdigit() and (len(t) >= 2 or t in {"c", "r"})
    ]


def extract_terms(text: str) -> list[str]:
    """Canonical terms in reading order (repeats kept, so callers can count emphasis)."""
    tokens = _raw_tokens(text)
    terms: list[str] = []
    i = 0
    while i < len(tokens):
        for n in range(min(MAX_PHRASE_WORDS, len(tokens) - i), 1, -1):  # longest phrase first, n >= 2
            canon = _lookup(" ".join(tokens[i : i + n]))
            if canon:
                terms.append(canon)
                i += n
                break
        else:
            tok = tokens[i]
            i += 1
            canon = _lookup(tok)
            if canon:
                terms.append(canon)
            elif tok not in STOP_WORDS and not tok.isdigit() and (len(tok) >= 2 or tok in {"c", "r"}):
                terms.append(tok)
    return terms


def weighted_keywords(job_description: str, limit: int | None = TOP_KEYWORDS) -> list[tuple[str, int, int]]:
    """(term, count, weight), most important first; ties break alphabetically for stable output."""
    counts = Counter(extract_terms(job_description))
    rows = [(t, c, c * (SKILL_WEIGHT if t in SKILLS else 1)) for t, c in counts.items()]
    rows.sort(key=lambda r: (-r[2], -r[1], r[0]))
    return rows[:limit]


def match(resume_text: str, job_description: str) -> dict:
    all_terms = weighted_keywords(job_description, limit=None)
    roles = [r for r in all_terms if r[0] in ROLES]
    keywords = [r for r in all_terms if r[0] not in ROLES][:TOP_KEYWORDS]

    resume_forms: set[str] = set()
    for term in extract_terms(resume_text):
        resume_forms |= _forms(term)

    def covered(term: str) -> bool:
        return bool(_forms(term) & resume_forms)

    matched = [k for k in keywords if covered(k[0])]
    missing = [k for k in keywords if not covered(k[0])]
    total = sum(w for _, _, w in keywords)
    score = round(100 * sum(w for _, _, w in matched) / total) if total else 0

    def hits(rows):
        return [{"keyword": t, "count": c, "weight": w} for t, c, w in rows]

    return {
        "score": score,
        "matched": hits(matched),
        "missing": hits(missing),
        "roles": [{"keyword": t, "count": c, "matched": covered(t)} for t, c, _ in roles],
    }
