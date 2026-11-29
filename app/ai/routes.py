import json

from flask import Blueprint, current_app, jsonify, render_template, request
from flask_login import current_user, login_required
from flask_wtf import FlaskForm
from wtforms import BooleanField, SelectField, SubmitField, TextAreaField
from wtforms.fields.choices import SelectChoice
from wtforms.validators import DataRequired, Length

from .errors import AIError
from .service import answer
from .writing import suggest_tags, summarize_text

bp = Blueprint("ai", __name__, url_prefix="/ai")


class AssistantForm(FlaskForm):
    question = TextAreaField(
        "Bạn muốn tìm hiểu điều gì?", validators=[DataRequired(), Length(min=3, max=1200)]
    )
    provider = SelectField(
        "Chế độ trả lời",
        choices=[
            SelectChoice("openrouter", "AI thật · OpenRouter Free Router"),
            SelectChoice("ollama", "AI cục bộ · Ollama (offline)"),
            SelectChoice("gemini", "AI thật · Google Gemini API"),
            SelectChoice("demo", "Demo offline · Không dùng LLM"),
        ],
    )
    consent = BooleanField(
        "Tôi đồng ý gửi câu hỏi và các đoạn học liệu công khai được truy hồi tới nhà cung cấp AI đám mây (OpenRouter / Google Gemini)."
    )
    submit = SubmitField("Gửi câu hỏi ↗")


@bp.route("/assistant", methods=["GET", "POST"])
@login_required
def assistant():
    form = AssistantForm()
    result, error, status = None, None, 200
    if request.method == "GET":
        form.provider.data = current_app.config["LLM_PROVIDER"]
    if form.validate_on_submit():
        history = None
        raw_history = request.form.get("history")
        if raw_history:
            try:
                parsed = json.loads(raw_history)
                if isinstance(parsed, list):
                    history = parsed
            except (ValueError, TypeError):
                history = None
        try:
            result = answer(
                form.question.data,
                current_user.id,
                form.provider.data,
                form.consent.data,
                history=history,
            )
        except AIError as exc:
            error, status = exc.message, exc.status
    elif request.method == "POST":
        status = 400
    if request.method == "POST" and request.accept_mimetypes.best == "application/json":
        if status != 200:
            return jsonify(
                error=error or "Vui lòng kiểm tra câu hỏi và chế độ trả lời.",
                fields=form.errors,
            ), status
        return jsonify(
            data={
                "html": render_template(
                    "ai/_exchange.html", question=form.question.data, result=result
                )
            }
        )
    return render_template(
        "ai/assistant.html",
        title="Trợ lý học tập AI",
        form=form,
        result=result,
        error=error,
        configured=bool(current_app.config["OPENROUTER_API_KEY"]),
        ollama_model=current_app.config["OLLAMA_MODEL"],
        ollama_base_url=current_app.config["OLLAMA_BASE_URL"],
        gemini_configured=bool(current_app.config["GEMINI_API_KEY"]),
        gemini_model=current_app.config["GEMINI_MODEL"],
    ), status


@bp.route("/suggest", methods=["POST"])
@login_required
def suggest():
    if request.is_json:
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return jsonify(error="Dữ liệu JSON không hợp lệ."), 400
    else:
        payload = request.form
    title = str(payload.get("title") or "").strip()[:300]
    text = str(
        payload.get("text")
        or payload.get("description")
        or payload.get("body_source")
        or ""
    ).strip()[:12000]
    if len(f"{title} {text}".strip()) < 10:
        return (
            jsonify(error="Cần nhập tiêu đề hoặc nội dung tối thiểu 10 ký tự để gợi ý."),
            400,
        )
    return jsonify(
        data={
            "tags": suggest_tags(title, text),
            "summary": summarize_text(title, text),
        }
    )
