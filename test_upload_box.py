import os
import sys
import time
import re
import random
import subprocess
import shutil
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
from google.oauth2.service_account import Credentials

# Thêm root path
sys.path.append(os.getcwd())

from core.config import DEVICES, TIKTOK_PACKAGE, TIKTOK_ACTIVITY, DEFAULT_CONFIG
from core.main import start_appium_server, setup_device
from automation.device_manager import DeviceManager
from automation.tiktok_installer import TikTokInstaller
from automation.tiktok_uploader import TikTokUploader

def download_video(video_url: str) -> str:
    print(f"[*] Đang tải video từ Drive: {video_url}")
    random_name = f"test_{random.randint(1000, 9999)}.mp4"
    output_path = f"./videos/{random_name}"
    os.makedirs("./videos", exist_ok=True)

    # Parse ID
    match = re.search(r"/d/([a-zA-Z0-9_-]+)|[?&]id=([a-zA-Z0-9_-]+)", video_url)
    if not match:
        raise ValueError(f"Không parse được file ID: {video_url}")

    file_id = match.group(1) or match.group(2)
    
    # Sử dụng credentials từ config
    creds = Credentials.from_service_account_file(
        DEFAULT_CONFIG["credentials_path"], 
        scopes=['https://www.googleapis.com/auth/drive.readonly']
    )
    service = build("drive", "v3", credentials=creds)

    with open(output_path, "wb") as f:
        request = service.files().get_media(fileId=file_id)
        dl = MediaIoBaseDownload(f, request, chunksize=10 * 1024 * 1024)
        done = False
        while not done:
            status, done = dl.next_chunk()
            if status:
                print(f"[Download] {int(status.progress() * 100)}%")

    print(f"[Download] ✅ {output_path}")
    return os.path.abspath(output_path)

def convert_to_h264(input_path: str) -> str:
    print(f"[*] Đang nhận diện cấu trúc và chuyển đổi về H.264 (Hỗ trợ Box Phone J7)...")
    output_path = input_path.replace(".mp4", "_h264.mp4")
    
    # Tìm file ffmpeg hệ thống hoặc sử dụng file tải lúc nãy
    ffmpeg_path = shutil.which("ffmpeg")
    if not ffmpeg_path:
        local_ffmpeg = os.path.join(os.getcwd(), "ffmpeg_extracted", "ffmpeg-master-latest-win64-gpl", "bin", "ffmpeg.exe")
        if os.path.exists(local_ffmpeg):
            ffmpeg_path = local_ffmpeg
            
    if not ffmpeg_path:
        print("[⚠️] Không tìm thấy FFmpeg, vẫn gửi định dạng gốc.")
        return input_path
        
    try:
        # Command render mượt, tốc độ nhanh, chuẩn H264
        cmd = [
            ffmpeg_path, "-y", "-i", input_path,
            "-c:v", "libx264", "-preset", "superfast", "-crf", "28", # CR28 superfast để giảm thời gian chờ render
            "-c:a", "aac", "-b:a", "128k",
            output_path
        ]
        # Không in log dài ngoằng của FFmpeg ra terminal
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
        print("[*] ✅ Convert H.264 thành công! Điện thoại đã có thể xem được video.")
        
        # Đè file gốc
        os.remove(input_path)
        os.rename(output_path, input_path)
        return input_path
    except Exception as e:
        print(f"[⚠️] Convert lỗi: {e}, bỏ qua.")
        return input_path

def test_box_upload():
    # Thông tin test từ user
    video_url = "https://drive.google.com/file/d/1duW84Nxrk_rX6QJAgvonEnp_qTwzfpPq/view?usp=sharing"
    caption = "Cung chủ triệu kiến Già Vô Danh gấp #cungchutrieuKien #giavodanh #phimtrungquoc #xuhuongtiktok #reviewphim "
    
    # Chọn device j7pro2 (thiết bị 520019e3eeef5449)
    # Tìm trong list DEVICES để chắc chắn
    device_cfg = next((d for d in DEVICES if d["name"] == "j7pro2"), DEVICES[0])
    
    print(f"\n--- 🚀 TEST UPLOAD BOX PHONE: {device_cfg['name']} ({device_cfg['device_id']}) ---")

    # 1. Tải video
    try:
        video_path = download_video(video_url)
        video_path = convert_to_h264(video_path)
    except Exception as e:
        print(f"❌ Lỗi tải video: {e}")
        return

    # 2. Setup Device & Appium
    print("[*] Đang setup thiết bị...")
    setup_device(device_cfg["device_id"])
    appium_proc = start_appium_server(device_cfg["appium_port"])

    try:
        # 3. Khởi tạo driver
        device = DeviceManager(device_cfg)
        if not device.connect():
            print("❌ Không connect được ADB")
            return
            
        print("[*] Đang khởi tạo Appium Driver...")
        installer = TikTokInstaller(device, device_cfg["appium_port"])
        driver = installer.create_appium_driver(TIKTOK_PACKAGE, TIKTOK_ACTIVITY)
        
        # 4. Tắt r mở lại TikTok từ đầu
        print("[*] Force stop TikTok để khởi động lại từ đầu...")
        subprocess.run(["adb", "-s", device_cfg["device_id"], "shell", "am", "force-stop", TIKTOK_PACKAGE])
        time.sleep(2)
        
        print("[*] Đẩy video vào thiết bị...")
        # Đẩy vào thư mục /sdcard/Movies/ hoặc /sdcard/DCIM/Camera tùy máy, 
        # nhưng thường /sdcard/Camera/ hoặc /sdcard/DCIM/Camera có thể bị TikTok bỏ qua nếu cache MediaStore lỗi.
        # Ta sẽ dùng một đường dẫn gallery chuẩn để upload box phone hay dùng:
        remote_path = f"/sdcard/Movies/{os.path.basename(video_path)}"
        subprocess.run(["adb", "-s", device_cfg["device_id"], "push", video_path, remote_path])
        # Force hệ thống quét lại toàn bộ file media để Gallery Android nhận diện video mới
        subprocess.run(["adb", "-s", device_cfg["device_id"], "shell", "am", "broadcast", "-a", "android.intent.action.MEDIA_SCANNER_SCAN_FILE", "-d", f"file://{remote_path}"])
        time.sleep(2) # Chờ android quét media

        print("[*] Khởi động lại TikTok (Cold start)...")
        subprocess.run(["adb", "-s", device_cfg["device_id"], "shell", "am", "start", "-n", f"{TIKTOK_PACKAGE}/{TIKTOK_ACTIVITY}"])
        print("[*] Đợi 10s cho TikTok load xong giao diện chính...")
        time.sleep(10)

        # 5. Upload Video trực tiếp bằng AppiumBy/XPath không tọa độ
        from appium.webdriver.common.appiumby import AppiumBy
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC

        print("\n[*] ĐANG TIẾN HÀNH UPLOAD BẰNG BỘ CHỌN XPATH/ID...")
        wait = WebDriverWait(driver, 15)

        # 5.1 Nhấn nút TẠO (+)
        print(" -> Nhấn nút tạo / Create")
        create_btn = wait.until(EC.presence_of_element_located((AppiumBy.XPATH, '//android.widget.Button[@content-desc="Create"]/android.widget.ImageView[2]')))
        create_btn.click()
        time.sleep(3)

        # 5.2 Chọn tab Upload / Tải lên
        print(" -> Chọn tab Upload / Tải lên")
        upload_tab = wait.until(EC.element_to_be_clickable((AppiumBy.XPATH, '//android.widget.FrameLayout[@resource-id="com.ss.android.ugc.trill:id/ch5"]')))
        upload_tab.click()
        time.sleep(3)

        # 5.3 Chọn video từ thư viện (video đầu tiên)
        print(" -> Chọn video đầu tiên từ thư viện")
        # View grid TikTok thường có id `com.ss.android.ugc.trill:id/n56`
        first_video = wait.until(EC.presence_of_element_located((AppiumBy.XPATH, '(//android.widget.ImageView[@resource-id="com.ss.android.ugc.trill:id/n56"])[1] | (//android.widget.FrameLayout[contains(@content-desc, "video")])[1] | //android.widget.GridView/android.widget.FrameLayout[1]')))
        first_video.click()
        time.sleep(3)

        # 5.4 Nhấn Next 1
        print(" -> Nhấn Next lần 1")
        next_btn = wait.until(EC.presence_of_element_located((AppiumBy.XPATH, '//android.widget.Button[@resource-id="com.ss.android.ugc.trill:id/vhh"]')))
        next_btn.click()
        time.sleep(4)

        # 5.5 Nhấn Next 2 (Màn hình Edit)
        try:
            print(" -> Nhấn Next lần 2 (nếu có ở màn hình Edit)")
            next_btn_2 = WebDriverWait(driver, 8).until(EC.presence_of_element_located((AppiumBy.XPATH, '//android.widget.LinearLayout[@resource-id="com.ss.android.ugc.trill:id/o6e"]')))
            next_btn_2.click()
            time.sleep(3)
        except:
            print(" -> Đã qua màn Edit")

        # 5.6 Nhập Caption
        print(" -> Nhập Caption")
        caption_input = wait.until(EC.presence_of_element_located((AppiumBy.XPATH, '//android.widget.EditText')))
        caption_input.send_keys(caption)
        time.sleep(2)

        # 5.7 Đăng video
        print(" -> Đăng Video!")
        post_btn = wait.until(EC.presence_of_element_located((AppiumBy.XPATH, '//android.widget.Button[@text="Đăng" or contains(@text, "Post")]')))
        post_btn.click()
        time.sleep(15) # Wait uploading
        
        print("\n" + "="*40)
        print(f"✅ THÀNH CÔNG! Đã nhấn nút upload.")
        print("="*40)
        
    except Exception as e:
        print(f"❌ Lỗi trong quá trình upload: {e}")
        if 'driver' in locals():
            try:
                with open("error_ui_dump.xml", "w", encoding="utf-8") as f:
                    f.write(driver.page_source)
                print("📝 Đã lưu cấu trúc UI hiện tại vào file: error_ui_dump.xml")
            except:
                pass
    finally:
        if 'appium_proc' in locals():
            appium_proc.terminate()
            print("[Appium] Server stopped.")
        
        # Mình đã comment đoạn xóa video lại để bạn có thể kiểm tra.
        # Nguyên nhân không thấy video là do tool tự động xóa file sau khi chạy xong!
        # if 'video_path' in locals() and os.path.exists(video_path):
        #     os.remove(video_path)

if __name__ == "__main__":
    test_box_upload()
