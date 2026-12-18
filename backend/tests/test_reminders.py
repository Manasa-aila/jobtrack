import logging
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app.db import session as db_session
from app.models.reminder import Reminder
from app.worker import mailer, tasks
from tests.conftest import register_and_login

BASE = "/api/v1"


def future(hours=24) -> str:
    return (datetime.now(UTC) + timedelta(hours=hours)).isoformat()


def make_app(client, h, company="Acme"):
    r = client.post(f"{BASE}/applications", json={"company": company, "role": "Dev"}, headers=h)
    assert r.status_code == 201
    return r.json()


# ---------------- API ----------------


def test_reminder_endpoints_require_auth(client: TestClient):
    assert (
        client.post(f"{BASE}/applications/{uuid.uuid4()}/reminders", json={"remind_at": future()}).status_code
        == 401
    )
    assert client.delete(f"{BASE}/reminders/{uuid.uuid4()}").status_code == 401


def test_create_reminder_and_see_it_on_the_application(client: TestClient):
    h = register_and_login(client, "a@b.com")
    app = make_app(client, h)
    r = client.post(f"{BASE}/applications/{app['id']}/reminders", json={"remind_at": future()}, headers=h)
    assert r.status_code == 201
    assert r.json()["sent"] is False and r.json()["application_id"] == app["id"]
    detail = client.get(f"{BASE}/applications/{app['id']}", headers=h).json()
    assert [x["id"] for x in detail["reminders"]] == [r.json()["id"]]


def test_reminder_validation(client: TestClient):
    h = register_and_login(client, "a@b.com")
    app = make_app(client, h)
    url = f"{BASE}/applications/{app['id']}/reminders"
    past = (datetime.now(UTC) - timedelta(minutes=1)).isoformat()
    assert client.post(url, json={"remind_at": past}, headers=h).status_code == 422
    assert client.post(url, json={"remind_at": "tomorrow"}, headers=h).status_code == 422
    assert client.post(url, json={}, headers=h).status_code == 422
    assert (
        client.post(
            f"{BASE}/applications/{uuid.uuid4()}/reminders", json={"remind_at": future()}, headers=h
        ).status_code
        == 404
    )


def test_delete_reminder(client: TestClient):
    h = register_and_login(client, "a@b.com")
    app = make_app(client, h)
    rid = client.post(
        f"{BASE}/applications/{app['id']}/reminders", json={"remind_at": future()}, headers=h
    ).json()["id"]
    assert client.delete(f"{BASE}/reminders/{rid}", headers=h).status_code == 204
    assert client.delete(f"{BASE}/reminders/{rid}", headers=h).status_code == 404
    assert client.get(f"{BASE}/applications/{app['id']}", headers=h).json()["reminders"] == []


def test_users_cannot_create_or_delete_reminders_on_others_data(client: TestClient):
    alice = register_and_login(client, "alice@example.com")
    bob = register_and_login(client, "bob@example.com")
    app = make_app(client, alice)
    rid = client.post(
        f"{BASE}/applications/{app['id']}/reminders", json={"remind_at": future()}, headers=alice
    ).json()["id"]

    assert (
        client.post(
            f"{BASE}/applications/{app['id']}/reminders", json={"remind_at": future()}, headers=bob
        ).status_code
        == 404
    )
    assert client.delete(f"{BASE}/reminders/{rid}", headers=bob).status_code == 404
    # still there for Alice
    assert len(client.get(f"{BASE}/applications/{app['id']}", headers=alice).json()["reminders"]) == 1


# ---------------- worker ----------------


@pytest.fixture()
def worker_env(client, session_factory: sessionmaker, monkeypatch):
    """Point the worker at the test DB and capture emails instead of sending them."""
    monkeypatch.setattr(db_session, "SessionLocal", session_factory)
    sent: list[tuple[str, str, str]] = []
    monkeypatch.setattr(mailer, "send_email", lambda to, subject, body: sent.append((to, subject, body)))
    # .delay() and retries run inline and instantly in tests (no broker needed).
    tasks.celery_app.conf.task_always_eager = True
    yield sent
    tasks.celery_app.conf.task_always_eager = False


def seed_reminder(client, session_factory, *, due: bool, email="a@b.com", company="Acme") -> uuid.UUID:
    h = register_and_login(client, email)
    app = make_app(client, h, company)
    with session_factory() as db:
        r = Reminder(
            application_id=uuid.UUID(app["id"]),
            remind_at=datetime.now(UTC) + timedelta(hours=-1 if due else 5),
        )
        db.add(r)
        db.commit()
        return r.id


def is_sent(session_factory, rid) -> bool:
    with session_factory() as db:
        return db.get(Reminder, rid).sent


def test_due_reminder_is_emailed_once_and_marked_sent(client, session_factory, worker_env):
    rid = seed_reminder(client, session_factory, due=True)
    assert tasks.send_due_reminders.apply().get() == 1
    assert len(worker_env) == 1
    to, subject, body = worker_env[0]
    assert to == "a@b.com" and "Acme" in subject and "Dev" in subject
    assert is_sent(session_factory, rid)

    # A second beat tick finds nothing to do: no duplicate email.
    assert tasks.send_due_reminders.apply().get() == 0
    assert len(worker_env) == 1


def test_future_reminder_is_left_alone(client, session_factory, worker_env):
    rid = seed_reminder(client, session_factory, due=False)
    assert tasks.send_due_reminders.apply().get() == 0
    assert worker_env == [] and not is_sent(session_factory, rid)


def test_send_reminder_email_is_idempotent(client, session_factory, worker_env):
    rid = seed_reminder(client, session_factory, due=True)
    assert tasks.send_reminder_email.apply(args=[str(rid)]).get() is True
    assert tasks.send_reminder_email.apply(args=[str(rid)]).get() is False  # already sent
    assert tasks.send_reminder_email.apply(args=[str(uuid.uuid4())]).get() is False  # deleted/unknown
    assert len(worker_env) == 1


def test_failed_email_leaves_reminder_unsent_and_retries(
    client, session_factory, worker_env, monkeypatch, caplog
):
    rid = seed_reminder(client, session_factory, due=True)
    attempts = []

    def boom(to, subject, body):
        attempts.append(1)
        raise ConnectionError("smtp down")

    monkeypatch.setattr(mailer, "send_email", boom)
    with caplog.at_level(logging.ERROR):
        result = tasks.send_reminder_email.apply(args=[str(rid)])

    assert result.failed()
    assert str(rid) in caplog.text and "could not be sent" in caplog.text  # logged with the reminder id
    assert len(attempts) == 4  # first try + 3 retries
    assert not is_sent(session_factory, rid)  # stays due, so the next beat tick tries again

    # Once the mail server is back, the next tick delivers it.
    monkeypatch.setattr(mailer, "send_email", lambda *a: worker_env.append(a))
    assert tasks.send_due_reminders.apply().get() == 1
    assert is_sent(session_factory, rid) and len(worker_env) == 1


def test_each_reminder_goes_to_its_own_user(client, session_factory, worker_env):
    seed_reminder(client, session_factory, due=True, email="alice@example.com", company="AliceCo")
    seed_reminder(client, session_factory, due=True, email="bob@example.com", company="BobCo")
    assert tasks.send_due_reminders.apply().get() == 2
    assert {(to, "AliceCo" in s) for to, s, _ in worker_env} == {
        ("alice@example.com", True),
        ("bob@example.com", False),
    }


def test_email_content_includes_link_and_notes(client, session_factory, worker_env):
    h = register_and_login(client, "a@b.com")
    app = client.post(
        f"{BASE}/applications",
        json={
            "company": "Acme",
            "role": "Dev",
            "job_url": "https://acme.test/jobs/1",
            "notes": "Ask about team size",
        },
        headers=h,
    ).json()
    with session_factory() as db:
        r = Reminder(application_id=uuid.UUID(app["id"]), remind_at=datetime.now(UTC) - timedelta(minutes=1))
        db.add(r)
        db.commit()
    tasks.send_due_reminders.apply().get()
    body = worker_env[0][2]
    assert "https://acme.test/jobs/1" in body and "Ask about team size" in body and "/board" in body


def test_beat_schedule_runs_every_15_minutes():
    entry = tasks.celery_app.conf.beat_schedule["send-due-reminders"]
    assert entry["task"] == "app.worker.tasks.send_due_reminders" and entry["schedule"] == 900
