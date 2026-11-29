from pathlib import Path

from flask import Flask, jsonify, render_template, request
from sqlalchemy.exc import IntegrityError
from werkzeug.exceptions import HTTPException

from config import settings

from .extensions import csrf, db, login_manager, mail, migrate
from .services.formatting import vietnam_time

ERROR_MESSAGES = {
    400: "Yêu cầu chưa hợp lệ. Vui lòng kiểm tra lại thông tin.",
    403: "Bạn không có quyền truy cập nội dung này.",
    404: "Nội dung bạn tìm không tồn tại hoặc đã được di chuyển.",
    405: "Phương thức truy cập này không được hỗ trợ.",
    409: "Dữ liệu đã thay đổi hoặc đang được sử dụng. Vui lòng thử lại.",
    413: "Tệp tải lên vượt quá dung lượng cho phép.",
    429: "Bạn thao tác quá nhanh. Vui lòng thử lại sau ít phút.",
    500: "Có lỗi xảy ra phía máy chủ. Vui lòng thử lại sau.",
}


def create_app(config=None):
    app = Flask(__name__)
    app.config.update(settings())
    app.config.update(config or {})
    if not app.config["SECRET_KEY"] or not app.config["SQLALCHEMY_DATABASE_URI"]:
        raise RuntimeError("Cần SECRET_KEY và DATABASE_URL trong .env. Xem README.md.")
    if not app.testing and not app.config["SQLALCHEMY_DATABASE_URI"].startswith("mysql+pymysql://"):
        raise RuntimeError("Runtime sản phẩm yêu cầu MySQL + PyMySQL.")
    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)
    for extension in (db, migrate, login_manager, csrf, mail):
        extension.init_app(app, db) if extension is migrate else extension.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Vui lòng đăng nhập để tiếp tục."
    from .models import User

    @login_manager.user_loader
    def load_user(value):
        try:
            uid, version = map(int, value.split(":"))
            user = db.session.get(User, uid)
            return user if user and user.active and user.session_version == version else None
        except (ValueError, TypeError):
            return None

    from .admin.routes import bp as admin
    from .ai.routes import bp as ai
    from .api.routes import bp as api
    from .auth.routes import bp as auth
    from .main.routes import bp as main
    from .posts.routes import bp as posts
    from .resources.routes import bp as resources

    for bp in (auth, main, posts, resources, admin, api, ai):
        app.register_blueprint(bp)
    csrf.exempt(api)  # API accepts Bearer only, never cookie authentication.
    from .cli import register_cli

    register_cli(app)
    from .ai.cli import register_ai_cli

    register_ai_cli(app)

    @app.errorhandler(HTTPException)
    def http_error(error):
        if request.path.startswith("/api/"):
            return jsonify(error={"code": error.code, "message": error.description}), error.code
        description = error.description
        if "description" not in error.__dict__:
            description = ERROR_MESSAGES.get(error.code, description)
        return render_template("error.html", code=error.code, message=description), error.code

    @app.errorhandler(IntegrityError)
    def conflict(error):
        db.session.rollback()
        if request.path.startswith("/api/"):
            return jsonify(
                error={"code": 409, "message": "Dữ liệu trùng hoặc đang được sử dụng."}
            ), 409
        return render_template(
            "error.html", code=409, message="Dữ liệu trùng hoặc đang được sử dụng."
        ), 409

    @app.errorhandler(500)
    def server_error(error):
        db.session.rollback()
        if request.path.startswith("/api/"):
            return jsonify(error={"code": 500, "message": "Lỗi hệ thống."}), 500
        return render_template(
            "error.html", code=500, message="Có lỗi xảy ra. Vui lòng thử lại sau."
        ), 500

    @app.after_request
    def headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "SAMEORIGIN"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["Cache-Control"] = "no-store"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'self'; form-action 'self'; base-uri 'self'"
        )
        return response

    app.add_template_filter(vietnam_time, "vntime")

    @app.context_processor
    def common():
        from .forms import ActionForm

        return {
            "action_form": ActionForm(),
            "status_labels": {
                "pending": "Chờ duyệt",
                "approved": "Đã duyệt",
                "rejected": "Từ chối",
                "hidden": "Đã ẩn",
            },
        }

    return app
