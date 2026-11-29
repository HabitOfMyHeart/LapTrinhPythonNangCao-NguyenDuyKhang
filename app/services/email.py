import hashlib

from flask import current_app, render_template
from flask_mail import Message
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from ..extensions import db, mail
from ..models import User


def serializer():
    return URLSafeTimedSerializer(current_app.secret_key, salt="techhub-reset-v1")


def reset_token(user):
    return serializer().dumps(
        {"id": user.id, "version": hashlib.sha256(user.password_hash.encode()).hexdigest()}
    )


def verify_reset(token):
    try:
        data = serializer().loads(token, max_age=current_app.config["RESET_MAX_AGE"])
        user = db.session.get(User, data["id"])
        if (
            user
            and user.active
            and data["version"] == hashlib.sha256(user.password_hash.encode()).hexdigest()
        ):
            return user
    except (BadSignature, SignatureExpired, KeyError, TypeError):
        pass
    return None


def send_reset(user):
    url = current_app.config["PUBLIC_BASE_URL"].rstrip("/") + "/auth/reset/" + reset_token(user)
    message = Message("TechHub Learning — Khôi phục mật khẩu", recipients=[user.email])
    message.body = (
        f"Khôi phục mật khẩu trong 30 phút: {url}\nNếu không yêu cầu, hãy bỏ qua email này."
    )
    message.html = render_template("auth/email.html", user=user, reset_url=url)
    mail.send(message)
    if current_app.config["MAIL_BACKEND"] == "console":
        print("[MAIL CONSOLE — CHƯA GỬI SMTP]\n" + message.body)
    return message
