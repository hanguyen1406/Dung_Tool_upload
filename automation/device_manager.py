import subprocess
import time


class DeviceManager:
    def __init__(self, device_cfg: dict):
        self.cfg = device_cfg

        if device_cfg.get("usb", False):
            # USB mode: adb_id là device_id (serial number)
            self.adb_id = device_cfg.get("device_id", "")
        else:
            # TCP/IP mode
            self.adb_id = f"{device_cfg['adb_host']}:{device_cfg['adb_port']}"

    def connect(self) -> bool:
        if self.cfg.get("usb", False):
            result = subprocess.run(["adb", "devices"], capture_output=True, text=True)
            if self.adb_id and self.adb_id in result.stdout:
                print(f"[ADB] ✅ USB device found: {self.adb_id}")
                return True
            print(f"[ADB] ❌ Device not found: {self.adb_id}")
            return False
        else:
            result = subprocess.run(
                ["adb", "connect", self.adb_id],
                capture_output=True, text=True
            )
            connected = "connected" in result.stdout
            if connected:
                print(f"[ADB] ✅ TCP connected: {self.adb_id}")
            else:
                print(f"[ADB] ❌ TCP connect failed: {result.stdout}")
            return connected

    def disconnect(self):
        # Chỉ disconnect TCP/IP, USB không cần
        if not self.cfg.get("usb", False):
            subprocess.run(["adb", "disconnect", self.adb_id])

    def push_file(self, local_path: str, remote_path: str):
        subprocess.run([
            "adb", "-s", self.adb_id,
            "push", local_path, remote_path
        ], check=True)

    def shell(self, command) -> str:
        """Chạy shell command — nhận string hoặc list để tránh lỗi path có dấu cách"""
        if isinstance(command, str):
            args = command.split()
        else:
            args = command  # truyền list trực tiếp khi path có dấu cách

        result = subprocess.run(
            ["adb", "-s", self.adb_id, "shell"] + args,
            capture_output=True, text=True
        )
        return result.stdout.strip()

    def is_app_installed(self, package: str) -> bool:
        output = self.shell(f"pm list packages {package}")
        return package in output

    def install_apk(self, apk_path: str):
        print(f"[ADB] Installing APK...")
        result = subprocess.run([
            "adb", "-s", self.adb_id,
            "install", "-r", apk_path
        ], capture_output=True, text=True)
        if "Success" in result.stdout:
            print("[ADB] ✅ APK installed")
        else:
            raise Exception(f"Install failed: {result.stderr}")

    def grant_permissions(self, package: str):
        permissions = [
            "android.permission.READ_EXTERNAL_STORAGE",
            "android.permission.WRITE_EXTERNAL_STORAGE",
            "android.permission.CAMERA",
            "android.permission.RECORD_AUDIO",
            "android.permission.ACCESS_FINE_LOCATION",
        ]
        for perm in permissions:
            self.shell(f"pm grant {package} {perm}")
        print("[ADB] ✅ Permissions granted")