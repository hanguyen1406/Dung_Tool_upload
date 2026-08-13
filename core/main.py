import os
import time
import random
import shutil
import subprocess

if "ANDROID_HOME" not in os.environ:
    os.environ["ANDROID_HOME"] = r"C:\AndroidSDK"

from core.config import DEVICES, TIKTOK_PACKAGE, TIKTOK_ACTIVITY, VIDEO_DIR
from automation.device_manager import DeviceManager
from automation.tiktok_installer import TikTokInstaller
from automation.tiktok_uploader import TikTokUploader


def kill_port(port: int):
    result = subprocess.run(
        f'netstat -aon | findstr :{port}',
        shell=True, capture_output=True, text=True
    )
    for line in result.stdout.strip().splitlines():
        parts = line.split()
        if parts and parts[-1].isdigit():
            subprocess.run(
                f'taskkill /F /PID {parts[-1]}',
                shell=True, capture_output=True
            )


def setup_device(device_id: str):
    """Tắt battery optimization — quan trọng với Vivo"""
    cmds = [
        "settings put global stay_on_while_plugged_in 3",
        "settings put system screen_off_timeout 2147483647",
        "settings put global low_power 0",
        "dumpsys deviceidle whitelist +io.appium.uiautomator2.server",
        "dumpsys deviceidle whitelist +io.appium.uiautomator2.server.test",
        "am set-inactive io.appium.uiautomator2.server false",
        "am set-inactive io.appium.uiautomator2.server.test false",
    ]
    for cmd in cmds:
        subprocess.run(
            ["adb", "-s", device_id, "shell"] + cmd.split(),
            capture_output=True
        )
    print(f"[Setup] ✅ Device {device_id} configured")


def start_appium_server(port: int):
    kill_port(port)  # dọn port cũ trước
    time.sleep(1)

    appium_path = shutil.which("appium") or "appium"
    print(f"[Appium] Using: {appium_path}")

    log_file = open(f"appium_{port}.log", "w", encoding="utf-8")
    proc = subprocess.Popen(
        [appium_path,
         "--port", str(port),
         "--relaxed-security",
         "--log-level", "error"],
        stdout=log_file,
        stderr=log_file,
        shell=True
    )
    time.sleep(5)
    print(f"[Appium] ✅ Server started on port {port}")
    return proc


def get_videos():
    exts = (".mp4", ".mov", ".avi")
    return [
        os.path.join(VIDEO_DIR, f)
        for f in os.listdir(VIDEO_DIR)
        if f.lower().endswith(exts)
    ]


def run_device(device_cfg: dict):
    print(f"[Main] connecting to device {device_cfg['name']}...")

    device = DeviceManager(device_cfg)
    if not device.connect():
        print(f"[Main] could not connect to {device_cfg['name']}, skipping")
        return

    # Setup device trước khi làm gì khác
    setup_device(device_cfg["device_id"])

    appium_proc = None
    try:
        appium_proc = start_appium_server(device_cfg["appium_port"])

        installer = TikTokInstaller(device, device_cfg["appium_port"])
        driver = installer.ensure_app_running(TIKTOK_PACKAGE, TIKTOK_ACTIVITY)

        videos = get_videos()
        if not videos:
            print("[Main] Không có video trong thư mục!")
            return

        uploader = TikTokUploader(driver, device_cfg["device_id"])  # ← fix adb_id
        uploader.upload(
            local_video_path=videos[0],
            caption="Làm tí thuốc bổ phổi mà nó lạ lắm :)))"
        )

    finally:
        if appium_proc:
            try:
                appium_proc.terminate()
            except Exception:
                pass
        device.disconnect()


if __name__ == "__main__":
    run_device(DEVICES[0])