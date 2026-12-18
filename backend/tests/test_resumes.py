from fastapi.testclient import TestClient

from app.services import jd_match
from tests.conftest import register_and_login

BASE = "/api/v1"

JD = """
We are hiring a Backend Engineer. You will build REST APIs in Python with FastAPI and PostgreSQL,
deploy with Docker on AWS, and write tests. Experience with Kubernetes and Terraform is a plus.
Python and PostgreSQL are essential. Familiarity with CI/CD and Node.js helps.
"""


# ---------------- pure scoring ----------------


def test_tokenize_drops_stop_words_and_folds_plurals():
    toks = jd_match.tokenize("We build APIs with the Python and Node.js, C++ and C#")
    assert "apis" in toks and "python" in toks and "node.js" in toks and "c++" in toks and "c#" in toks
    assert "the" not in toks and "with" not in toks and "we" not in toks


def test_plural_and_singular_match_each_other():
    assert jd_match.match("I design REST API endpoints", "REST APIs")["score"] == 100
    assert jd_match.match("I design REST APIs", "REST API")["score"] == 100


def test_match_scores_coverage_and_lists_gaps():
    resume = "Python developer. Built FastAPI services on PostgreSQL, shipped with Docker."
    r = jd_match.match(resume, JD)
    matched = {h["keyword"] for h in r["matched"]}
    missing = {h["keyword"] for h in r["missing"]}
    assert {"python", "fastapi", "postgresql", "docker"} <= matched
    assert {"kubernetes", "terraform"} <= missing
    assert 0 < r["score"] < 100


def test_match_extremes():
    assert jd_match.match(JD, JD)["score"] == 100
    assert jd_match.match("Pastry chef with a love of sourdough", JD)["score"] == 0
    assert jd_match.match("anything", "the and of")["score"] == 0  # no keywords -> 0, not a crash


def test_match_is_case_insensitive_and_weights_repeated_terms():
    heavy = jd_match.match("python", "python python python kubernetes")["score"]
    light = jd_match.match("kubernetes", "python python python kubernetes")["score"]
    assert heavy == 75 and light == 25


def test_match_is_deterministic():
    assert jd_match.match("python", JD) == jd_match.match("python", JD)


# ---------------- API ----------------


def make_resume(client, h, title="Main", text="Python and FastAPI engineer"):
    r = client.post(f"{BASE}/resumes", json={"title": title, "text_content": text}, headers=h)
    assert r.status_code == 201, r.text
    return r.json()


def test_resume_endpoints_require_auth(client: TestClient):
    assert client.get(f"{BASE}/resumes").status_code in (401, 403)
    assert client.post(f"{BASE}/jd-match", json={}).status_code in (401, 403)


def test_create_list_delete_resume(client: TestClient):
    h = register_and_login(client, "a@example.com")
    r = make_resume(client, h)
    assert [x["id"] for x in client.get(f"{BASE}/resumes", headers=h).json()] == [r["id"]]
    assert client.delete(f"{BASE}/resumes/{r['id']}", headers=h).status_code == 204
    assert client.get(f"{BASE}/resumes", headers=h).json() == []
    assert client.delete(f"{BASE}/resumes/{r['id']}", headers=h).status_code == 404


def test_resume_validation(client: TestClient):
    h = register_and_login(client, "a@example.com")
    for body in ({"title": "", "text_content": "x"}, {"title": "t", "text_content": "   "}, {"title": "t"}):
        assert client.post(f"{BASE}/resumes", json=body, headers=h).status_code == 422


def test_jd_match_endpoint(client: TestClient):
    h = register_and_login(client, "a@example.com")
    r = make_resume(client, h, text="Python FastAPI PostgreSQL Docker")
    res = client.post(f"{BASE}/jd-match", json={"resume_id": r["id"], "job_description": JD}, headers=h)
    assert res.status_code == 200
    body = res.json()
    assert 0 < body["score"] <= 100
    assert any(m["keyword"] == "python" for m in body["matched"])
    assert any(m["keyword"] == "kubernetes" for m in body["missing"])
    assert (
        client.post(
            f"{BASE}/jd-match", json={"resume_id": r["id"], "job_description": ""}, headers=h
        ).status_code
        == 422
    )


def test_users_cannot_see_delete_or_match_with_others_resumes(client: TestClient):
    a = register_and_login(client, "a@example.com")
    b = register_and_login(client, "b@example.com")
    r = make_resume(client, a)
    assert client.get(f"{BASE}/resumes", headers=b).json() == []
    assert client.delete(f"{BASE}/resumes/{r['id']}", headers=b).status_code == 404
    res = client.post(f"{BASE}/jd-match", json={"resume_id": r["id"], "job_description": JD}, headers=b)
    assert res.status_code == 404
    assert len(client.get(f"{BASE}/resumes", headers=a).json()) == 1
