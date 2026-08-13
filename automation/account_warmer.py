import time
import random
import threading
from datetime import datetime, timedelta
import pytz
from core.config import TIKTOK_PACKAGE, TIKTOK_ACTIVITY
import subprocess

VN_TZ = pytz.timezone("Asia/Ho_Chi_Minh")

# Khung giờ và số session mỗi ngày
DAILY_SCHEDULE = [
    {"name": "sáng",   "start": 6,  "end": 8,  "sessions": (1, 2), "duration": (3, 6)},
    {"name": "trưa",   "start": 11, "end": 13, "sessions": (1, 2), "duration": (4, 8)},
    {"name": "chiều",  "start": 17, "end": 19, "sessions": (1, 2), "duration": (3, 6)},
    {"name": "tối",    "start": 20, "end": 23, "sessions": (2, 3), "duration": (5, 10)},
]


class AccountWarmer:
    def __init__(self, driver, device_id: str, lock: threading.Lock = None, driver_factory=None):
        self.driver        = driver
        self.lock    = lock or threading.Lock()
        self.driver_factory = driver_factory
        self.device_id     = device_id
        self._stop_event   = threading.Event()
        self._upload_event = threading.Event()  # báo hiệu có upload pending
        self._is_warming   = False
        self._today_sessions: list = []  # cache lịch đã generate — không random lại mỗi lần đọc

    def _ensure_driver(self) -> bool:
        """Kiểm tra session còn sống, nếu chết thì recreate"""
        try:
            self.driver.current_package
            return True  # còn sống
        except Exception:
            print("[Warmer] ⚠️ Session chết — recreate driver...")
            if not self.driver_factory:
                print("[Warmer] ❌ Không có driver_factory — bỏ qua session")
                return False
            try:
                self.driver = self.driver_factory()
                print("[Warmer] ✅ Driver recreated")
                return True
            except Exception as e:
                print(f"[Warmer] ❌ Recreate driver thất bại: {e}")
                return False

    # ── Schedule generation ───────────────────────────────────────────────────

    def _generate_daily_sessions(self) -> list[dict]:
        """
        Tạo lịch session cho ngày hôm nay.
        Mỗi session có thời điểm bắt đầu random trong khung giờ + jitter.
        """
        now      = datetime.now(VN_TZ)
        sessions = []

        for slot in DAILY_SCHEDULE:
            count = random.randint(*slot["sessions"])
            slot_start = now.replace(hour=slot["start"], minute=0, second=0)
            slot_end   = now.replace(hour=slot["end"],   minute=0, second=0)
            slot_width = (slot_end - slot_start).seconds

            # Phân bổ đều các session trong slot
            for i in range(count):
                # Chia slot thành count phần, lấy random trong mỗi phần
                part_width = slot_width // count
                part_start = slot_start + timedelta(seconds=i * part_width)

                # Jitter ±10 phút
                jitter  = random.randint(-10, 10) * 60
                start   = part_start + timedelta(
                    seconds=random.randint(0, part_width) + jitter
                )
                # Clamp trong slot
                start   = max(slot_start, min(slot_end - timedelta(minutes=5), start))

                duration = random.uniform(*slot["duration"])
                sessions.append({
                    "slot":       slot["name"],
                    "start":      start,
                    "duration_m": duration,
                })

        # Bỏ session đã qua + sort theo thời gian
        sessions = [s for s in sessions if s["start"] > now]
        sessions.sort(key=lambda x: x["start"])
        return sessions

    # ── Upload interrupt handling ─────────────────────────────────────────────

    def request_upload(self):
        """
        Scheduler gọi hàm này khi có video cần upload.
        Nếu đang warming → chờ session hiện tại xong rồi upload.
        """
        print("[Warmer] 📤 Có yêu cầu upload — đánh dấu pending")
        self._upload_event.set()

    def _wait_for_warming_to_pause(self, timeout: int = 300) -> bool:
        """
        Chờ warming kết thúc session hiện tại.
        Trả về True nếu sẵn sàng upload trong timeout giây.
        """
        deadline = time.time() + timeout
        while time.time() < deadline:
            if not self._is_warming:
                return True
            time.sleep(2)
        return False

    # ── Core warming loop ─────────────────────────────────────────────────────

    def _run_session(self, session: dict):
        """Chạy 1 session browse"""
        from automation.tiktok_behavior import TikTokBehavior

        print(f"[Warmer] ▶ Session {session['slot']} — "
              f"{session['duration_m']:.1f} phút")

        with self.lock:
            self._is_warming = True
            try:
                # Kiểm tra session còn sống không
                if not self._ensure_driver():
                    return
                print(f"[Warmer] 📱 Mở TikTok...")
                subprocess.run([
                    "adb", "-s", self.device_id, "shell",
                    f"am start -n {TIKTOK_PACKAGE}/{TIKTOK_ACTIVITY}"
                ])
                print("Test warming")
                behavior = TikTokBehavior(self.driver, self.device_id)
                time.sleep(3)
                print("Starting Warm Account")
                behavior.browse_session(
                    min_minutes=session["duration_m"] * 0.85,
                    max_minutes=session["duration_m"] * 1.15,
                )
                # Thoát TikTok sau session
                subprocess.run([
                    "adb", "-s", self.device_id, "shell",
                    f"am force-stop {TIKTOK_PACKAGE}"
                ])
                print(f"[Warmer] ✅ Session {session['slot']} xong — đóng TikTok")
            finally:
                self._is_warming = False

        print(f"[Warmer] ✅ Session {session['slot']} xong")

    def run_daily(self):
        """
        Vòng lặp chính — chạy suốt ngày.
        Tự generate lịch mới mỗi ngày.
        """
        while not self._stop_event.is_set():
            sessions = self._generate_daily_sessions()
            self._today_sessions = sessions  # cache lại để API đọc
            if not sessions:
                # Hết session hôm nay → chờ đến 6h sáng hôm sau
                now       = datetime.now(VN_TZ)
                tomorrow  = (now + timedelta(days=1)).replace(
                    hour=6, minute=0, second=0
                )
                wait_secs = (tomorrow - now).seconds
                print(f"[Warmer] 😴 Hết session hôm nay — chờ đến 6h sáng ({wait_secs//3600}h)")
                self._stop_event.wait(timeout=wait_secs)
                continue

            print(f"[Warmer] 📅 {len(sessions)} sessions hôm nay:")
            for s in sessions:
                print(f"  {s['slot']:6} {s['start'].strftime('%H:%M')} "
                      f"— {s['duration_m']:.1f} phút")

            for session in sessions:
                if self._stop_event.is_set():
                    break

                # Chờ đến giờ session
                now      = datetime.now(VN_TZ)
                wait_sec = (session["start"] - now).total_seconds()

                if wait_sec > 0:
                    print(f"[Warmer] ⏰ Chờ đến {session['start'].strftime('%H:%M')} "
                          f"({wait_sec/60:.0f} phút nữa)")

                    # Chờ nhưng check upload event mỗi 10s
                    deadline = time.time() + wait_sec
                    while time.time() < deadline:
                        if self._stop_event.is_set():
                            break
                        if self._upload_event.is_set():
                            print("[Warmer] 📤 Upload pending — dừng chờ, upload ngay")
                            return  # nhường cho upload
                        remaining = deadline - time.time()
                        self._stop_event.wait(timeout=min(10, remaining))

                if self._stop_event.is_set():
                    break

                # Chạy session
                self._run_session(session)

                # Sau session, check upload pending
                if self._upload_event.is_set():
                    print("[Warmer] 📤 Upload pending sau session — nhường")
                    return  # nhường cho upload

                # Nghỉ giữa các session (5-15 phút)
                if session != sessions[-1]:
                    gap = random.uniform(5, 15) * 60
                    print(f"[Warmer] 😴 Nghỉ {gap/60:.0f} phút giữa session")
                    self._stop_event.wait(timeout=gap)

    def stop(self):
        self._stop_event.set()
        print("[Warmer] ⏹ Stopped")