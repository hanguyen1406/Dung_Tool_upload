"""
scheduler_v2.py — Multi-platform scheduler với 1 queue per device.

Logic đơn giản hơn version trước:
  - Mỗi device có 1 Queue duy nhất (không phân biệt platform)
  - 1 worker thread per device — lấy task ra chạy tuần tự
  - Upload TikTok đang chạy → Facebook task xếp hàng chờ, và ngược lại
  - Không cần match account theo ID — device đã login sẵn cả 2 platform

══════════════════════════════════════════════════════════════
 CẤU TRÚC CONFIG (accounts là list các platform trên device)
══════════════════════════════════════════════════════════════

DEVICES = [
  {
    "name":        "phone_01",
    "device_id":   "10CF641194002H9",
    "appium_port": 4723,
    "usb":         True,
    "accounts": [
      {
        "platform":    "tiktok",
        "id_tiktok":   "testtiktok3365",   # ID để match với sheet
        "username":    "email@gmail.com",
        "password":    "pass",
        "method":      "email",
      },
      {
        "platform":    "facebook",
        "id_facebook": "Tên Page Của Bạn", # ID để match với sheet
      },
    ]
  },
]

══════════════════════════════════════════════════════════════
 SƠ ĐỒ HOẠT ĐỘNG
══════════════════════════════════════════════════════════════

  _poll() mỗi 60s
      │
      ├─ row tiktok   → tìm device có account.id_tiktok khớp → enqueue
      ├─ row facebook → tìm device có account.id_facebook khớp → enqueue
      └─ row both     → enqueue 2 task (tiktok + facebook) vào cùng queue

  Queue(device_01):  [task_tiktok_row3] → [task_facebook_row3] → [task_tiktok_row5]
                          ↑
  Worker(device_01): lấy 1 task mỗi lần, chạy xong mới lấy tiếp
      │
      ├─ task tiktok:   pause warmer → mở TikTok app → upload → resume warmer
      └─ task facebook: mở Facebook app → switch Page → upload
"""

from __future__ import annotations

import os
import re
import random
import threading
import time
from datetime import datetime
from queue    import Queue, Empty
from typing   import Dict, Optional

import pytz
from googleapiclient.discovery import build
from googleapiclient.http      import MediaIoBaseDownload

from core.sheet_reader_v2        import SheetReaderV2
from core.config                 import TIKTOK_PACKAGE, TIKTOK_ACTIVITY
from automation.device_manager   import DeviceManager         # ✅ Tái sử dụng
from automation.tiktok_installer import TikTokInstaller       # ✅ Tái sử dụng
from automation.tiktok_uploader  import TikTokUploader        # ✅ Tái sử dụng
from automation.account_warmer   import AccountWarmer         # ✅ Tái sử dụng
from automation.facebook_installer import FacebookInstaller
from automation.facebook_uploader  import FacebookUploader
from core.main import start_appium_server, setup_device       # ✅ Tái sử dụng

VN_TZ = pytz.timezone("Asia/Ho_Chi_Minh")


class MultiPlatformScheduler:
    """
    Mỗi device có 1 Queue + 1 worker thread.
    Task TikTok và Facebook trên cùng device xếp hàng lần lượt.
    """

    def __init__(self, sheet: SheetReaderV2, devices: list,
                 poll_interval: int = 60):
        self.sheet         = sheet
        self.devices       = devices
        self.poll_interval = poll_interval
        self.running       = False

        # ── Per device ────────────────────────────────────────────────────────
        self._drivers:      Dict[str, object]        = {}  # device_id → driver
        self._appium_procs: Dict[str, object]        = {}  # device_id → proc
        self._queues:       Dict[str, Queue]         = {}  # device_id → Queue
        self._workers:      Dict[str, threading.Thread] = {}  # device_id → thread
        self._warmers:      Dict[str, AccountWarmer] = {}  # device_id → warmer

        # Track các (row_index, platform) đã enqueue hoặc đang xử lý
        # Tránh poll enqueue lại row đang chờ/đang chạy khi sheet chưa kịp update
        self._inflight: set  = set()
        self._inflight_lock  = threading.Lock()

        # Cache số lượng pending rows — tránh gọi Google Sheets từ API status
        self._cached_pending_count: int = 0

    # ──────────────────────────────────────────────────────────────────────────
    # Backward compat: "account" dict đơn → wrap thành list
    # ──────────────────────────────────────────────────────────────────────────

    def _get_accounts(self, device_cfg: dict) -> list[dict]:
        if "accounts" in device_cfg:
            return device_cfg["accounts"]
        old = device_cfg.get("account", {})
        return [{**old, "platform": old.get("platform", "tiktok")}] if old else []

    # ──────────────────────────────────────────────────────────────────────────
    # Driver lifecycle — tạo lại khi session hết hạn
    # ──────────────────────────────────────────────────────────────────────────

    def _get_or_recreate_driver(self, device_cfg: dict):
        """
        Kiểm tra session còn sống không, nếu chết thì tạo lại.
        Copy từ scheduler gốc — giữ nguyên 100%.
        """
        device_id = device_cfg["device_id"]
        driver    = self._drivers.get(device_id)
        if driver:
            try:
                driver.current_package   # ping — session còn sống sẽ không raise
                return driver
            except Exception:
                print(f"[Scheduler] ⚠️ Session {device_id} đã chết — tạo lại...")

        device    = DeviceManager(device_cfg)
        device.connect()
        installer = TikTokInstaller(device, device_cfg["appium_port"])
        driver    = installer.create_appium_driver(TIKTOK_PACKAGE, TIKTOK_ACTIVITY)
        self._drivers[device_id] = driver
        print(f"[Scheduler] ✅ Tạo lại driver cho {device_id}")
        return driver

    # ──────────────────────────────────────────────────────────────────────────
    # Init device
    # ──────────────────────────────────────────────────────────────────────────

    def _init_device(self, device_cfg: dict):
        """
        Khởi động Appium + driver.
        Tạo 1 Queue + 1 worker thread cho device.
        """
        device_id = device_cfg["device_id"]
        accounts  = self._get_accounts(device_cfg)
        if not accounts:
            print(f"[Scheduler] ⚠️ {device_id} không có account — bỏ qua")
            return

        try:
            setup_device(device_id)                                         # ✅
            proc = start_appium_server(device_cfg["appium_port"])           # ✅
            self._appium_procs[device_id] = proc

            device    = DeviceManager(device_cfg)
            if not device.connect():
                print(f"[Scheduler] ❌ Không connect được {device_id}")
                return
            installer = TikTokInstaller(device, device_cfg["appium_port"])
            driver    = installer.create_appium_driver(TIKTOK_PACKAGE, TIKTOK_ACTIVITY)
            self._drivers[device_id] = driver

            platforms = [a.get("platform", "tiktok") for a in accounts]
            print(f"[Scheduler] ✅ Device ready: {device_cfg['name']} | {platforms}")

            # 1 queue duy nhất — tất cả platform trên device đều vào đây
            self._queues[device_id] = Queue()

            # Khởi động TikTok warmer nếu device có account TikTok
            # Truyền device_cfg để warmer có thể tạo lại driver khi session hết hạn
            if any(a.get("platform", "tiktok") == "tiktok" for a in accounts):
                self._start_warmer(device_id, driver, device_cfg)

            # 1 worker thread duy nhất per device
            t = threading.Thread(
                target=self._worker_loop,
                args=(device_cfg,),
                daemon=True,
                name=f"worker-{device_id[:8]}"
            )
            t.start()
            self._workers[device_id] = t
            print(f"[Scheduler] 🔧 Worker started: {device_cfg['name']}")

        except Exception as e:
            print(f"[Scheduler] ❌ Init {device_id} thất bại: {e}")

    # ──────────────────────────────────────────────────────────────────────────
    # Worker loop — 1 thread per device, chạy task tuần tự
    # ──────────────────────────────────────────────────────────────────────────

    def _worker_loop(self, device_cfg: dict):
        """
        Lấy task từ queue và chạy 1 lần.
        Task TikTok xong → lấy task tiếp (có thể Facebook hoặc TikTok tiếp).
        Tự nhiên đảm bảo thứ tự FIFO — không cần lock thêm.
        """
        device_id = device_cfg["device_id"]
        q         = self._queues[device_id]
        print(f"[Worker] ▶ {device_cfg['name']} ready")

        while self.running:
            try:
                task = q.get(timeout=5)
            except Empty:
                continue

            platform = task["platform"]
            print(f"[Worker] 📦 {device_cfg['name']} | [{platform.upper()}] "
                  f"row={task['row_index']} | queue còn: {q.qsize()}")
            try:
                self._execute(device_cfg, task)
            except Exception as e:
                print(f"[Worker] ❌ {device_cfg['name']} row {task['row_index']}: {e}")
                try:
                    self.sheet.mark_as_failed(
                        task["row_index"], str(e), platform=platform
                    )
                except Exception:
                    pass
            finally:
                # Xóa khỏi inflight — dù thành công hay thất bại
                with self._inflight_lock:
                    self._inflight.discard((task["row_index"], platform))
                q.task_done()

        print(f"[Worker] ⏹ {device_cfg['name']} stopped")

    # ──────────────────────────────────────────────────────────────────────────
    # Execute — download → chờ giờ → upload
    # ──────────────────────────────────────────────────────────────────────────

    def _execute(self, device_cfg: dict, task: dict):
        """
        Chạy 1 upload task hoàn chỉnh.
        Task chứa field "platform" để biết gọi uploader nào.
        """
        device_id = device_cfg["device_id"]
        platform  = task["platform"]
        # Tự động tạo lại driver nếu session hết hạn
        driver    = self._get_or_recreate_driver(device_cfg)

        # Download trước (có thể mất vài phút — ok vì worker đang chạy tuần tự)
        video_path = self._prepare_video(task["video_url"], task["row_index"])

        # Chờ đến đúng giờ đăng
        self._sleep_until(task["scheduled"])

        try:
            if platform == "tiktok":
                tiktok_installer = TikTokInstaller(DeviceManager(device_cfg), device_cfg["appium_port"])
                tiktok_installer.ensure_app_running(driver, TIKTOK_PACKAGE, TIKTOK_ACTIVITY)
                self._do_tiktok(driver, device_id, task, video_path, device_cfg)
                tiktok_installer.stop_app()
            elif platform == "facebook":
                facebook_installer = FacebookInstaller(DeviceManager(device_cfg), device_cfg["appium_port"])
                facebook_installer.ensure_app_running()
                self._do_facebook(driver, device_id, task, device_cfg, video_path)
                facebook_installer.stop_app()
            else:
                raise ValueError(f"Platform không hỗ trợ: {platform}")
        finally:
            if video_path and os.path.exists(video_path):
                try:
                    os.remove(video_path)
                except Exception:
                    pass

    # ──────────────────────────────────────────────────────────────────────────
    # Platform-specific upload
    # ──────────────────────────────────────────────────────────────────────────

    def _do_tiktok(self, driver, device_id: str, task: dict, video_path: str, device_cfg: dict):
        """Upload TikTok — giữ nguyên 100% logic gốc"""
        # Pause warmer trước khi upload
        warmer = self._warmers.get(device_id)
        if warmer:
            warmer.request_upload()
            print(f"[Worker] ⏳ Chờ warmer pause ({device_id[:8]})...")
            if not warmer._wait_for_warming_to_pause(timeout=300):
                print("[Worker] ⚠️ Timeout warmer — upload ngay")
            warmer.stop()

        uploader = TikTokUploader(driver, device_id)                    # ✅ Tái sử dụng
        url = uploader.upload(
            local_video_path=video_path,
            caption=task["title"]
        )
        self.sheet.mark_as_posted(task["row_index"], url, platform="tiktok")

        # Resume warmer sau khi upload xong — truyền device_cfg để tạo lại driver nếu cần
        self._start_warmer(device_id, driver, device_cfg)

    def _do_facebook(self, driver, device_id: str, task: dict,
                     device_cfg: dict, video_path: str):
        """Upload Facebook — switch sang đúng Page trước khi upload"""
        # Tìm account facebook trong config của device để lấy page_name
        accounts  = self._get_accounts(device_cfg)
        fb_acc    = next(
            (a for a in accounts if a.get("platform") == "facebook"), {}
        )
        page_name = fb_acc.get("id_facebook", "")

        caption      = task.get("title_facebook") or task["title"]
        ext          = os.path.splitext(video_path)[-1].lower()
        content_type = "video" if ext in (".mp4", ".mov", ".avi") else "photo"

        uploader = FacebookUploader(driver, device_id, page_name)
        success  = uploader.upload(
            media_path=video_path,
            caption=caption,
            content_type=content_type,
        )
        if success:
            self.sheet.mark_as_posted(task["row_index"], "", platform="facebook")
        else:
            raise Exception("FacebookUploader.upload() trả về False")

    # ──────────────────────────────────────────────────────────────────────────
    # Poll — enqueue task vào đúng device queue
    # ──────────────────────────────────────────────────────────────────────────

    def _poll(self):
        sizes = {d[:8]: self._queues[d].qsize() for d in self._queues}
        print(f"[Scheduler] 🔍 {datetime.now().strftime('%H:%M:%S')} | queues: {sizes}")

        try:
            pending = self.sheet.get_pending_rows()
            self._cached_pending_count = len(pending)  # cache để /status dùng
            if not pending:
                return

            for row in pending:
                platform = row["platform"]
                targets  = ["tiktok", "facebook"] if platform == "both" else [platform]

                for plat in targets:
                    device_id = self._find_device_for_row(row, plat)
                    if not device_id:
                        print(f"[Scheduler] ⚠️ Không tìm thấy device: "
                              f"plat={plat} row={row['row_index']}")
                        continue

                    key = (row["row_index"], plat)
                    with self._inflight_lock:
                        if key in self._inflight:
                            print(f"[Scheduler] ⏭️ Skip row {row['row_index']} [{plat.upper()}] "
                                  f"— đang trong queue/xử lý")
                            continue
                        self._inflight.add(key)

                    # Tạo task với platform cụ thể để worker biết dùng uploader nào
                    task = {**row, "platform": plat}
                    self._queues[device_id].put(task)

                    dev_name = next(
                        d["name"] for d in self.devices
                        if d["device_id"] == device_id
                    )
                    print(f"[Scheduler] 📥 Enqueue row {row['row_index']} → "
                          f"{dev_name} [{plat.upper()}] "
                          f"(queue: {self._queues[device_id].qsize()})")

        except Exception as e:
            print(f"[Scheduler] ❌ Poll error: {e}")

    def _find_device_for_row(self, row: dict, platform: str) -> Optional[str]:
        """
        Tìm device_id có account phù hợp với platform + ID trong row.
        Match id_tiktok hoặc id_facebook tùy platform.
        """
        id_tiktok   = row.get("id_tiktok", "")
        id_facebook = row.get("id_facebook", "")

        for device_cfg in self.devices:
            device_id = device_cfg["device_id"]
            if device_id not in self._queues:
                continue  # Device chưa init xong

            for account in self._get_accounts(device_cfg):
                if account.get("platform", "tiktok").lower() != platform:
                    continue

                matched = (
                    (platform == "tiktok"   and account.get("id_tiktok")   == id_tiktok) or
                    (platform == "facebook" and account.get("id_facebook") == id_facebook)
                )
                if matched:
                    return device_id

        return None

    # ──────────────────────────────────────────────────────────────────────────
    # Warmer helpers
    # ──────────────────────────────────────────────────────────────────────────

    def _start_warmer(self, device_id: str, driver, device_cfg: dict = None):
        """
        Tạo và start warmer mới cho device.
        Nếu có device_cfg → truyền driver_factory để warmer tự tạo lại driver khi hết hạn.
        """
        factory = (lambda: self._get_or_recreate_driver(device_cfg)) if device_cfg else None
        warmer  = AccountWarmer(driver, device_id, driver_factory=factory)
        self._warmers[device_id] = warmer
        threading.Thread(
            target=warmer.run_daily, daemon=True,
            name=f"warmer-{device_id[:8]}"
        ).start()
        print(f"[Warmer] 🌱 Started: {device_id[:8]}")

    # ──────────────────────────────────────────────────────────────────────────
    # Video download — giữ nguyên 100% từ FarmScheduler gốc
    # ──────────────────────────────────────────────────────────────────────────

    def _prepare_video(self, video_url: str, row_index: int) -> str:
        random_name = f"{random.randint(100000, 999999)}.mp4"
        output_path = f"./videos/{random_name}"
        os.makedirs("./videos", exist_ok=True)

        match = re.search(r"/d/([a-zA-Z0-9_-]+)|[?&]id=([a-zA-Z0-9_-]+)", video_url)
        if not match:
            raise ValueError(f"Không parse được file ID: {video_url}")

        file_id = match.group(1) or match.group(2)
        service = build("drive", "v3", credentials=self.sheet.creds)

        with open(output_path, "wb") as f:
            dl = MediaIoBaseDownload(
                f, service.files().get_media(fileId=file_id),
                chunksize=10 * 1024 * 1024
            )
            done = False
            while not done:
                status, done = dl.next_chunk()
                print(f"[Download] {int(status.progress() * 100)}%")

        print(f"[Download] ✅ {output_path}")
        return output_path

    def _sleep_until(self, scheduled: datetime):
        delay = (scheduled - datetime.now(VN_TZ)).total_seconds()
        if delay > 0:
            print(f"[Scheduler] ⏰ Chờ {delay:.0f}s đến giờ đăng...")
            time.sleep(delay)

    # ──────────────────────────────────────────────────────────────────────────
    # Run / Stop / Status
    # ──────────────────────────────────────────────────────────────────────────

    def run(self):
        self.running = True
        print(f"[Scheduler] ▶ Started | {len(self.devices)} devices")

        threads = [
            threading.Thread(target=self._init_device, args=(d,), daemon=True)
            for d in self.devices
        ]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=120)

        print(f"[Scheduler] ✅ {len(self._workers)} workers ready — "
              f"polling every {self.poll_interval}s")

        while self.running:
            self._poll()
            elapsed = 0
            while self.running and elapsed < self.poll_interval:
                time.sleep(1)
                elapsed += 1

    def stop(self):
        self.running = False
        for w in self._warmers.values():
            w.stop()
        for p in self._appium_procs.values():
            try:
                p.terminate()
            except Exception:
                pass
        print("[Scheduler] ⏹ Stopped")

    def set_interval(self, seconds: int):
        self.poll_interval = max(10, seconds)

    def status(self) -> dict:
        """Debug: xem queue size và trạng thái từng device"""
        return {
            d["name"]: {
                "queue":         self._queues.get(d["device_id"], Queue()).qsize(),
                "worker_alive":  self._workers.get(d["device_id"],
                                 threading.Thread()).is_alive(),
                "warmer_active": d["device_id"] in self._warmers,
            }
            for d in self.devices
        }