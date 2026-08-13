# import gspread
# from google.oauth2.service_account import Credentials

# scope = [
#     "https://www.googleapis.com/auth/spreadsheets",
#     "https://www.googleapis.com/auth/drive"
# ]

# creds = Credentials.from_service_account_file(
#     "lunar-crowbar-489503-q7-43f79430409f.json",
#     scopes=scope
# )

# client = gspread.authorize(creds)

# sheet = client.open_by_key("1Ho_FrKn5Q8ch9HSxqruNY-YaoUQA55wMMBY5CKW4k5Q").sheet1
# data = sheet.get_all_records()
# data = [data for data in data if data["Status"] == "Chưa Đăng"]
# print(f"link: {data[0].get('Link Video Driver')}")
# print(f"title: {data[0].get('Title Tiktok')}")

from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from appium.webdriver.common.appiumby import AppiumBy
from automation.tiktok_installer import TikTokInstaller
from core.config import DEVICES, YOUTUBE_PACKAGE, YOUTUBE_ACTIVITY, TIKTOK_PACKAGE, TIKTOK_ACTIVITY
from core.config_facebook import FACEBOOK_ACTIVITY, FACEBOOK_PACKAGE, FACEBOOK_IDS
from automation.device_manager import DeviceManager
from automation.tiktok_uploader import TikTokUploader
from core.main import start_appium_server
from automation.tiktok_behavior import TikTokBehavior
from automation.account_warmer import AccountWarmer
from automation.facebook_uploader import FacebookUploader
from automation.facebook_behavior import FacebookBehavior

# for device in DEVICES:
#     device_mng   = DeviceManager(device)

#     # appium_proc = start_appium_server(DEVICES[0]["appium_port"])
#     tiktok_path = "C:\Users\DungDo\Downloads\tiktok.apk"
#     installer = TikTokInstaller(device_mng, device.get("appium_port"))
#     installer.install(tiktok_path, TIKTOK_PACKAGE)
# driver = installer.create_appium_driver(FACEBOOK_PACKAGE, FACEBOOK_ACTIVITY)

# facebook_uploader = FacebookUploader(driver, DEVICES[0]["device_id"], "Test 1")
# facebook_uploader.switch_to_page()

device_mng   = DeviceManager(DEVICES[0])
installer = TikTokInstaller(device_mng, DEVICES[0].get("appium_port"))
driver = installer.create_appium_driver(TIKTOK_PACKAGE, TIKTOK_ACTIVITY)

facebook_behavior = FacebookBehavior(driver)
facebook_behavior.browse_session()

# facebook_uploader = FacebookUploader(driver, DEVICES[0].get("device_id"), "Quần áo đẹp Hải Anh")

# facebook_uploader._fill_post_caption("test đăng")



# Đợi tối đa 10 giây cho đến khi element xuất hiện
# behavior = TikTokBehavior(driver)
# behavior.view_profile()
# status = behavior.browse_session()
# print(f"Đang follow: {status}")

# tiktokuploader = TikTokUploader(driver, DEVICES[0]["device_id"])
# tiktokuploader.open_create_screen()
# tiktokuploader.switch_to_upload_tab()
# tiktokuploader.select_first_video()
# tiktokuploader.fill_caption()
# print(f"URL vừa copy: {url}")
# try:
#     driver.quit()
# except Exception:
#     pass

# 3. Tắt Appium server
# appium_proc.terminate()


# import subprocess
# import concurrent.futures
# from datetime import datetime

# # Danh sách các thông số cần kiểm tra
# CHECK_COMMANDS = {
#     "ADB": "settings get global adb_enabled",
#     "DevOpts": "settings get global development_settings_enabled",
#     "Acc": "settings get secure enabled_accessibility_services",
#     "Debug": "getprop ro.debuggable",
#     "Root": "which su"
# }

# def run_adb(device_id, command):
#     try:
#         cmd = ['adb', '-s', device_id, 'shell', command]
#         result = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
#         return result.stdout.strip()
#     except:
#         return "Error"

# def check_single_device(device_id):
#     results = {"ID": device_id}
    
#     # Kiểm tra từng hạng mục
#     res_adb = run_adb(device_id, CHECK_COMMANDS["ADB"])
#     res_dev = run_adb(device_id, CHECK_COMMANDS["DevOpts"])
#     res_acc = run_adb(device_id, CHECK_COMMANDS["Acc"])
#     res_debug = run_adb(device_id, CHECK_COMMANDS["Debug"])
#     res_root = run_adb(device_id, CHECK_COMMANDS["Root"])

#     # Đánh giá nhanh trạng thái (SAFE/RISK)
#     # Nếu ADB bật, DevOpts bật hoặc có Root binary thì đánh dấu RISK
#     is_risk = (res_adb == '1' or res_dev == '1' or res_root != "" or res_debug == '1')
    
#     results["Status"] = "⚠️ RISK" if is_risk else "✅ SAFE"
#     results["Details"] = f"ADB:{res_adb} | Dev:{res_dev} | Debug:{res_debug} | Root:{'Yes' if res_root else 'No'}"
    
#     return results

# def get_connected_devices():
#     output = subprocess.run(['adb', 'devices'], capture_output=True, text=True).stdout
#     devices = re.findall(r'^(\S+)\tdevice$', output, re.MULTILINE)
#     return devices

# import re

# def main():
#     devices = get_connected_devices()
#     if not devices:
#         print("❌ Không tìm thấy thiết bị nào đang kết nối!")
#         return

#     print(f"🚀 Đang quét {len(devices)} thiết bị... \n")
#     print(f"{'DEVICE ID':<20} | {'STATUS':<10} | {'DETAILS'}")
#     print("-" * 70)

#     # Sử dụng ThreadPoolExecutor để chạy song song
#     with concurrent.futures.ThreadPoolExecutor(max_workers=20) as executor:
#         future_to_device = {executor.submit(check_single_device, d): d for d in devices}
#         for future in concurrent.futures.as_completed(future_to_device):
#             res = future.result()
#             print(f"{res['ID']:<20} | {res['Status']:<10} | {res['Details']}")

# if __name__ == "__main__":
#     main()

















# from concurrent.futures import ThreadPoolExecutor

# def worker_install(device_info):
#     """Hàm xử lý cài đặt cho từng thiết bị đơn lẻ"""
#     try:
#         # Sửa ở đây: Thay adb_id bằng device_id
#         current_id = device_info.get('device_id') 
        
#         print(f"🚀 [Device {current_id}] Đang bắt đầu cài đặt...")
        
#         device_mng = DeviceManager(device_info)
#         tiktok_path = r"C:\Users\DungDo\Downloads\SocksDroid_1.0.4_APKPure.apk"
        
#         installer = TikTokInstaller(device_mng, device_info.get("appium_port"))
#         installer.install(tiktok_path, "net.typeblog.socks")
        
#         print(f"✅ [Device {current_id}] Cài đặt hoàn tất!")
#     except Exception as e:
#         # Quan trọng: In ra lỗi cụ thể để biết tại sao fail
#         print(f"❌ [Device {device_info.get('device_id')}] Lỗi: {str(e)}")

# # Chạy song song
# # max_workers có thể để bằng số lượng máy trong farm của bạn
# if __name__ == "__main__":
#     print(f"🔍 Debug: Danh sách DEVICES đang có {len(DEVICES)} thiết bị.")
    
#     # Chỉ nên cài tối đa 4-5 máy cùng lúc để bảo vệ Hub USB và ổn định đường truyền
#     with ThreadPoolExecutor(max_workers=5) as executor:
#         executor.map(worker_install, DEVICES)

#     print("🏁 Tất cả tiến trình cài đặt đã được kích hoạt.")
