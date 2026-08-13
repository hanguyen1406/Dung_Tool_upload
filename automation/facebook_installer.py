"""
facebook_installer.py — Mirrors tiktok_installer.py nhưng cho Facebook App.

Tái sử dụng: DeviceManager 100%, create_appium_driver logic gần như giống hệt.
Chỉ đổi package name + activity + wait condition.
"""

import time
import subprocess
from automation.device_manager import DeviceManager     # ✅ Tái sử dụng 100%
from appium import webdriver
from appium.options.android import UiAutomator2Options
from appium.webdriver.common.appiumby import AppiumBy
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from core.config_facebook import FACEBOOK_PACKAGE, FACEBOOK_ACTIVITY


class FacebookInstaller:
    """
    Mirrors TikTokInstaller — chỉ khác package/activity và wait condition.
    Sử dụng cùng DeviceManager và Appium driver setup.
    """

    def __init__(self, device: DeviceManager, appium_port: int):
        self.device      = device
        self.appium_port = appium_port

    def create_appium_driver(self, package: str = None, activity: str = None):
        """
        Tạo Appium driver cho Facebook App.
        Copy nguyên từ TikTokInstaller.create_appium_driver — chỉ đổi package/activity.
        """
        pkg = package or FACEBOOK_PACKAGE
        act = activity or FACEBOOK_ACTIVITY

        options = UiAutomator2Options()
        options.platform_name          = "Android"
        options.udid                   = self.device.cfg.get("device_id") or self.device.adb_id
        options.app_package            = pkg
        options.app_activity           = act
        options.no_reset               = True
        options.auto_grant_permissions = True
        options.new_command_timeout    = 120

        driver = webdriver.Remote(
            f"http://localhost:{self.appium_port}",
            options=options
        )

        # Cùng settings tối ưu với TikTok ✅
        driver.update_settings({
            "waitForIdleTimeout":       0,
            "animationLimit":           0,
            "compressedLayoutHierarchy": True,
        })
        print(f"[FB Installer] ✅ Appium driver created — {pkg}")
        return driver

    def ensure_app_running(self):
        """
        Kiểm tra Facebook đang chạy chưa, nếu chưa thì mở lên.
        Mirrors TikTokInstaller.ensure_app_running.
        """
        # Kiểm tra app có đang foreground không
        result = subprocess.run(
            ["adb", "-s", self.device.adb_id, "shell",
             "dumpsys activity activities | grep mResumedActivity"],
            capture_output=True, text=True
        )

        if FACEBOOK_PACKAGE not in result.stdout:
            print("[FB Installer] 📱 Mở Facebook App...")
            subprocess.run([
                "adb", "-s", self.device.adb_id, "shell",
                f"am start -n {FACEBOOK_PACKAGE}/{FACEBOOK_ACTIVITY}"
            ])
            time.sleep(4)   # Facebook khởi động chậm hơn TikTok
        else:
            print("[FB Installer] ✅ Facebook đang chạy")

        driver = self.create_appium_driver()

        # Chờ Facebook load xong — chờ newsfeed hoặc composer bar
        try:
            WebDriverWait(driver, 45).until(
                EC.presence_of_element_located((
                    AppiumBy.XPATH,
                    '//*[@resource-id="com.facebook.katana:id/newsfeed_view_pager"'
                    ' or @resource-id="com.facebook.katana:id/status_bar"'
                    ' or contains(@content-desc,"Trang chủ")'
                    ' or contains(@content-desc,"Home")]'
                ))
            )
            print("[FB Installer] ✅ Facebook sẵn sàng")
        except Exception:
            print("[FB Installer] ⚠️ Facebook mở nhưng không xác nhận được màn hình Home")

        return driver
    
    def stop_app(self):
        subprocess.run([
            "adb", "-s", self.device.adb_id, "shell",
            f"am force-stop {FACEBOOK_PACKAGE}"
        ])
        print("[App] ✅ Đã thoát TikTok")