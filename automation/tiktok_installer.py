import time
from automation.device_manager import DeviceManager
from appium import webdriver
from appium.options.android import UiAutomator2Options
import subprocess, time
from appium.webdriver.common.appiumby import AppiumBy
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from core.config import TIKTOK_PACKAGE

class TikTokInstaller:
    def __init__(self, device: DeviceManager, appium_port: int):
        self.device = device
        self.appium_port = appium_port

    def install(self, apk_path: str, package: str):
        if self.device.is_app_installed(package):
            print("[Install] TikTok đã được cài, bỏ qua.")
            return

        print("[Install] Đang cài TikTok...")
        self.device.install_apk(apk_path)
        self.device.grant_permissions(package)
        time.sleep(3)

    def create_appium_driver(self, package: str, activity: str):
        """Tạo Appium driver kết nối vào device GeeLark"""
        print("[Appium] Tạo driver Appium...")
        options = UiAutomator2Options()
        options.platform_name = "Android"
        options.udid = self.device.cfg.get("device_id") or self.device.adb_id
        # options.app_package = package
        # options.app_activity = activity
        options.no_reset = True
        options.auto_grant_permissions = True
        options.new_command_timeout = 1800

        driver = webdriver.Remote(
            f"http://localhost:{self.appium_port}",
            options=options
        )
        # --- ĐOẠN TỐI ƯU CỦA BẠN ĐẶT TẠI ĐÂY ---
        # Phải gọi ngay sau khi có driver để có tác dụng lập tức
        driver.update_settings({
            "waitForIdleTimeout": 0,             # Không đợi app hết lag mới click
            "animationLimit": 0,                 # Bỏ qua hoạt ảnh hệ thống
            "compressedLayoutHierarchy": True    # Nén XML để tìm XPath nhanh hơn gấp nhiều lần
        })
        # ---------------------------------------
        return driver
    
    def ensure_app_running(self, driver, package: str, activity: str):
        """Kiểm tra TikTok đang chạy chưa, nếu chưa thì mở lên. Luôn trả về driver."""


        print(f"[App] Kiểm tra {package} có đang chạy không...")

        # Kiểm tra app có đang foreground không
        result = subprocess.run(
            ["adb", "-s", self.device.adb_id, "shell",
            "dumpsys activity activities | grep mResumedActivity"],
            capture_output=True, text=True
        )

        if package not in result.stdout:
            # App chưa mở → mở lên
            print(f"[App] 📱 Mở {package}...")
            subprocess.run([
                "adb", "-s", self.device.adb_id, "shell",
                f"am start -n {package}/{activity}"
            ])
            time.sleep(3)  # chờ app khởi động
        else:
            print(f"[App] ✅ {package} đang chạy")

        # Luôn tạo driver dù app đã mở hay vừa mở


        # Chờ màn hình Home sẵn sàng
        try:
            WebDriverWait(driver, 30).until(
                EC.presence_of_element_located((
                    AppiumBy.XPATH,
                    '//*[@content-desc="Trang chủ" or @content-desc="Home"'
                    ' or @content-desc="Quay" or @content-desc="Create"]'
                ))
            )
            print("[App] ✅ TikTok sẵn sàng")
        except Exception:
            print("[App] ⚠️ TikTok mở nhưng không xác nhận được màn hình Home")

    def stop_app(self):
        subprocess.run([
            "adb", "-s", self.device.adb_id, "shell",
            f"am force-stop {TIKTOK_PACKAGE}"
        ])
        print("[App] ✅ Đã thoát TikTok")