import json
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from sqlalchemy import select

from app.core.config import settings
from app.core.security import ALGORITHM, _reset_key
from app.main import app
from app.models import User
from tests.conftest import PASSWORD, log_in, sign_up

NEW_PASSWORD = "brand-new-password"


async def ask(client, email):
    return await client.post("/api/auth/forgot-password", json={"email": email})


async def reset(client, token, password=NEW_PASSWORD):
    return await client.post("/api/auth/reset-password", json={"token": token, "password": password})


def sent_emails() -> list[dict]:
    return [json.loads(r.content) for r in app.state.speech.calls("email")]


async def token_by_email(client, email) -> str:
    assert (await ask(client, email)).status_code == 200
    return sent_emails()[-1]["textContent"].split("#token=")[1].split()[0]


async def test_reset_link_changes_the_password(anonymous_client):
    email = await sign_up(anonymous_client)
    token = await token_by_email(anonymous_client, email)
    message = sent_emails()[0]
    assert message["to"] == [{"email": email}]
    assert "https://app.example.com/reset-password#token=" in message["textContent"]

    assert (await reset(anonymous_client, token)).status_code == 200
    old = await anonymous_client.post("/api/auth/login", json={"email": email, "password": PASSWORD})
    new = await anonymous_client.post("/api/auth/login", json={"email": email, "password": NEW_PASSWORD})
    assert (old.status_code, new.status_code) == (401, 200)


async def test_reset_link_works_once(anonymous_client):
    token = await token_by_email(anonymous_client, await sign_up(anonymous_client))
    assert (await reset(anonymous_client, token)).status_code == 200
    again = await reset(anonymous_client, token, "another-password")
    assert again.status_code == 400
    assert again.json()["detail"]["error"] == "invalid_reset_token"


async def test_unknown_email_gets_the_same_reply_and_no_email(anonymous_client):
    known = await ask(anonymous_client, await sign_up(anonymous_client))
    assert len(sent_emails()) == 1
    unknown = await ask(anonymous_client, "pytest-nobody@example.com")
    assert (unknown.status_code, unknown.json()) == (known.status_code, known.json())
    assert len(sent_emails()) == 1


async def test_repeated_requests_send_one_email(anonymous_client):
    email = await sign_up(anonymous_client)
    first, second = await ask(anonymous_client, email), await ask(anonymous_client, email.upper())
    assert first.json() == second.json()
    assert len(sent_emails()) == 1


async def test_bad_reset_tokens_are_rejected(anonymous_client):
    email = await sign_up(anonymous_client)
    access_token = (await log_in(anonymous_client, email))["Authorization"].split()[1]
    async with app.state.db_sessionmaker() as db:
        user = (await db.execute(select(User).where(User.email == email))).scalar_one()
    past = datetime.now(timezone.utc) - timedelta(minutes=1)
    bad = {
        "garbage": "not.a.jwt",
        "access token": access_token,
        "expired": jwt.encode({"sub": str(user.id), "exp": past}, _reset_key(user), algorithm=ALGORITHM),
        "no expiry": jwt.encode({"sub": str(user.id)}, _reset_key(user), algorithm=ALGORITHM),
        "no user": jwt.encode({"exp": past}, "x" * 40, algorithm=ALGORITHM),
        "odd id": jwt.encode({"sub": "42"}, "x" * 40, algorithm=ALGORITHM),
    }
    for name, token in bad.items():
        assert (await reset(anonymous_client, token)).status_code == 400, name
    await log_in(anonymous_client, email)  # the password is unchanged


async def test_reset_token_is_not_an_access_token(anonymous_client):
    token = await token_by_email(anonymous_client, await sign_up(anonymous_client))
    response = await anonymous_client.get("/api/interview/history", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401


@pytest.mark.parametrize("password", ["short", "x" * 73])
async def test_new_password_follows_the_register_rules(anonymous_client, password):
    token = await token_by_email(anonymous_client, await sign_up(anonymous_client))
    assert (await reset(anonymous_client, token, password)).status_code == 422


async def test_email_not_configured(anonymous_client, monkeypatch):
    monkeypatch.setattr(settings, "brevo_api_key", "")
    response = await ask(anonymous_client, "pytest-nobody@example.com")
    assert response.status_code == 503
    assert response.json()["detail"]["error"] == "email_not_configured"


async def test_email_failure_is_logged_without_the_link(anonymous_client, caplog):
    email = await sign_up(anonymous_client)
    app.state.speech.fail("email", 401)
    assert (await ask(anonymous_client, email)).status_code == 200
    record = next(r for r in caplog.records if r.message == "password reset email failed")
    assert record.upstream_status == 401
    assert "token=" not in caplog.text and email not in caplog.text
