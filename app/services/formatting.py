"""Bản địa hóa thời gian theo Chương 8: lưu UTC, hiển thị múi giờ IANA."""

from datetime import timezone
from zoneinfo import ZoneInfo

VIETNAM = ZoneInfo("Asia/Ho_Chi_Minh")


def vietnam_time(value):
    if value is None:
        return "—"
    # MySQL DATETIME trong dự án lưu UTC không kèm tzinfo.
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(VIETNAM).strftime("%d/%m/%Y %H:%M")
