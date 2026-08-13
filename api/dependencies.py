from __future__ import annotations
from core.config import load_config, DEVICES
from core.scheduler import FarmScheduler
from core.sheet_reader_v2 import SheetReaderV2
from automation.scheduler_v2 import MultiPlatformScheduler

_scheduler: MultiPlatformScheduler | None = None


def get_scheduler() -> MultiPlatformScheduler | None:
    return _scheduler


def set_scheduler(s: MultiPlatformScheduler | None):
    global _scheduler
    _scheduler = s


def build_scheduler() -> MultiPlatformScheduler:
    """
    Tạo mới MultiPlatformScheduler từ config hiện tại.
    Raise ValueError nếu thiếu sheet_url.
    """
    config = load_config()

    if not config.get("sheet_url"):
        raise ValueError("Chưa có sheet_url trong config — vào Settings để cấu hình")

    sheet = SheetReaderV2(
        credentials_path=config["credentials_path"],
        sheet_url=config["sheet_url"],
        poll_interval=config["poll_interval"],
    )

    return MultiPlatformScheduler(
        sheet=sheet,
        devices=DEVICES,
        poll_interval=config["poll_interval"]
    )


def init_scheduler():
    """
    Gọi lúc server khởi động — auto-start nếu đã có config.
    Không throw nếu thiếu config, chỉ log warning.
    """
    config = load_config()
    if not config.get("sheet_url"):
        print("[API] ⚠️ Chưa có sheet_url — bỏ qua auto-start")
        return

    try:
        import threading
        new_scheduler = build_scheduler()
        set_scheduler(new_scheduler)
        threading.Thread(target=new_scheduler.run, daemon=True).start()
        print("[API] ✅ Auto-started scheduler từ config")
    except Exception as e:
        print(f"[API] ❌ Auto-start thất bại: {e}")