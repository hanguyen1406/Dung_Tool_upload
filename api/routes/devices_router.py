import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
from fastapi import APIRouter, HTTPException
from core.config import DEVICES
from api.dependencies import get_scheduler

router = APIRouter(tags=["Devices"])


def _adb_check(device_id: str) -> bool:
    try:
        result = subprocess.run(
            ["adb", "-s", device_id, "shell", "echo ok"],
            capture_output=True, text=True, timeout=3
        )
        return result.returncode == 0 and "ok" in result.stdout
    except Exception:
        return False


def _get_battery(device_id: str) -> int | None:
    try:
        result = subprocess.run(
            ["adb", "-s", device_id, "shell", "dumpsys battery | grep level"],
            capture_output=True, text=True, timeout=3
        )
        for line in result.stdout.splitlines():
            if "level" in line:
                return int(line.split(":")[1].strip())
    except Exception:
        pass
    return None


def _get_current_app(device_id: str) -> str | None:
    try:
        result = subprocess.run(
            ["adb", "-s", device_id, "shell",
             "dumpsys activity activities | grep mResumedActivity"],
            capture_output=True, text=True, timeout=3
        )
        if result.stdout:
            return result.stdout.strip()
    except Exception:
        pass
    return None


def _get_accounts_summary(device: dict) -> list[dict]:
    def _extract(acc: dict) -> dict:
        platform = acc.get("platform", "tiktok").lower()
        if platform == "tiktok":
            acc_id = acc.get("id_tiktok", "")
        elif platform == "facebook":
            acc_id = acc.get("id_facebook", "")
        else:
            acc_id = acc.get("id_tiktok") or acc.get("id_facebook", "")
        return {"platform": platform, "id": acc_id}

    raw = device.get("accounts") or device.get("account")
    if not raw:
        return []
    if isinstance(raw, list):
        return [_extract(acc) for acc in raw]
    if isinstance(raw, dict):
        return [_extract(raw)]
    return []


def _get_busy_devices(scheduler) -> set:
    if not scheduler:
        return set()
    return {
        device_id
        for device_id, q in scheduler._queues.items()
        if q.unfinished_tasks > 0
    }


def _fetch_one(device: dict, busy_devices: set, scheduler) -> dict:
    """Lấy thông tin 1 device — chạy song song trong thread pool"""
    device_id = device["device_id"]
    connected = _adb_check(device_id)

    # Gộp 2 lệnh adb thành 1 lần gọi để tiết kiệm RTT
    battery     = None
    current_app = None
    if connected:
        try:
            result = subprocess.run(
                ["adb", "-s", device_id, "shell",
                 "dumpsys battery | grep level; "
                 "dumpsys activity activities | grep mResumedActivity"],
                capture_output=True, text=True, timeout=3
            )
            for line in result.stdout.splitlines():
                if "level" in line and battery is None:
                    try:
                        battery = int(line.split(":")[1].strip())
                    except Exception:
                        pass
                elif "mResumedActivity" in line:
                    current_app = line.strip()
        except Exception:
            pass

    return {
        "device_id":   device_id,
        "name":        device.get("name", device_id),
        "account":     _get_accounts_summary(device),
        "connected":   connected,
        "busy":        device_id in busy_devices,
        "queue_size":  scheduler._queues[device_id].qsize()
                       if scheduler and device_id in scheduler._queues else 0,
        "battery":     battery,
        "current_app": current_app,
    }


@router.get("/")
def list_devices():
    scheduler    = get_scheduler()
    busy_devices = _get_busy_devices(scheduler)

    # Tất cả device chạy song song — tổng thời gian = device chậm nhất (~1 lệnh adb)
    results = {}
    with ThreadPoolExecutor(max_workers=len(DEVICES) or 1) as pool:
        futures = {
            pool.submit(_fetch_one, d, busy_devices, scheduler): d["device_id"]
            for d in DEVICES
        }
        for future in as_completed(futures):
            device_id = futures[future]
            try:
                results[device_id] = future.result()
            except Exception as e:
                print(f"[Devices] ❌ {device_id}: {e}")

    # Giữ thứ tự theo DEVICES config
    return [results[d["device_id"]] for d in DEVICES if d["device_id"] in results]


@router.get("/{device_id}/status")
def get_device_status(device_id: str):
    device_cfg = next((d for d in DEVICES if d["device_id"] == device_id), None)
    if not device_cfg:
        raise HTTPException(status_code=404, detail=f"Device {device_id} không có trong config")

    scheduler    = get_scheduler()
    busy_devices = _get_busy_devices(scheduler)

    return _fetch_one(device_cfg, busy_devices, scheduler)

@router.get("/{device_id}/warm-schedule")
def get_warm_schedule(device_id: str):
    """Lịch warm up sắp tới của device"""
    scheduler = get_scheduler()
    if not scheduler:
        return {"device_id": device_id, "sessions": [], "is_warming": False}
 
    warmer = scheduler._warmers.get(device_id)
    if not warmer:
        return {"device_id": device_id, "sessions": [], "is_warming": False}
 
    # Đọc từ cache — warmer đã generate 1 lần khi bắt đầu ngày mới,
    # không random lại mỗi lần gọi API
    try:
        sessions = getattr(warmer, '_today_sessions', [])
        return {
            "device_id":  device_id,
            "is_warming": warmer._is_warming,
            "sessions": [
                {
                    "slot":       s["slot"],
                    "start":      s["start"].strftime("%H:%M"),
                    "duration_m": round(s["duration_m"], 1),
                }
                for s in sessions
            ],
        }
    except Exception as e:
        return {"device_id": device_id, "sessions": [], "is_warming": False, "error": str(e)}


@router.post("/{device_id}/force-stop-tiktok")
def force_stop_tiktok(device_id: str):
    from core.config import TIKTOK_PACKAGE
    device_cfg = next((d for d in DEVICES if d["device_id"] == device_id), None)
    if not device_cfg:
        raise HTTPException(status_code=404, detail=f"Device {device_id} không có trong config")
    try:
        subprocess.run(
            ["adb", "-s", device_id, "shell", f"am force-stop {TIKTOK_PACKAGE}"],
            check=True
        )
        return {"status": "ok", "message": f"Đã force stop TikTok trên {device_id}"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))