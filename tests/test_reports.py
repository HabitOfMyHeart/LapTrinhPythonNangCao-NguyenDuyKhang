"""Verify exports use the dashboard's access scope and remain portable on Windows."""

import csv
from datetime import datetime, timedelta, timezone
from io import BytesIO, StringIO

import pytest
from PIL import Image

from app.extensions import db
from app.models import Resource, Subject
from app.services.formatting import vietnam_time


def rows(response):
    assert response.status_code == 200
    assert response.data.startswith(b"\xef\xbb\xbf")
    return list(csv.reader(StringIO(response.data.decode("utf-8-sig"))))


@pytest.mark.parametrize("format", ["csv", "png"])
def test_reports_require_login(client, format):
    response = client.get(f"/dashboard/report.{format}")
    assert response.status_code == 302
    assert "/auth/login" in response.location


def test_report_scope_and_deleted_resources(client, login, upload):
    upload(approved=True)
    other = db.session.get(Resource, upload())
    other.owner_id = 2
    deleted = db.session.get(Resource, upload())
    deleted.deleted_at = datetime.now(timezone.utc).replace(tzinfo=None)
    db.session.commit()
    login()
    response = client.get("/dashboard/report.csv?user_id=2")
    data = rows(response)
    assert ["Tổng quan", "Học liệu", "1"] in data
    assert ["Trạng thái", "Đã duyệt", "1"] in data
    assert not any(row[0] == "Trạng thái" and row[1] == "Chờ duyệt" for row in data)
    assert "no-store" in response.headers["Cache-Control"]
    assert "attachment" in response.headers["Content-Disposition"]
    client.post("/auth/logout")
    login("moderator")
    data = rows(client.get("/dashboard/report.csv"))
    assert ["Tổng quan", "Học liệu", "2"] in data
    assert ["Trạng thái", "Chờ duyệt", "1"] in data


def test_csv_formula_label_is_text_and_unicode_survives(client, login, upload):
    upload()
    subject = db.session.get(Subject, 1)
    subject.name = '=HYPERLINK("https://example.invalid","Môn học")'
    db.session.commit()
    login()
    data = rows(client.get("/dashboard/report.csv"))
    assert ["Top 5 môn học", "'" + subject.name, "1"] in data
    assert data[0] == ["Nhóm", "Chỉ tiêu", "Giá trị"]


@pytest.mark.parametrize("with_data", [False, True])
def test_png_is_real_image_with_or_without_data(client, login, upload, with_data):
    if with_data:
        upload(approved=True)
    login()
    response = client.get("/dashboard/report.png")
    assert response.status_code == 200
    assert response.mimetype == "image/png"
    assert "attachment" in response.headers["Content-Disposition"]
    with Image.open(BytesIO(response.data)) as image:
        assert image.format == "PNG"
        assert image.width >= 1200 and image.height >= 500
        assert "Matplotlib" in image.info["Software"]
        assert image.convert("RGB").getextrema() != ((255, 255),) * 3


def test_vietnam_time_utc_naive_and_aware(app):
    assert vietnam_time(datetime(2026, 10, 30, 20, 5)) == "31/10/2026 03:05"
    aware = datetime(2026, 10, 31, 5, 5, tzinfo=timezone(timedelta(hours=9)))
    assert vietnam_time(aware) == "31/10/2026 03:05"
    assert vietnam_time(None) == "—"
    assert app.jinja_env.filters["vntime"](aware) == "31/10/2026 03:05"


def test_report_links_and_unknown_format(client, login):
    login()
    page = client.get("/dashboard").get_data(as_text=True)
    assert '/dashboard/report.csv' in page and '/dashboard/report.png' in page
    assert client.get("/dashboard/report.exe").status_code == 404
