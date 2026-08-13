from datetime import datetime
from core.sheet_reader import SheetReader
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
import re, os, random, pytz, threading, time, subprocess
from automation.account_warmer import AccountWarmer
from automation.device_manager import DeviceManager
from automation.tiktok_installer import TikTokInstaller
from automation.tiktok_uploader import TikTokUploader
from core.config import DEVICES, TIKTOK_PACKAGE, TIKTOK_ACTIVITY
from core.main import start_appium_server, setup_device

VN_TZ = pytz.timezone("Asia/Ho_Chi_Minh")

class FarmScheduler:
    def __init__(self, sheet: SheetReader, devices: list, poll_interval: int = 60):
        self.sheet         = sheet
        self.devices       = devices       # list device_cfg từ config.py
        self.poll_interval = poll_interval
        self.running       = False
        self._lock         = threading.Lock()
        self._busy_devices = set()         # device đang upload
        self._warmers:  dict[str, AccountWarmer]  = {}
        self._drivers:  dict[str, object]         = {}
        self._appium_procs: dict[str, object]     = {}
        self._driver_locks: dict[str, threading.Lock] = {}

    def _init_device(self, device_cfg: dict):
        """Khởi động Appium + driver cho 1 device, rồi start warmer"""
        device_id = device_cfg["device_id"]
        self._driver_locks[device_id] = threading.Lock()
        try:
            setup_device(device_id)
            appium_proc = start_appium_server(device_cfg["appium_port"])
            self._appium_procs[device_id] = appium_proc

            device    = DeviceManager(device_cfg)
            if not device.connect():
                return False
            installer = TikTokInstaller(device, device_cfg["appium_port"])
            driver    = installer.create_appium_driver(TIKTOK_PACKAGE, TIKTOK_ACTIVITY)

            self._drivers[device_id] = driver

            # Start warmer cho device này
            warmer = AccountWarmer(
                driver=driver,
                device_id=device_id,
                lock=self._driver_locks[device_id],
                driver_factory=lambda: self._get_or_recreate_driver(device_cfg)
            )
            self._warmers[device_id] = warmer
            t = threading.Thread(
                target=warmer.run_daily, daemon=True,
                name=f"warmer-{device_id}"
            )
            t.start()
            print(f"[Scheduler] 🌱 Warmer started: {device_cfg['name']}")

        except Exception as e:
            print(f"[Scheduler] ❌ Init device {device_id} thất bại: {e}")

    def _get_free_device(self, id_tiktok: str) -> dict | None:
        """Tìm device khớp ID TikTok và đang rảnh"""
        for device in self.devices:
            # Khớp account
            if device.get("account", {}).get("id_tiktok") != id_tiktok:
                continue
            # Device đang rảnh
            if device["device_id"] not in self._busy_devices:
                return device
        return None

    def _get_or_recreate_driver(self, device_cfg: dict):
        """Kiểm tra session còn sống không, nếu chết thì tạo lại"""
        device_id = device_cfg["device_id"]
        driver    = self._drivers.get(device_id)

        if driver:
            try:
                # Ping thử — nếu session còn sống sẽ không raise
                driver.current_package
                return driver
            except Exception:
                print(f"[Scheduler] ⚠️ Session {device_id} đã chết — tạo lại...")

        # Tạo driver mới
        device    = DeviceManager(device_cfg)
        device.connect()
        installer = TikTokInstaller(device, device_cfg["appium_port"])
        driver    = installer.create_appium_driver(TIKTOK_PACKAGE, TIKTOK_ACTIVITY)
        self._drivers[device_id] = driver
        print(f"[Scheduler] ✅ Tạo lại driver cho {device_id}")
        return driver
    
    def _start_warming(self, device_cfg: dict, driver):
        """Bắt đầu nuôi account sau khi có driver"""
        device_id = device_cfg["device_id"]
        warmer    = AccountWarmer(driver, device_id)
        self._warmers[device_id] = warmer

        t = threading.Thread(
            target=warmer.run_daily, daemon=True,
            name=f"warmer-{device_id}"
        )
        t.start()
        self._warmer_threads[device_id] = t
        print(f"[Scheduler] 🌱 Bắt đầu nuôi account {device_id}")

    def _upload_task(self, device_cfg: dict, row: dict):
        device_id = device_cfg["device_id"]
        lock      = self._driver_locks.get(device_id)
        self._busy_devices.add(device_id)

        try:
            video_path = self._prepare_video(row["video_url"], row["row_index"])

            # Báo warmer có upload pending → chờ session hiện tại xong
            warmer = self._warmers.get(device_id)
            if warmer:
                warmer.request_upload()
                print(f"[Scheduler] ⏳ Chờ warmer {device_id} pause...")
                if not warmer._wait_for_warming_to_pause(timeout=300):
                    print(f"[Scheduler] ⚠️ Timeout chờ warmer — upload ngay")
                warmer.stop()
            with lock:
                driver = self._get_or_recreate_driver(device_cfg)
                if not driver:
                    raise Exception(f"Không có driver cho {device_id}")

                uploader = TikTokUploader(driver, device_id)
                installer = TikTokInstaller(DeviceManager(device_cfg), device_cfg["appium_port"])
                delay_time = (row["scheduled"] - datetime.now(VN_TZ)).total_seconds()
                print(f"[Scheduler] ⏰ Đến giờ đăng sau {delay_time:.1f} giây")
                time.sleep(max(0, delay_time))  # nếu đến giờ rồi thì upload luôn, nếu chưa đến giờ thì sleep đến đúng giờ
                installer.ensure_app_running(driver, TIKTOK_PACKAGE, TIKTOK_ACTIVITY)
                url = uploader.upload(
                    local_video_path=video_path,
                    caption=row["title"]
                )
                self.sheet.mark_as_posted(row["row_index"], url)
                subprocess.run([
                    "adb", "-s", device_id, "shell",
                    f"am force-stop {TIKTOK_PACKAGE}"
                ])
                print("[App] ✅ Đã thoát TikTok")

                # Resume warmer sau khi upload xong
                new_warmer = AccountWarmer(driver, device_id)
                self._warmers[device_id] = new_warmer
                threading.Thread(
                    target=new_warmer.run_daily, daemon=True,
                    name=f"warmer-{device_id}"
                ).start()
                print(f"[Scheduler] 🌱 Warmer resumed: {device_id}")

        except Exception as e:
            print(f"[Scheduler] ❌ Upload thất bại row {row['row_index']}: {e}")
            self.sheet.mark_as_failed(row["row_index"], str(e))
        finally:
            self._busy_devices.discard(device_id)

    # ── Video ──────────────────────────────────────────────────

    def _strip_metadata(self, input_path: str) -> str:
        import shutil

        ffmpeg = shutil.which("ffmpeg")
        print(f"[Video] ffmpeg path: {ffmpeg}")  # debug xem tìm được không

        if not ffmpeg:
            print("[Video] ⚠️ Không tìm thấy ffmpeg — bỏ qua")
            return input_path

        output_path = input_path.replace(".mp4", "_clean.mp4")
        print(f"[Video] Stripping metadata: {input_path} → {output_path}")

        result = subprocess.run(
            [ffmpeg, "-i", input_path,
            "-map_metadata", "-1",
            "-c:v", "copy",
            "-c:a", "copy",
            "-y", output_path],
            capture_output=True, text=True
        )

        if result.returncode != 0:
            print(f"[Video] ⚠️ ffmpeg lỗi:\n{result.stderr[-300:]}")
            return input_path

        os.remove(input_path)
        return output_path
    
    def _randomize_video(self, input_path: str) -> str:
        """Thay đổi nhẹ video để tránh perceptual hash trùng"""
        output_path = input_path.replace(".mp4", "_rand.mp4")
        print(f"[Video] Randomizing video: {input_path} → {output_path}")
        # Crop ngẫu nhiên 1-3px mỗi cạnh + thay đổi tốc độ ±1%
        crop_left  = random.randint(0, 3)
        crop_top   = random.randint(0, 3)
        speed      = random.uniform(0.99, 1.01)

        subprocess.run([
            "ffmpeg", "-i", input_path,
            "-vf", f"crop=iw-{crop_left}-{random.randint(0,3)}:ih-{crop_top}-{random.randint(0,3)}:{crop_left}:{crop_top}",
            "-filter:a", f"atempo={speed}",
            "-map_metadata", "-1",
            "-y", output_path
        ], capture_output=True)
        print(f"[Video] ✅ Video randomized: {output_path}")
        os.remove(input_path)
        return output_path

    def _prepare_video(self, video_url: str, row_index: int) -> str:
        

        # Tên file random thay vì scheduled_{row_index}
        random_name = f"{random.randint(100000, 999999)}.mp4"
        output_path = f"./videos/{random_name}"
        os.makedirs("./videos", exist_ok=True)

        match = re.search(r"/d/([a-zA-Z0-9_-]+)|[?&]id=([a-zA-Z0-9_-]+)", video_url)
        if not match:
            raise ValueError(f"Không parse được file ID từ URL: {video_url}")

        file_id = match.group(1) or match.group(2)
        service = build("drive", "v3", credentials=self.sheet.creds)

        with open(output_path, "wb") as f:
            downloader = MediaIoBaseDownload(
                f, service.files().get_media(fileId=file_id),
                chunksize=10 * 1024 * 1024
            )
            done = False
            while not done:
                status, done = downloader.next_chunk()
                print(f"[Download] {int(status.progress() * 100)}%")

        # Strip metadata
        # output_path = self._strip_metadata(output_path)
        # output_path = self._randomize_video(output_path)
        print(f"[Download] ✅ Saved: {output_path}")
        return output_path

    def _poll(self):
        """Một lần poll — check sheet và dispatch task"""
        print(f"[Scheduler] 🔍 Polling... {datetime.now().strftime('%H:%M:%S')}")
        try:
            pending_rows = self.sheet.get_pending_rows()
            if not pending_rows:
                print("Không có video cần đăng")
                return

            print(f"[Scheduler] {len(pending_rows)} video cần đăng")

            for row in pending_rows:
                device = self._get_free_device(row["id_tiktok"])
                if not device:
                    print(f"[Scheduler] ⚠️ Không có device rảnh cho ID {row['id_tiktok']}")
                    continue

                print(f"[Scheduler] 🚀 Dispatch row {row['row_index']} → {device['name']}")
                t = threading.Thread(
                    target=self._upload_task,
                    args=(device, row),
                    daemon=True
                )
                t.start()

        except Exception as e:
            print(f"[Scheduler] ❌ Poll error: {e}")

    def run(self):
        self.running = True
        print(f"[Scheduler] ▶ Started")

        # Khởi động tất cả device song song
        init_threads = []
        for device_cfg in self.devices:
            init = self._init_device(device_cfg)
            if not init:
                continue
            t = threading.Thread(
                target=self._init_device,
                args=(device_cfg,),
                daemon=True
            )
            t.start()
            init_threads.append(t)

        # Chờ tất cả init xong
        for t in init_threads:
            t.join(timeout=120)

        # Vòng polling
        while self.running:
            self._poll()
            elapsed = 0
            while self.running and elapsed < self.poll_interval:
                time.sleep(1)
                elapsed += 1

    def set_interval(self, seconds: int):
        """Gọi từ UI để thay đổi interval ngay lập tức"""
        self.poll_interval = max(10, seconds)  # tối thiểu 10s
        print(f"[Scheduler] ⏱ Interval updated: {self.poll_interval}s")

    def stop(self):
        self.running = False
        # Dừng tất cả warmer
        for warmer in self._warmers.values():
            warmer.stop()
        # Terminate tất cả Appium
        for proc in self._appium_procs.values():
            try:
                proc.terminate()
            except Exception:
                pass
        print("[Scheduler] ⏹ Stopped")


