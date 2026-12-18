import uuid
from datetime import UTC, date, datetime, timedelta

from fastapi.testclient import TestClient

from app.models.application import ApplicationStatus as S
from app.services import stats as svc
from tests.conftest import register_and_login

T0 = datetime(2026, 1, 1, tzinfo=UTC)
A, B, C = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()


def tr(app, status, days):
    return svc.Transition(app, status, T0 + timedelta(days=days))


HISTORY = [
    # A: wishlist 2d -> applied 5d -> interview 10d -> offer (still there)
    tr(A, S.wishlist, 0),
    tr(A, S.applied, 2),
    tr(A, S.interview, 7),
    tr(A, S.offer, 17),
    # B: applied directly, then rejected after 4d
    tr(B, S.applied, 0),
    tr(B, S.rejected, 4),
    # C: never leaves wishlist
    tr(C, S.wishlist, 0),
]


def test_funnel_counts_how_far_each_card_got():
    f = dict(svc.funnel(HISTORY))
    assert f == {S.wishlist: 3, S.applied: 2, S.interview: 1, S.offer: 1, S.rejected: 1}


def test_funnel_counts_skipped_columns_and_never_widens():
    skipper = uuid.uuid4()
    f = dict(svc.funnel([tr(skipper, S.wishlist, 0), tr(skipper, S.offer, 1)]))
    assert f[S.applied] == 1 and f[S.interview] == 1 and f[S.offer] == 1
    counts = [f[s] for s in svc.LADDER]
    assert counts == sorted(counts, reverse=True)


def test_response_rate_ignores_unapplied_cards():
    applied, responded, rate = svc.response_rate(HISTORY)
    assert (applied, responded) == (2, 2) and rate == 1.0  # C never applied
    assert svc.response_rate([tr(C, S.wishlist, 0)]) == (0, 0, None)
    ghosted = uuid.uuid4()
    assert svc.response_rate(HISTORY + [tr(ghosted, S.applied, 3)])[2] == 2 / 3


def test_avg_days_per_stage_uses_completed_visits_only():
    avg = svc.avg_days_per_stage(HISTORY)
    assert avg[S.wishlist] == 2.0  # A: 2d; C never left, so it isn't counted
    assert avg[S.applied] == 4.5  # A: 5d, B: 4d
    assert avg[S.interview] == 10.0
    assert avg[S.offer] is None and avg[S.rejected] is None  # nobody has left these yet


def test_weekly_counts_zero_fills_and_buckets_by_monday():
    today = date(2026, 12, 17)  # a Thursday; its week starts Mon 2026-12-14
    created = [
        datetime(2026, 12, 14, 0, 5, tzinfo=UTC),  # Monday, this week
        datetime(2026, 12, 20, 23, 59, tzinfo=UTC),  # Sunday, this week
        datetime(2026, 12, 7, 12, tzinfo=UTC),  # previous week
        datetime(2026, 1, 1, tzinfo=UTC),  # outside the window
        datetime(2026, 12, 8),  # naive (SQLite) -> treated as UTC
    ]
    points = svc.weekly_counts(created, weeks=4, today=today)
    assert points == [
        (date(2026, 11, 23), 0),
        (date(2026, 11, 30), 0),
        (date(2026, 12, 7), 2),
        (date(2026, 12, 14), 2),
    ]


# ---------- API ----------


def _make(client, h, company, status="wishlist"):
    r = client.post(
        "/api/v1/applications", json={"company": company, "role": "Dev", "status": status}, headers=h
    )
    assert r.status_code == 201
    return r.json()


def _move(client, h, app, status):
    assert (
        client.patch(
            f"/api/v1/applications/{app['id']}/move", json={"status": status, "position": 1}, headers=h
        ).status_code
        == 200
    )


def test_stats_require_auth(client: TestClient):
    for path in ("summary", "funnel", "weekly"):
        assert client.get(f"/api/v1/stats/{path}").status_code == 401


def test_stats_empty_account(client: TestClient):
    h = register_and_login(client, "a@b.com")
    s = client.get("/api/v1/stats/summary", headers=h).json()
    assert s["total"] == 0 and s["response_rate"] is None
    assert s["by_status"] == {k: 0 for k in ("wishlist", "applied", "interview", "offer", "rejected")}
    assert all(c["count"] == 0 for c in client.get("/api/v1/stats/funnel", headers=h).json())
    weekly = client.get("/api/v1/stats/weekly", headers=h).json()
    assert len(weekly) == 12 and sum(w["count"] for w in weekly) == 0


def test_stats_reflect_moves(client: TestClient):
    h = register_and_login(client, "a@b.com")
    a = _make(client, h, "A")
    b = _make(client, h, "B")
    _make(client, h, "C")
    _move(client, h, a, "applied")
    _move(client, h, a, "interview")
    _move(client, h, b, "applied")

    s = client.get("/api/v1/stats/summary", headers=h).json()
    assert s["total"] == 3
    assert (
        s["by_status"]["wishlist"] == 1
        and s["by_status"]["interview"] == 1
        and s["by_status"]["applied"] == 1
    )
    assert (s["applied_count"], s["responded_count"]) == (2, 1)
    assert s["response_rate"] == 0.5
    assert s["avg_days_per_stage"]["wishlist"] is not None  # A and B left wishlist

    f = {x["stage"]: x["count"] for x in client.get("/api/v1/stats/funnel", headers=h).json()}
    assert f == {"wishlist": 3, "applied": 2, "interview": 1, "offer": 0, "rejected": 0}

    weekly = client.get("/api/v1/stats/weekly", params={"weeks": 4}, headers=h).json()
    assert len(weekly) == 4 and weekly[-1]["count"] == 3  # all created this week
    assert client.get("/api/v1/stats/weekly", params={"weeks": 0}, headers=h).status_code == 422
    assert client.get("/api/v1/stats/weekly", params={"weeks": 53}, headers=h).status_code == 422


def test_stats_are_per_user(client: TestClient):
    alice = register_and_login(client, "alice@example.com")
    bob = register_and_login(client, "bob@example.com")
    a = _make(client, alice, "A")
    _move(client, alice, a, "offer")
    _make(client, bob, "B")

    sb = client.get("/api/v1/stats/summary", headers=bob).json()
    assert sb["total"] == 1 and sb["responded_count"] == 0 and sb["by_status"]["offer"] == 0
    fb = {x["stage"]: x["count"] for x in client.get("/api/v1/stats/funnel", headers=bob).json()}
    assert fb["offer"] == 0 and fb["wishlist"] == 1
    assert sum(w["count"] for w in client.get("/api/v1/stats/weekly", headers=bob).json()) == 1
