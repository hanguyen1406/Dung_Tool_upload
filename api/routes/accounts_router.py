"""
accounts_router.py — Quản lý tài khoản đang login trên các device.

Endpoints:
  GET  /accounts/          — Danh sách tất cả tài khoản (flatten từ DEVICES)
  GET  /accounts/{account_id}  — Chi tiết 1 tài khoản
  GET  /accounts/{account_id}/warm-schedule — Lịch warm hôm nay
  POST /accounts/{account_id}/pause-warmer  — Pause warmer
  POST /accounts/{account_id}/resume-warmer — Resume warmer
  POST /accounts/{account_id}/force-stop    — Force stop app trên device
"""

import threading
from fastapi import APIRouter, HTTPException
from core.config import DEVICES, TIKTOK_PACKAGE
from api.dependencies import get_scheduler
import subprocess

router = APIRouter(tags=["Accounts"])


# ── Helpers ───────────────────────────────────────────────────────────────────

def _build_account_id(device_id: str, platform: str, acc_id: str) -> str:
    """Key duy nhất cho mỗi account: device_id::platform::acc_id"""
    return f"{device_id}::{platform}::{acc_id}"


def _parse_account_id(account_id: str) -> tuple[str, str, str]:
    """Tách account_id thành (device_id, platform, acc_id)"""
    parts = account_id.split("::")
    if len(parts) != 3:
        raise ValueError(f"Invalid account_id: {account_id}")
    return parts[0], parts[1], parts[2]


def _get_all_accounts_raw() -> list[dict]:
    """Flatten tất cả accounts từ DEVICES config"""
    result = []
    for device in DEVICES:
        device_id   = device["device_id"]
        device_name = device.get("name", device_id)
        appium_port = device.get("appium_port")
        raw = device.get("accounts") or device.get("account") or []
        if isinstance(raw, dict):
            raw = [raw]

        for acc in raw:
            platform = acc.get("platform", "tiktok").lower()
            if platform == "tiktok":
                acc_id = acc.get("id_tiktok", "")
            elif platform == "facebook":
                acc_id = acc.get("id_facebook", "")
            else:
                acc_id = acc.get("id_tiktok") or acc.get("id_facebook", "")

            result.append({
                "account_id":  _build_account_id(device_id, platform, acc_id),
                "id":          acc_id,
                "platform":    platform,
                "device_id":   device_id,
                "device_name": device_name,
                "appium_port": appium_port,
            })
    return result


def _find_account(account_id: str) -> dict:
    """Tìm raw account info theo account_id, raise 404 nếu không có"""
    for acc in _get_all_accounts_raw():
        if acc["account_id"] == account_id:
            return acc
    raise HTTPException(status_code=404, detail=f"Account {account_id} không tìm thấy")


def _get_warmer_for_account(acc: dict):
    """Lấy warmer từ scheduler cho account, trả về None nếu không có"""
    scheduler = get_scheduler()
    if not scheduler:
        return None
    return scheduler._warmers.get(acc["device_id"])


def _get_queue_tasks(acc: dict) -> list[dict]:
    """Lấy danh sách task trong queue của device, lọc theo platform"""
    scheduler = get_scheduler()
    if not scheduler:
        return []
    q = scheduler._queues.get(acc["device_id"])
    if not q:
        return []
    tasks = list(q.queue)
    return [
        {
            "row":       t["row_index"],
            "platform":  t.get("platform", ""),
            "title":     t.get("title", "")[:50],
            "scheduled": t["scheduled"].strftime("%d/%m %H:%M"),
        }
        for t in tasks
        if t.get("platform") == acc["platform"]
    ]


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.get("/")
def list_accounts():
    """Danh sách tất cả tài khoản với trạng thái runtime"""
    scheduler = get_scheduler()

    accounts = []
    for acc in _get_all_accounts_raw():
        device_id = acc["device_id"]
        warmer    = _get_warmer_for_account(acc)
        q         = scheduler._queues.get(device_id) if scheduler else None

        # Busy = device đang xử lý task thuộc platform này
        busy = False
        if q and q.unfinished_tasks > 0:
            # Kiểm tra task đang chạy có phải platform của account này không
            busy = True   # conservative: coi device busy = account busy

        accounts.append({
            **acc,
            "is_warming":  getattr(warmer, "_is_warming", False) if warmer else False,
            "warmer_alive": (warmer is not None
                             and not getattr(warmer, "_stop_event", None)
                             or False) if warmer else False,
            "queue_count": len(_get_queue_tasks(acc)),
            "busy":        busy,
        })

    return accounts


@router.get("/{account_id}")
def get_account(account_id: str):
    """Chi tiết 1 tài khoản"""
    acc    = _find_account(account_id)
    warmer = _get_warmer_for_account(acc)

    return {
        **acc,
        "is_warming":   getattr(warmer, "_is_warming", False) if warmer else False,
        "warmer_alive": warmer is not None,
        "queue_tasks":  _get_queue_tasks(acc),
        "busy":         bool(
            get_scheduler() and
            get_scheduler()._queues.get(acc["device_id"]) and
            get_scheduler()._queues[acc["device_id"]].unfinished_tasks > 0
        ),
    }


@router.get("/{account_id}/warm-schedule")
def get_warm_schedule(account_id: str):
    """Lịch warm hôm nay của tài khoản"""
    acc    = _find_account(account_id)
    warmer = _get_warmer_for_account(acc)

    if not warmer:
        return {"account_id": account_id, "sessions": [], "is_warming": False}

    try:
        sessions = getattr(warmer, "_today_sessions", [])
        return {
            "account_id": account_id,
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
        return {"account_id": account_id, "sessions": [], "is_warming": False,
                "error": str(e)}


@router.post("/{account_id}/pause-warmer")
def pause_warmer(account_id: str):
    """Pause warmer — gọi request_upload() để warmer tự nhường"""
    acc    = _find_account(account_id)
    warmer = _get_warmer_for_account(acc)

    if not warmer:
        raise HTTPException(status_code=400, detail="Không có warmer đang chạy")

    warmer.request_upload()   # dùng lại cơ chế pause có sẵn
    return {"status": "paused", "account_id": account_id}


@router.post("/{account_id}/resume-warmer")
def resume_warmer(account_id: str):
    """Resume warmer — tạo warmer mới và start"""
    acc       = _find_account(account_id)
    scheduler = get_scheduler()
    if not scheduler:
        raise HTTPException(status_code=400, detail="Scheduler chưa chạy")

    device_id = acc["device_id"]
    driver    = scheduler._drivers.get(device_id)
    if not driver:
        raise HTTPException(status_code=400, detail="Không có driver cho device này")

    from automation.account_warmer import AccountWarmer
    factory    = lambda: scheduler._get_or_recreate_driver(
        next(d for d in DEVICES if d["device_id"] == device_id)
    )
    new_warmer = AccountWarmer(driver, device_id, driver_factory=factory)
    scheduler._warmers[device_id] = new_warmer
    threading.Thread(
        target=new_warmer.run_daily, daemon=True,
        name=f"warmer-{device_id[:8]}"
    ).start()

    return {"status": "resumed", "account_id": account_id}


@router.post("/{account_id}/force-stop")
def force_stop(account_id: str):
    """Force stop app (TikTok hoặc Facebook) trên device"""
    from core.config_facebook import FACEBOOK_PACKAGE
    acc      = _find_account(account_id)
    platform = acc["platform"]
    pkg      = TIKTOK_PACKAGE if platform == "tiktok" else FACEBOOK_PACKAGE

    try:
        subprocess.run(
            ["adb", "-s", acc["device_id"], "shell", f"am force-stop {pkg}"],
            check=True, timeout=5
        )
        return {"status": "ok", "message": f"Đã force stop {platform} trên {acc['device_name']}"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))