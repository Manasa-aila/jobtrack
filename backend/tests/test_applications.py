import uuid

from fastapi.testclient import TestClient

from tests.conftest import register_and_login

BASE = "/api/v1/applications"


def make(client, headers, company="Acme", role="Engineer", **extra):
    r = client.post(BASE, json={"company": company, "role": role, **extra}, headers=headers)
    assert r.status_code == 201, r.text
    return r.json()


def test_requires_auth(client: TestClient):
    assert client.get(BASE).status_code == 401
    assert client.post(BASE, json={"company": "a", "role": "b"}).status_code == 401
    assert client.patch(f"{BASE}/{uuid.uuid4()}", json={}).status_code == 401
    assert (
        client.patch(f"{BASE}/{uuid.uuid4()}/move", json={"status": "applied", "position": 1}).status_code
        == 401
    )
    assert client.delete(f"{BASE}/{uuid.uuid4()}").status_code == 401
    assert client.get(f"{BASE}/{uuid.uuid4()}").status_code == 401


def test_create_defaults_and_append_position(client: TestClient):
    h = register_and_login(client, "a@b.com")
    a = make(client, h)
    b = make(client, h, company="Beta")
    assert a["status"] == "wishlist"
    assert b["position"] > a["position"]
    c = make(client, h, company="Gamma", status="applied")
    assert c["position"] > 0  # positions are per status column


def test_create_validation(client: TestClient):
    h = register_and_login(client, "a@b.com")
    assert client.post(BASE, json={"company": "", "role": "x"}, headers=h).status_code == 422
    r = client.post(BASE, json={"company": "a", "role": "b", "salary_min": 10, "salary_max": 5}, headers=h)
    assert r.status_code == 422


def test_list_filters_and_pagination(client: TestClient):
    h = register_and_login(client, "a@b.com")
    for i in range(5):
        make(client, h, company=f"Co{i}", role="Backend Dev")
    make(client, h, company="Special_Inc", role="Designer", status="applied")
    make(client, h, company="Other", role="100% Remote", status="applied")

    r = client.get(BASE, params={"size": 3, "page": 1}, headers=h).json()
    assert r["total"] == 7 and len(r["items"]) == 3
    r2 = client.get(BASE, params={"size": 3, "page": 3}, headers=h).json()
    assert len(r2["items"]) == 1

    applied = client.get(BASE, params={"status": "applied"}, headers=h).json()
    assert applied["total"] == 2
    assert {i["status"] for i in applied["items"]} == {"applied"}

    assert client.get(BASE, params={"q": "designer"}, headers=h).json()["total"] == 1
    # LIKE wildcards in the search term are literal
    assert client.get(BASE, params={"q": "_"}, headers=h).json()["total"] == 1
    assert client.get(BASE, params={"q": "%"}, headers=h).json()["total"] == 1

    assert client.get(BASE, params={"status": "bogus"}, headers=h).status_code == 422
    assert client.get(BASE, params={"size": 1000}, headers=h).status_code == 422
    assert client.get(BASE, params={"page": 0}, headers=h).status_code == 422


def test_patch(client: TestClient):
    h = register_and_login(client, "a@b.com")
    app = make(client, h, salary_min=50, salary_max=100)
    r = client.patch(f"{BASE}/{app['id']}", json={"notes": "call Tue", "location": "Remote"}, headers=h)
    assert r.status_code == 200
    assert r.json()["notes"] == "call Tue" and r.json()["company"] == "Acme"
    # salary checked against the stored value too
    assert client.patch(f"{BASE}/{app['id']}", json={"salary_min": 500}, headers=h).status_code == 422
    # status can't be changed through PATCH
    assert client.patch(f"{BASE}/{app['id']}", json={"status": "offer"}, headers=h).status_code == 422
    assert client.patch(f"{BASE}/{uuid.uuid4()}", json={"notes": "x"}, headers=h).status_code == 404


def test_move_changes_one_row_and_records_history(client: TestClient):
    h = register_and_login(client, "a@b.com")
    a = make(client, h, company="A")
    b = make(client, h, company="B")
    r = client.patch(f"{BASE}/{a['id']}/move", json={"status": "applied", "position": 512.5}, headers=h)
    assert r.status_code == 200
    assert r.json()["status"] == "applied" and r.json()["position"] == 512.5
    # the neighbour is untouched
    other = [i for i in client.get(BASE, headers=h).json()["items"] if i["id"] == b["id"]][0]
    assert other["position"] == b["position"] and other["status"] == "wishlist"

    # reorder inside the same column: no extra history row
    client.patch(f"{BASE}/{a['id']}/move", json={"status": "applied", "position": 10}, headers=h)
    hist = client.get(f"{BASE}/{a['id']}", headers=h).json()["history"]
    assert [(x["from_status"], x["to_status"]) for x in hist] == [(None, "wishlist"), ("wishlist", "applied")]

    assert (
        client.patch(f"{BASE}/{a['id']}/move", json={"status": "nope", "position": 1}, headers=h).status_code
        == 422
    )


def test_delete(client: TestClient):
    h = register_and_login(client, "a@b.com")
    app = make(client, h)
    assert client.delete(f"{BASE}/{app['id']}", headers=h).status_code == 204
    assert client.delete(f"{BASE}/{app['id']}", headers=h).status_code == 404
    assert client.get(BASE, headers=h).json()["total"] == 0


def test_users_cannot_see_or_touch_each_others_data(client: TestClient):
    """Tenancy: every endpoint is scoped to the authenticated user."""
    alice = register_and_login(client, "alice@example.com")
    bob = register_and_login(client, "bob@example.com")
    secret = make(client, alice, company="AliceSecretCorp", notes="private")
    make(client, bob, company="BobCorp")

    # list never leaks, even when searching for the other user's data
    bob_list = client.get(BASE, headers=bob).json()
    assert bob_list["total"] == 1 and bob_list["items"][0]["company"] == "BobCorp"
    assert client.get(BASE, params={"q": "AliceSecret"}, headers=bob).json()["total"] == 0

    url = f"{BASE}/{secret['id']}"
    # read/modify/move/delete someone else's row -> 404 (not 403, so existence isn't revealed)
    assert client.patch(url, json={"notes": "pwned"}, headers=bob).status_code == 404
    assert (
        client.patch(f"{url}/move", json={"status": "offer", "position": 1}, headers=bob).status_code == 404
    )
    assert client.delete(url, headers=bob).status_code == 404

    # and Alice's data is unchanged
    alice_item = client.get(BASE, headers=alice).json()["items"][0]
    assert alice_item["notes"] == "private" and alice_item["status"] == "wishlist"
    assert client.get(BASE, headers=alice).json()["total"] == 1


def test_get_detail_includes_history_in_order(client: TestClient):
    h = register_and_login(client, "a@b.com")
    a = make(client, h)
    client.patch(f"{BASE}/{a['id']}/move", json={"status": "applied", "position": 5}, headers=h)
    client.patch(f"{BASE}/{a['id']}/move", json={"status": "interview", "position": 5}, headers=h)
    r = client.get(f"{BASE}/{a['id']}", headers=h)
    assert r.status_code == 200
    hist = [(x["from_status"], x["to_status"]) for x in r.json()["history"]]
    assert hist == [(None, "wishlist"), ("wishlist", "applied"), ("applied", "interview")]
    assert client.get(f"{BASE}/{uuid.uuid4()}", headers=h).status_code == 404
    assert client.get(f"{BASE}/not-a-uuid", headers=h).status_code == 422


def test_sort(client: TestClient):
    h = register_and_login(client, "a@b.com")
    for name in ["bravo", "Alpha", "charlie"]:
        make(client, h, company=name)

    def names(sort):
        return [i["company"] for i in client.get(BASE, params={"sort": sort}, headers=h).json()["items"]]

    assert names("company") == ["Alpha", "bravo", "charlie"]
    assert names("-company") == ["charlie", "bravo", "Alpha"]
    stamps = [
        i["created_at"] for i in client.get(BASE, params={"sort": "-created_at"}, headers=h).json()["items"]
    ]
    assert stamps == sorted(stamps, reverse=True)  # ties are possible on coarse clocks
    assert client.get(BASE, params={"sort": "salary"}, headers=h).status_code == 422


def test_job_url_validation(client: TestClient):
    h = register_and_login(client, "a@b.com")
    for bad in ["javascript:alert(1)", "not a url", "ftp://x.com/job"]:
        r = client.post(BASE, json={"company": "a", "role": "b", "job_url": bad}, headers=h)
        assert r.status_code == 422, bad
    ok = client.post(BASE, json={"company": "a", "role": "b", "job_url": "https://x.com/jobs/1"}, headers=h)
    assert ok.status_code == 201
    blank = client.post(BASE, json={"company": "a", "role": "b", "job_url": "  "}, headers=h)
    assert blank.json()["job_url"] is None
    app_id = ok.json()["id"]
    assert client.patch(f"{BASE}/{app_id}", json={"job_url": "javascript:x"}, headers=h).status_code == 422


def test_move_renumbers_column_when_gap_collapses(client: TestClient):
    h = register_and_login(client, "a@b.com")
    a, b, c = (make(client, h, company=n) for n in "ABC")
    # Drop C so close to B that the gap is below the threshold.
    r = client.patch(
        f"{BASE}/{c['id']}/move", json={"status": "wishlist", "position": b["position"] + 1e-9}, headers=h
    )
    assert r.status_code == 200
    items = client.get(BASE, headers=h).json()["items"]
    pos = [i["position"] for i in items]
    assert [i["company"] for i in items] == ["A", "B", "C"]
    assert all(y - x >= 1 for x, y in zip(pos, pos[1:], strict=False))  # respaced


def test_other_users_ids_in_get_are_404(client: TestClient):
    alice = register_and_login(client, "alice@example.com")
    bob = register_and_login(client, "bob@example.com")
    secret = make(client, alice)
    assert client.get(f"{BASE}/{secret['id']}", headers=bob).status_code == 404
