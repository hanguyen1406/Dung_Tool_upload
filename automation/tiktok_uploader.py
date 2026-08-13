from email.mime import text
import os
import time
import random
import subprocess
from appium.webdriver.common.appiumby import AppiumBy
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from automation.tiktok_behavior import TikTokBehavior
from automation.appium_utils import tap_with_fallback
from core.base_uploader import BaseUploader
from core.config import TIKTOK_IDS

from datetime import datetime

class TikTokUploader(BaseUploader):
    def __init__(self, driver, device_adb_id: str):
        super().__init__(driver, device_adb_id)

    # ─────────────────────────────────────────────────────────────────────
    # Upload flow
    # ─────────────────────────────────────────────────────────────────────

    def open_create_screen(self):
        """Nhấn nút + (Quay) ở thanh tab"""
        selectors = [
            (AppiumBy.ACCESSIBILITY_ID, "Create"),
            (AppiumBy.ACCESSIBILITY_ID, "Quay"),
            (AppiumBy.ID, TIKTOK_IDS["btn_create"]),
        ]
        for by, value in selectors:
            try:
                # Giảm timeout xuống 5s — nút này luôn hiện ở Home
                btn = WebDriverWait(self.driver, 5).until(
                    EC.presence_of_element_located((by, value))  # presence thay vì clickable — nhanh hơn
                )
                self._human_tap(btn)
                self._random_sleep(2, 3)
                print("[Upload] ✅ Mở create screen")
                return
            except TimeoutException:
                continue

        # Fallback bằng tọa độ tương đối
        if tap_with_fallback(self.driver, "tiktok", "btn_create"):
            return

        raise Exception("[Upload] ❌ Không tìm thấy nút tạo video")


    def switch_to_upload_tab(self):
        """Chuyển sang tab Upload / Gallery (thay vì Camera)"""
        selectors = [
            (AppiumBy.ID,    TIKTOK_IDS["tab_upload"]),
            (AppiumBy.ID,    TIKTOK_IDS["tab_upload_fallback"]),  # fallback id cũ
            (AppiumBy.XPATH, '//android.widget.TextView[@text="Upload"]'),
            (AppiumBy.XPATH, '//android.widget.TextView[@text="Tải lên"]'),
        ]
        for by, value in selectors:
            try:
                btn = WebDriverWait(self.driver, 8).until(
                    EC.element_to_be_clickable((by, value))
                )
                self._human_tap(btn)
                self._random_sleep(1, 2)
                print("[Upload] ✅ Chuyển sang tab Upload")
                return
            except TimeoutException:
                continue

        # Fallback bằng tọa độ tương đối
        if tap_with_fallback(self.driver, "tiktok", "tab_upload"):
            return

        raise Exception("[Upload] ❌ Không tìm thấy tab Upload")

    def select_first_video(self):
        """Chọn video đầu tiên trong gallery"""
        selectors = [
            (AppiumBy.ID,    TIKTOK_IDS["video_first"]),
            (AppiumBy.XPATH, '//android.widget.GridView[@resource-id="com.ss.android.ugc.trill:id/ii8"]/android.widget.FrameLayout[1]'),
            (AppiumBy.XPATH, '(//android.widget.ImageView[@resource-id="com.ss.android.ugc.trill:id/n56"])[1]'),
            # Fallback cũ
            (AppiumBy.XPATH,
            '(//android.widget.FrameLayout[@content-desc and'
            ' string-length(@content-desc) > 0])[1]'),
        ]
        for by, value in selectors:
            try:
                btn = WebDriverWait(self.driver, 15).until(
                    EC.presence_of_element_located((by, value))
                )
                print(btn)
                self._human_tap(btn, jitter=0.1)  # Tab vào video đầu tiên, có jitter để tránh tap lệch khi dùng clickGesture
                self._random_sleep(1, 2)
                print("[Upload] ✅ Đã chọn video đầu tiên")
                return
            except TimeoutException:
                continue

        # Fallback bằng tọa độ tương đối
        if tap_with_fallback(self.driver, "tiktok", "video_first"):
            return

        # Nhấn Next / Tiếp
        # next_btn = self.wait.until(
        #     EC.presence_of_element_located((
        #         AppiumBy.XPATH,
        #         '//*[contains(@text,"Next") or contains(@content-desc,"Next")'
        #         ' or contains(@text,"Tiếp") or contains(@content-desc,"Tiếp")]'
        #     ))
        # )
        # self._human_tap(next_btn)

    def skip_editing(self):
        """Bỏ qua màn hình chỉnh sửa — tối đa 3 lần"""
        next_selectors = [
            (AppiumBy.ID,    TIKTOK_IDS["btn_next_2_fallback"]),
            (AppiumBy.ID,    TIKTOK_IDS["btn_next_2"]),
            (AppiumBy.ID,    TIKTOK_IDS["btn_next_2_fallback_2"]),
            (AppiumBy.XPATH, '//*[contains(@text,"Next") or contains(@text,"Tiếp")]'),
        ]

        for attempt in range(2):
            found = False
            for by, value in next_selectors:
                try:
                    print(f"[Upload] ⏳ Đang tìm nút Next để bỏ qua editing, attempt {attempt + 1}...")
                    btn = WebDriverWait(self.driver, 6).until(
                        EC.presence_of_element_located((by, value))
                    )
                    print(f"[Upload] ✅ Tìm thấy nút Next, bỏ qua editing step {attempt + 1}")
                    self._human_tap(btn)
                    self._random_sleep(2, 3)
                    print(f"[Upload] skip editing step {attempt + 1}")
                    found = True
                    break
                except TimeoutException:
                    continue

            if not found:
                break  # Không còn nút Next → đã qua hết màn hình editing

    def fill_caption(self, caption: str):
        caption_selectors = [
            (AppiumBy.ID,    TIKTOK_IDS["input_caption"]),
            (AppiumBy.ID,    TIKTOK_IDS["input_caption_fallback"]),
        ]

        for by, value in caption_selectors:
            try:
                caption_field = WebDriverWait(self.driver, 15).until(
                    EC.presence_of_element_located((by, value))
                )
                print(caption_field)
                self._human_tap(caption_field, jitter=0.3)  # Tab vào video đầu tiên, có jitter để tránh tap lệch khi dùng clickGesture
                self._random_sleep(0.5, 1.0)
                print("[Upload] ✅ Đã chọn input caption")
                break
            except TimeoutException:
                continue

        # Fallback bằng tọa độ tương đối
        if not caption_field:
            tap_with_fallback(self.driver, "tiktok", "input_caption")

        full_text = caption

        try:
            print(f"[Upload] ⏳ Đang nhập caption bằng mobile...")
            self._human_type(caption_field, full_text)  # Gõ lại bằng human_type để đảm bảo caption đã vào, vì mobile: type đôi khi bị lỗi không gõ hết hoặc gõ sai font
            self._random_sleep(0.8, 1.5)
        except Exception:
            print(f"[Upload] ⚠️ mobile: type không hoạt động, chuyển sang send_keys thủ công...")
            for char in full_text:
                caption_field.send_keys(char)
                time.sleep(random.uniform(0.04, 0.08))

        self._random_sleep(1.0, 1.5)

        # Verify
        try:
            actual = caption_field.text
            if not actual or actual == "Thêm mô tả..." or len(actual) < 3:
                print("[Upload] ⚠️ Caption chưa vào, thử lại...")
                self._human_clear(caption_field)
                for char in full_text:
                    caption_field.send_keys(char)
                    time.sleep(random.uniform(0.04, 0.08))
        except Exception:
            pass

        # ← KHÔNG hide_keyboard ở đây — nút Đăng chỉ hiện khi keyboard mở
        print("[Upload] ✅ Đã nhập caption")

    def post_video(self):
        """Nhấn Đăng — nút chỉ hiện khi keyboard đang mở"""
        checkbox_music = self._try_find([
            (AppiumBy.CLASS_NAME, "android.widget.CheckBox")
        ])
        if checkbox_music:
            self._human_tap(checkbox_music, jitter=0.1)
        
        post_selectors = [
            (AppiumBy.ID,    TIKTOK_IDS["btn_post_fallback"]),  # fallback id cũ
            (AppiumBy.ID,    TIKTOK_IDS["btn_post"]),  # ← đúng id
            (AppiumBy.XPATH, '//android.widget.Button[@text="Đăng"]'),
            (AppiumBy.XPATH, '//android.widget.Button[contains(@text,"Post")]'),
        ]
        for by, value in post_selectors:
            try:
                btn = WebDriverWait(self.driver, 10).until(
                    EC.presence_of_element_located((by, value))
                )
                self._human_tap(btn)
                print("[Upload] ⏳ Đang đăng video...")
                break
            except TimeoutException:
                continue
            
        # Fallback bằng tọa độ tương đối
        if not btn:
            tap_with_fallback(self.driver, "tiktok", "btn_post")

        #Sao chép Liên kết
        time.sleep(15)  # Chờ video upload và xử lý, nếu quá nhanh sẽ không kịp hiện nút share
        share_selectors = [
            (AppiumBy.ID,    TIKTOK_IDS["share_btn_fallback"]),
            (AppiumBy.ID,    TIKTOK_IDS["share_btn"]),
        ]

        for by, value in share_selectors:
            try:
                share_btn = WebDriverWait(self.driver, 15).until(
                    EC.presence_of_element_located((by, value))
                )
                print(share_btn)
                self._human_tap(share_btn, jitter=0.2)  # Tab vào video đầu tiên, có jitter để tránh tap lệch khi dùng clickGesture
                self._random_sleep(0.5, 1.0)
                print("[Upload] ✅ Đã chọn nút share")
                break
            except TimeoutException:
                pass

        # Fallback bằng tọa độ tương đối
        if not share_btn:
            tap_with_fallback(self.driver, "tiktok", "share_btn")
        
        share_url_selectors = [
            (AppiumBy.ACCESSIBILITY_ID,    "Copy link"),
            (AppiumBy.ACCESSIBILITY_ID,    "Sao chép liên kết"),
        ]

        for by, value in share_url_selectors:
            try:
                share_url_btn = WebDriverWait(self.driver, 15).until(
                    EC.presence_of_element_located((by, value))
                )
                print(share_url_btn)
                self._human_tap(share_url_btn, jitter=0.2)  # Tab vào video đầu tiên, có jitter để tránh tap lệch khi dùng clickGesture
                self._random_sleep(0.5, 1.0)
                print("[Upload] ✅ Đã chọn share link")
                break
            except TimeoutException:
                pass
                
        url = self.get_clipboard_text()
        # Chờ về màn hình Đề xuất
        try:
            trend_selectors = [
                (AppiumBy.ACCESSIBILITY_ID,    "For You"),
                (AppiumBy.ACCESSIBILITY_ID,    "Đề xuất"),
            ]

            for by, value in trend_selectors:
                try:
                    trend_btn = WebDriverWait(self.driver, 15).until(
                        EC.presence_of_element_located((by, value))
                    )
                    print(trend_btn)
                    self._human_tap(trend_btn, jitter=0.2)  # Tab vào video đầu tiên, có jitter để tránh tap lệch khi dùng clickGesture
                    self._random_sleep(0.5, 1.0)
                    print("[Upload] ✅ Đã chọn về đề xuất")
                    break
                except TimeoutException:
                    pass
            return url
        except TimeoutException:
            print("[Upload] ⚠️ Không xác nhận được màn hình Home, kiểm tra thủ công")

    def upload(self, local_video_path: str, caption: str):
        tiktokbehavior = TikTokBehavior(self.driver, self.adb_id)
        tiktokbehavior.browse_session()  # Lướt TikTok một lúc trước khi upload để có session ổn định, tránh bị lỗi đăng video do session chưa sẵn sàng
        """Full flow upload"""
        self.push_video(local_video_path)
        self._random_sleep(1, 2)
        self.open_create_screen()
        self.switch_to_upload_tab()
        self.select_first_video()
        self.skip_editing()
        self.fill_caption(caption)
        url = self.post_video()
        tiktokbehavior.browse_session()
        return url
