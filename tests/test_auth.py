import re
from datetime import timedelta

import pytest
from conftest import PASSWORD

from app.extensions import db, mail
from app.models import ApiToken, User, utcnow
from app.services.email import reset_token, verify_reset


def test_register_and_public_role_injection(client):
    response = client.post(
        "/auth/register",
        data={
            "username": "NewUser",
            "email": "NEW@example.com",
            "password": PASSWORD,
            "confirm": PASSWORD,
            "role_id": "3",
            "active": "1",
        },
    )
    assert response.status_code == 302
    user = db.session.scalar(db.select(User).where(User.username == "newuser"))
    assert user.email == "new@example.com" and user.role.name == "user"
    assert user.password_hash != PASSWORD and user.check_password(PASSWORD)


@pytest.mark.parametrize(
    "username,email", [("student", "new@example.com"), ("newuser", "STUDENT@example.com")]
)
def test_duplicate_register(client, username, email):
    response = client.post(
        "/auth/register",
        data={"username": username, "email": email, "password": PASSWORD, "confirm": PASSWORD},
    )
    assert response.status_code == 200
    assert "đã được sử dụng" in response.get_data(as_text=True)
    assert db.session.scalar(db.select(db.func.count(User.id))) == 4


@pytest.mark.parametrize(
    "password,email", [("short", "valid@example.com"), (PASSWORD, "bad-email")]
)
def test_invalid_register(client, password, email):
    response = client.post(
        "/auth/register",
        data={"username": "newuser", "email": email, "password": password, "confirm": password},
    )
    assert response.status_code == 200
    assert db.session.scalar(db.select(db.func.count(User.id))) == 4


def test_login_logout_redirect(client, login):
    assert client.get("/dashboard").status_code == 302
    wrong = client.post("/auth/login", data={"username": "student", "password": "wrong"})
    assert "không đúng" in wrong.get_data(as_text=True)
    login()
    assert client.get("/dashboard").status_code == 200
    assert client.post("/auth/logout").status_code == 302
    assert client.get("/dashboard").status_code == 302


@pytest.mark.parametrize("next_url", ["https://evil.example", "//evil.example", "/\\evil.example"])
def test_no_open_redirect(client, next_url):
    response = client.post(
        "/auth/login",
        query_string={"next": next_url},
        data={"username": "student", "password": PASSWORD},
    )
    assert response.location == "/dashboard"


def test_stay_on_same_page_on_login_and_logout(client, login, upload):
    from html import unescape
    from urllib.parse import unquote

    approved_id = upload(approved=True)
    pending_id = upload(approved=False)

    # Guest browsing filtered library sees ?next= preserved on login link
    browse_html = client.get("/resources?q=Flask&page=2").get_data(as_text=True)
    match = re.search(r'href="/auth/login\?next=([^"]+)"', browse_html)
    assert match and unquote(unescape(match.group(1))) == "/resources?q=Flask&page=2"

    # Login with next returns directly to the exact filtered page
    res_login = client.post(
        "/auth/login",
        query_string={"next": "/resources?q=Flask&page=2"},
        data={"username": "student", "password": PASSWORD},
    )
    assert res_login.status_code == 302
    assert res_login.location == "/resources?q=Flask&page=2"

    # Authenticated user on approved resource sees hidden next input on logout form
    detail_html = client.get(f"/resources/{approved_id}").get_data(as_text=True)
    assert f'name="next" value="/resources/{approved_id}"' in detail_html

    # Logging out from approved public page stays right on that page
    res_logout_pub = client.post("/auth/logout", data={"next": f"/resources/{approved_id}"})
    assert res_logout_pub.status_code == 302
    assert res_logout_pub.location == f"/resources/{approved_id}"

    # Logging out from a pending (private) resource sends to login?next= instead of 404
    login("student")
    res_logout_priv = client.post("/auth/logout", data={"next": f"/resources/{pending_id}"})
    assert res_logout_priv.status_code == 302
    assert unquote(res_logout_priv.location) == f"/auth/login?next=/resources/{pending_id}"

    # Logout blocks open redirects just like login
    login("student")
    res_evil = client.post("/auth/logout", data={"next": "https://evil.example"})
    assert res_evil.status_code == 302
    assert res_evil.location == "/"

    # Comment box login link also preserves next
    guest_detail = client.get(f"/resources/{approved_id}").get_data(as_text=True)
    comment_login = re.search(r'Hãy <a[^>]*href="/auth/login\?next=([^"]+)"', guest_detail)
    assert comment_login and unquote(unescape(comment_login.group(1))) == f"/resources/{approved_id}"

    # Wrong password retry still preserves hidden next input
    retry_html = client.post(
        "/auth/login",
        data={"username": "student", "password": "wrong", "next": f"/resources/{approved_id}"},
    ).get_data(as_text=True)
    assert f'name="next" value="/resources/{approved_id}"' in retry_html

    # Logging out from /auth/profile keeps /auth/profile (auth flow routes still blocked)
    login("student")
    res_profile_out = client.post("/auth/logout", data={"next": "/auth/profile"})
    assert res_profile_out.status_code == 302
    assert res_profile_out.location == "/auth/profile"

    # Per-account client storage scope: guest vs student vs admin get distinct opaque scopes
    guest_html = client.get("/").get_data(as_text=True)
    assert 'data-user-scope="guest"' in guest_html
    login("student")
    student_html = client.get("/").get_data(as_text=True)
    assert 'data-user-scope="u-1"' in student_html
    client.post("/auth/logout")
    login("admin")
    admin_html = client.get("/").get_data(as_text=True)
    assert 'data-user-scope="u-4"' in admin_html


def test_logout_from_profile_and_wrong_password_preserves_next(client, login):
    login()
    out = client.post("/auth/logout", data={"next": "/auth/profile"})
    assert out.status_code == 302
    assert out.headers["Location"] == "/auth/profile"

    gate = client.get(out.headers["Location"])
    assert gate.status_code == 302
    assert gate.headers["Location"] == "/auth/login?next=%2Fauth%2Fprofile"

    bad = client.post(
        "/auth/login?next=/auth/profile",
        data={"username": "student", "password": "wrong-password-123", "next": "/auth/profile"},
    )
    assert bad.status_code == 200
    assert 'name="next" value="/auth/profile"' in bad.get_data(as_text=True)

    ok = client.post(
        "/auth/login",
        data={"username": "student", "password": PASSWORD, "next": "/auth/profile"},
    )
    assert ok.status_code == 302
    assert ok.headers["Location"] == "/auth/profile"


def test_csrf_required_and_valid(app, client):
    app.config["WTF_CSRF_ENABLED"] = True
    assert (
        client.post("/auth/login", data={"username": "student", "password": PASSWORD}).status_code
        == 400
    )
    html = client.get("/auth/login").get_data(as_text=True)
    token = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', html).group(1)
    assert (
        client.post(
            "/auth/login", data={"username": "student", "password": PASSWORD, "csrf_token": token}
        ).status_code
        == 302
    )
    assert client.post("/auth/logout").status_code == 400


def test_profile_password_invalidates_tokens(client, login, auth):
    headers = auth()
    login()
    assert (
        client.post(
            "/auth/profile", data={"full_name": "Tên mới", "bio": "Lập trình Python"}
        ).status_code
        == 302
    )
    assert db.session.get(User, 1).full_name == "Tên mới"
    response = client.post(
        "/auth/password",
        data={
            "current_password": "wrong",
            "password": "new-password-123",
            "confirm": "new-password-123",
        },
    )
    assert response.status_code == 200
    assert db.session.get(User, 1).check_password(PASSWORD)
    assert (
        client.post(
            "/auth/password",
            data={
                "current_password": PASSWORD,
                "password": "new-password-123",
                "confirm": "new-password-123",
            },
        ).status_code
        == 302
    )
    assert client.get("/api/v1/me", headers=headers).status_code == 401
    assert client.get("/dashboard").status_code == 302


def test_mail_reset_capture_single_use(client):
    with mail.record_messages() as messages:
        response = client.post("/auth/forgot", data={"email": "student@example.com"})
    assert response.status_code == 302 and len(messages) == 1
    assert messages[0].recipients == ["student@example.com"]
    assert "30 phút" in messages[0].body and "<a href=" in messages[0].html
    url = re.search(r"http://[^\s]+", messages[0].body).group(0)
    path = url.split("http://127.0.0.1:5000")[1]
    assert client.get(path).status_code == 200
    assert (
        client.post(
            path, data={"password": "reset-password-123", "confirm": "reset-password-123"}
        ).status_code
        == 302
    )
    assert client.get(path).status_code == 400
    assert db.session.get(User, 1).check_password("reset-password-123")


def test_reset_expired_invalid(app, client):
    token = reset_token(db.session.get(User, 1))
    assert verify_reset(token).id == 1
    assert verify_reset(token + "tamper") is None
    app.config["RESET_MAX_AGE"] = -1
    assert verify_reset(token) is None
    assert client.get("/auth/reset/" + token).status_code == 400


def test_unknown_email_no_message(client):
    with mail.record_messages() as messages:
        assert client.post("/auth/forgot", data={"email": "missing@example.com"}).status_code == 302
    assert messages == []


def test_token_hash_expiry_revocation(client, auth):
    headers = auth()
    token = db.session.scalar(db.select(ApiToken))
    assert headers["Authorization"][7:] not in token.token_hash
    assert client.get("/api/v1/me", headers=headers).status_code == 200
    token.expires_at = utcnow() - timedelta(seconds=1)
    db.session.commit()
    assert client.get("/api/v1/me", headers=headers).status_code == 401
    headers = auth()
    assert client.delete("/api/v1/auth/tokens/current", headers=headers).status_code == 204
    assert client.get("/api/v1/me", headers=headers).status_code == 401


def test_cookie_is_not_api_auth(client, login):
    login()
    assert client.get("/api/v1/me").status_code == 401
    assert client.post("/api/v1/posts", json={}).status_code == 401


def test_admin_lock_role_and_self_protection(client, login, auth):
    token = auth()
    login("admin")
    assert client.post("/admin/users/1", data={"role_id": 2}).status_code == 302
    assert not db.session.get(User, 1).active
    assert client.get("/api/v1/me", headers=token).status_code == 401
    assert client.post("/admin/users/4", data={"role_id": 1}).status_code == 400
    assert db.session.get(User, 4).is_admin
