import threading
from fastapi import APIRouter, HTTPException
from api.dependencies import get_scheduler, set_scheduler, build_scheduler

router = APIRouter(tags=["Scheduler"])


@router.post("/start")
def start_scheduler():
    """Khởi động scheduler. Nếu đang chạy rồi thì báo lỗi."""
    scheduler = get_scheduler()
    if scheduler and scheduler.running:
        raise HTTPException(status_code=400, detail="Scheduler đang chạy")

    try:
        new_scheduler = build_scheduler()
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    set_scheduler(new_scheduler)
    threading.Thread(target=new_scheduler.run, daemon=True).start()

    return {
        "status":        "started",
        "poll_interval": new_scheduler.poll_interval,
    }


@router.post("/stop")
def stop_scheduler():
    """Dừng scheduler. Các upload đang chạy sẽ hoàn thành trước khi dừng."""
    scheduler = get_scheduler()
    if not scheduler or not scheduler.running:
        raise HTTPException(status_code=400, detail="Scheduler không đang chạy")

    scheduler.stop()
    set_scheduler(None)
    return {"status": "stopped"}


@router.post("/restart")
def restart_scheduler():
    """Dừng rồi khởi động lại — dùng khi đổi sheet_url."""
    scheduler = get_scheduler()
    if scheduler and scheduler.running:
        scheduler.stop()

    try:
        new_scheduler = build_scheduler()
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    set_scheduler(new_scheduler)
    threading.Thread(target=new_scheduler.run, daemon=True).start()

    return {
        "status":        "restarted",
        "poll_interval": new_scheduler.poll_interval,
    }


@router.get("/status")
def get_status():
    """Trạng thái scheduler + danh sách device đang bận."""
    scheduler = get_scheduler()
    if not scheduler:
        return {
            "running":       False,
            "poll_interval": None,
            "busy_devices":  [],
            "queued_videos": 0,
        }

    # _busy_devices không còn trong MultiPlatformScheduler
    # Thay bằng: device có unfinished_tasks > 0 = đang xử lý task
    busy_devices = [
        device_id
        for device_id, q in scheduler._queues.items()
        if q.unfinished_tasks > 0
    ]

    return {
        "running":       scheduler.running,
        "poll_interval": scheduler.poll_interval,
        "busy_devices":  busy_devices,
        # Dùng cached count từ scheduler — tránh gọi Google Sheets mỗi lần poll UI
        "queued_videos": getattr(scheduler, '_cached_pending_count', 0),
    }