"""Xuất thống kê: Figure/Axes (Chương 5), CSV UTF-8 (BTTH Chương 6).

Dùng cùng truy vấn phân quyền của dashboard. Hàm render chỉ nhận dữ liệu thuần,
không truy cập request/database; Agg phù hợp server không có màn hình.
"""

import csv
from datetime import datetime, timezone
from io import BytesIO, StringIO
from textwrap import fill
from threading import Lock

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator

from .formatting import vietnam_time

STATUS_LABELS = {
    "pending": "Chờ duyệt",
    "approved": "Đã duyệt",
    "rejected": "Từ chối",
    "hidden": "Đã ẩn",
}
_render_lock = Lock()  # Matplotlib có cache dùng chung giữa các WSGI thread.


def spreadsheet_text(value):
    text = str(value)
    if text.lstrip().startswith(("=", "+", "-", "@")) or text.startswith(("\t", "\r", "\n")):
        return "'" + text
    return text


def report_csv(stats, statuses, popular, scope):
    output = StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(["Nhóm", "Chỉ tiêu", "Giá trị"])
    writer.writerow(["Thông tin", "Phạm vi", scope])
    writer.writerow(["Thông tin", "Thời điểm (Asia/Ho_Chi_Minh)", vietnam_time(datetime.now(timezone.utc))])
    for group, rows in (
        ("Tổng quan", stats.items()),
        ("Trạng thái", ((STATUS_LABELS[key], value) for key, value in statuses.items())),
        ("Top 5 môn học", popular),
    ):
        for label, value in rows:
            writer.writerow([group, spreadsheet_text(label), value])
    return output.getvalue().encode("utf-8-sig")


def report_png(statuses, popular, scope):
    with _render_lock:
        figure = Figure(figsize=(12, 5), dpi=150, layout="constrained")
        try:
            FigureCanvasAgg(figure)
            figure.suptitle("TechHub Learning · " + scope, fontsize=15)
            for ax, title, rows in (
                (figure.add_subplot(121), "Trạng thái học liệu", [(STATUS_LABELS[k], v) for k, v in statuses.items()]),
                (figure.add_subplot(122), "Top 5 môn học theo số học liệu", list(popular)),
            ):
                ax.set_title(title, fontsize=11)
                ax.set_xlabel("Số học liệu")
                ax.xaxis.set_major_locator(MaxNLocator(integer=True))
                ax.set_axisbelow(True)
                ax.grid(axis="x", linestyle=":", alpha=0.4)
                if rows:
                    labels, values = zip(*rows)
                    bars = ax.barh(range(len(rows)), values, color="#28796b")
                    ax.set_yticks(range(len(rows)), [fill(label, 24) for label in labels])
                    ax.invert_yaxis()
                    ax.bar_label(bars, padding=4, fmt="%d")
                    ax.set_xlim(0, max(1, max(values) * 1.25))
                else:
                    ax.text(0.5, 0.5, "Chưa có dữ liệu", transform=ax.transAxes, ha="center")
                    ax.set_yticks([])
                    ax.set_xlim(0, 1)
            output = BytesIO()
            figure.savefig(output, format="png", metadata={"Software": "TechHub Learning / Matplotlib"})
            return output.getvalue()
        finally:
            figure.clear()
