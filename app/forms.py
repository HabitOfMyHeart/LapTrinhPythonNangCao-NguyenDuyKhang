from flask_wtf import FlaskForm
from flask_wtf.file import FileField
from wtforms import (
    BooleanField,
    PasswordField,
    SelectField,
    StringField,
    SubmitField,
    TextAreaField,
)
from wtforms.fields.choices import SelectChoice
from wtforms.validators import DataRequired, Email, EqualTo, Length, Optional, Regexp


class ActionForm(FlaskForm):
    submit = SubmitField("Xác nhận")


class LoginForm(FlaskForm):
    username = StringField("Tên đăng nhập", validators=[DataRequired(), Length(max=40)])
    password = PasswordField("Mật khẩu", validators=[DataRequired(), Length(max=128)])
    submit = SubmitField("Đăng nhập")


class RegisterForm(LoginForm):
    username = StringField(
        "Tên đăng nhập",
        validators=[
            DataRequired(),
            Regexp(r"^[a-zA-Z0-9_]{3,40}$", message="Dùng 3–40 chữ, số hoặc dấu gạch dưới."),
        ],
    )
    email = StringField("Email", validators=[DataRequired(), Email(), Length(max=254)])
    password = PasswordField(
        "Mật khẩu (tối thiểu 10 ký tự)", validators=[DataRequired(), Length(min=10, max=128)]
    )
    confirm = PasswordField(
        "Nhập lại mật khẩu",
        validators=[DataRequired(), EqualTo("password", message="Mật khẩu không khớp.")],
    )
    submit = SubmitField("Tạo tài khoản")


class ProfileForm(FlaskForm):
    full_name = StringField("Tên hiển thị", validators=[DataRequired(), Length(max=100)])
    bio = TextAreaField("Giới thiệu", validators=[Length(max=1000)])
    submit = SubmitField("Lưu hồ sơ")


class PasswordForm(FlaskForm):
    password = PasswordField("Mật khẩu mới", validators=[DataRequired(), Length(min=10, max=128)])
    confirm = PasswordField("Nhập lại mật khẩu", validators=[DataRequired(), EqualTo("password")])
    submit = SubmitField("Đổi mật khẩu")


class ChangePasswordForm(PasswordForm):
    current_password = PasswordField(
        "Mật khẩu hiện tại", validators=[DataRequired(), Length(max=128)]
    )


class ResetRequestForm(FlaskForm):
    email = StringField("Email đăng ký", validators=[DataRequired(), Email(), Length(max=254)])
    submit = SubmitField("Yêu cầu khôi phục")


class ContentForm(FlaskForm):
    title = StringField("Tiêu đề", validators=[DataRequired(), Length(min=3, max=200)])
    subject_id = SelectField("Môn học", coerce=int, validators=[DataRequired()])
    category_id = SelectField("Chuyên mục", coerce=int, validators=[DataRequired()])
    submit = SubmitField("Lưu nội dung")


class ResourceForm(ContentForm):
    description = TextAreaField(
        "Mô tả học liệu", validators=[DataRequired(), Length(min=10, max=10000)]
    )
    tags = StringField("Thẻ (phân cách bằng dấu phẩy)", validators=[Length(max=240)])
    file = FileField("Tệp PDF / DOCX / PPTX (tối đa 10 MB)")


class PostForm(ContentForm):
    body_source = TextAreaField(
        "Nội dung Markdown", validators=[DataRequired(), Length(min=10, max=30000)]
    )
    is_published = BooleanField("Công khai", default=True)


class CommentForm(FlaskForm):
    body = TextAreaField("Bình luận", validators=[DataRequired(), Length(max=2000)])
    submit = SubmitField("Gửi bình luận")


class ModerationForm(FlaskForm):
    action = SelectField(
        "Quyết định",
        choices=[
            SelectChoice("approve", "Phê duyệt"),
            SelectChoice("reject", "Từ chối"),
            SelectChoice("hide", "Ẩn học liệu"),
            SelectChoice("restore", "Khôi phục công khai"),
        ],
    )
    reason = TextAreaField("Lý do (bắt buộc khi từ chối / ẩn)", validators=[Length(max=1000)])
    submit = SubmitField("Lưu quyết định")


class TaxonomyForm(FlaskForm):
    name = StringField("Tên", validators=[DataRequired(), Length(max=100)])
    description = TextAreaField("Mô tả", validators=[Optional(), Length(max=2000)])
    submit = SubmitField("Lưu")


class UserAdminForm(FlaskForm):
    role_id = SelectField("Vai trò", coerce=int, validators=[DataRequired()])
    active = BooleanField("Cho phép đăng nhập")
    submit = SubmitField("Cập nhật tài khoản")
