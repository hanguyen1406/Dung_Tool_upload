import sys
import os
import time

# Thêm ANDROID_HOME vào env của code để Appium nhận được
if "ANDROID_HOME" not in os.environ:
    os.environ["ANDROID_HOME"] = r"C:\AndroidSDK"

# Ensure we can import from core and automation
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from core.config import DEVICES
from automation.device_manager import DeviceManager
from automation.tiktok_installer import TikTokInstaller
from automation.account_warmer import AccountWarmer
from core.main import start_appium_server, setup_device, kill_port

def test_warmup():
    print("=== TEST WARMER CHO 1 MÁY ĐẦU TIÊN ===")
    
    # Lấy máy đầu tiên đang active trong config (chắc chắn là j7pro2 sau khi sửa config)
    device_cfg = DEVICES[0]
    device_id = device_cfg["device_id"]
    port = device_cfg["appium_port"]
    
    print(f"[1] Bắt đầu setup thiết bị {device_cfg['name']} ({device_id})...")
    setup_device(device_id)
    
    print(f"[2] Khởi động Appium trên port {port}...")
    appium_proc = start_appium_server(port)
    
    try:
        print("[3] Kết nối DeviceManager...")
        device = DeviceManager(device_cfg)
        if not device.connect():
            print("❌ Không thể kết nối thiết bị qua ADB!")
            return
            
        installer = TikTokInstaller(device, port)
        
        print("[4] Đang mở ứng dụng TikTok và kết nối driver...")
        driver = installer.create_appium_driver("com.ss.android.ugc.trill", "com.ss.android.ugc.aweme.splash.SplashActivity")
        
        print("\n[5] KHỞI ĐỘNG CHẾ ĐỘ LƯỚT TIKTOK LIÊN TỤC (15s/video)...")
        print("    - Nhấn Ctrl+C để dừng tool bất cứ lúc nào.")
        
        from automation.tiktok_behavior import TikTokBehavior
        behavior = TikTokBehavior(driver, device_id)
        
        video_count = 0
        while True:
            video_count += 1
            print(f"[Lướt] 👁 Đang xem video {video_count} trong 15s...")
            time.sleep(15)
            print(f"[Lướt] ⏬ Chuyển sang video tiếp theo...")
            behavior._human_scroll()
            time.sleep(1) # Nghỉ xíu trước khi lướt tiếp
        
        print("\n✅ HOÀN THÀNH!")
        
    except Exception as e:
        print(f"\n❌ Lỗi trong quá trình test: {e}")
    finally:
        print("\n[6] Đang dọn dẹp và tắt Appium...")
        if appium_proc:
            appium_proc.terminate()
        kill_port(port)
        print("Đã tắt hoàn tất.")

if __name__ == "__main__":
    test_warmup()
