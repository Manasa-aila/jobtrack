"""Unit tests for the JD matcher: phrases, stop words, synonyms, weighting, and the worked example."""

from app.services import jd_match as jd


def kw(rows):
    return [r["keyword"] for r in rows]


# ---------- 1. multi-word skills are single terms ----------


def test_multi_word_skills_are_single_terms():
    terms = jd.extract_terms("Experience with Spring Boot, REST APIs, CI/CD and Node.js required.")
    assert terms == ["spring boot", "rest api", "ci/cd", "node.js"]


def test_phrase_is_not_split_into_its_words():
    terms = jd.extract_terms("Spring Boot and machine learning")
    assert "spring boot" in terms and "machine learning" in terms
    assert "boot" not in terms and "machine" not in terms and "learning" not in terms


def test_longest_phrase_wins_over_shorter_one():
    # "spring boot" must not be read as the standalone skill "spring"
    assert jd.extract_terms("Spring Boot") == ["spring boot"]
    assert jd.extract_terms("Spring") == ["spring"]
    assert jd.extract_terms("GitHub Actions") == ["github actions"]


def test_unknown_words_fall_back_to_single_terms():
    assert jd.extract_terms("Familiar with Haskell") == ["haskell"]


def test_phrase_matching_end_to_end():
    r = jd.match("Built REST APIs with Spring Boot", "We need Spring Boot and REST API design")
    assert set(kw(r["matched"])) == {"rest api", "spring boot"}
    assert r["score"] == 100


# ---------- 2. stop words ----------


def test_generic_words_are_ignored():
    text = "We are hiring! Looking for a strong team player with experience."
    for word in ("hiring", "looking", "team", "experience", "strong"):
        assert word not in jd.extract_terms(text)
    assert jd.match("python", text)["matched"] == []  # nothing meaningful left to score


def test_stop_words_do_not_appear_in_keyword_lists():
    r = jd.match("python", "Hiring a team with experience in Python. Looking for Kubernetes skills.")
    listed = set(kw(r["matched"]) + kw(r["missing"]))
    assert listed == {"python", "kubernetes"}


def test_stop_word_inside_a_known_phrase_is_kept():
    # phrases match before stop words drop: "design" alone is a stop word, "system design" a skill
    assert jd.extract_terms("design") == []
    assert jd.extract_terms("system design") == ["system design"]


def test_contractions_do_not_leave_stray_tokens():
    assert jd.extract_terms("We're hiring, you'll use Python") == ["python"]


# ---------- 3. synonyms ----------


def test_synonym_pairs_match_each_other():
    pairs = [
        ("JS", "JavaScript"),
        ("Postgres", "PostgreSQL"),
        ("K8s", "Kubernetes"),
        ("Golang", "Go"),
        ("Amazon Web Services", "AWS"),
    ]
    for resume_word, jd_word in pairs:
        assert jd.match(resume_word, jd_word)["score"] == 100, (resume_word, jd_word)
        assert jd.match(jd_word, resume_word)["score"] == 100, (jd_word, resume_word)


def test_role_synonyms_match_each_other_but_are_listed_separately():
    for resume_word, jd_word in [
        ("developer", "engineer"),
        ("programmer", "Engineer"),
        ("Back-end", "backend"),
    ]:
        r = jd.match(resume_word, jd_word)
        assert [h["matched"] for h in r["roles"]] == [True], (resume_word, jd_word)
        assert r["matched"] == [] and r["missing"] == []


def test_synonyms_canonicalise_to_one_term():
    assert jd.extract_terms("k8s") == jd.extract_terms("Kubernetes") == ["kubernetes"]
    assert jd.extract_terms("Postgres") == ["postgresql"]
    assert jd.extract_terms("continuous integration") == ["ci/cd"]


def test_plural_and_singular_still_match():
    assert jd.match("REST API", "REST APIs")["score"] == 100
    assert jd.match("microservice", "microservices")["score"] == 100


def test_unrelated_terms_do_not_match():
    assert jd.match("Java", "JavaScript")["score"] == 0


# ---------- 4. ordering by weight ----------


def test_lists_are_sorted_by_weight_most_important_first():
    r = jd.match(
        "",
        "Haskell. Kubernetes, Kubernetes, Kubernetes. Terraform. Terraform. Docker. Erlang. Erlang.",
    )
    weights = [h["weight"] for h in r["missing"]]
    assert weights == sorted(weights, reverse=True)
    # skills (x3) outrank plain words even when the plain word is repeated; frequency orders the rest
    assert kw(r["missing"]) == ["kubernetes", "terraform", "docker", "erlang", "haskell"]


def test_matched_list_is_also_weight_sorted():
    r = jd.match("docker kubernetes haskell", "Docker. Kubernetes Kubernetes. Haskell Haskell Haskell.")
    weights = [h["weight"] for h in r["matched"]]
    assert weights == sorted(weights, reverse=True)
    assert kw(r["matched"])[0] == "kubernetes"  # 2 x 3 = 6 beats haskell's 3 and docker's 3


def test_weight_is_count_times_three_for_skills_only():
    r = jd.match("", "Kubernetes Kubernetes Haskell Haskell")
    by = {h["keyword"]: h for h in r["missing"]}
    assert (by["kubernetes"]["count"], by["kubernetes"]["weight"]) == (2, 6)
    assert (by["haskell"]["count"], by["haskell"]["weight"]) == (2, 2)


def test_ties_break_alphabetically_so_output_is_stable():
    r = jd.match("", "Terraform Ansible Docker")
    assert kw(r["missing"]) == ["ansible", "docker", "terraform"]


def test_score_is_weighted():
    # the important term (x3 and repeated) dominates the score
    heavy = jd.match("kubernetes", "Kubernetes Kubernetes Haskell")["score"]  # 6 / 7
    light = jd.match("haskell", "Kubernetes Kubernetes Haskell")["score"]  # 1 / 7
    assert (heavy, light) == (86, 14)


# ---------- 5. the worked example ----------

RESUME = "Backend developer, Java, Spring Boot, PostgreSQL, Docker, AWS"
JD = "Backend developer needed. Requirements: Java, Spring Boot, Kafka, Kubernetes and PostgreSQL."


def test_worked_example():
    r = jd.match(RESUME, JD)
    assert set(kw(r["matched"])) == {"java", "spring boot", "postgresql"}
    assert set(kw(r["missing"])) == {"kafka", "kubernetes"}
    assert r["score"] == 60  # 3 of 5 equally weighted skills; role words do not inflate it
    assert {(h["keyword"], h["matched"]) for h in r["roles"]} == {("backend", True), ("engineer", True)}


def test_worked_example_with_synonyms_and_noise():
    jd_text = (
        "We're hiring! Looking for a team player with experience in "
        "Java, Spring Boot, Kafka, K8s and Postgres."
    )
    r = jd.match(RESUME, jd_text)
    assert set(kw(r["matched"])) == {"java", "spring boot", "postgresql"}
    assert set(kw(r["missing"])) == {"kafka", "kubernetes"}
    assert r["score"] == 60  # 3 of the 5 equally weighted skills
    listed = set(kw(r["matched"]) + kw(r["missing"]))
    assert not listed & {"hiring", "looking", "team", "experience", "player", "re"}


def test_worked_example_is_deterministic():
    assert jd.match(RESUME, JD) == jd.match(RESUME, JD)


# ---------- 6. role words are separate and unscored ----------


def test_role_words_do_not_count_toward_the_score():
    with_roles = jd.match("python", "Backend Engineer. Python and Kubernetes.")
    without = jd.match("python", "Python and Kubernetes.")
    assert with_roles["score"] == without["score"] == 50
    assert "backend" not in kw(with_roles["matched"] + with_roles["missing"])


def test_unmatched_role_words_are_reported_as_unmatched():
    r = jd.match("python", "Frontend developer. Python.")
    assert {(h["keyword"], h["matched"]) for h in r["roles"]} == {("frontend", False), ("engineer", False)}
    assert r["score"] == 100


def test_job_with_only_role_words_scores_zero_without_crashing():
    r = jd.match("developer", "Backend developer")
    assert r["score"] == 0 and r["matched"] == [] and r["missing"] == []
    assert len(r["roles"]) == 2
