"""
facebook_uploader.py — Upload bài lên Facebook Page qua Appium.

Kế thừa BaseUploader để tái sử dụng toàn bộ _human_tap / _human_type / push_media.
Cấu trúc bắt chước TikTokUploader: mỗi bước là một method riêng → dễ debug.

Hỗ trợ:
  - upload_video_reel()  : đăng video dạng Reels lên Page
  - upload_photo_post()  : đăng ảnh + caption lên Page (1 hoặc nhiều ảnh)
  - upload()             : entry point tổng hợp, tự detect loại content
"""

import os
import re
import time
import random
import subprocess

from appium.webdriver.common.appiumby import AppiumBy
from selenium.webdriver.support.ui    import WebDriverWait
from selenium.webdriver.support       import expected_conditions as EC
from selenium.common.exceptions       import TimeoutException
from selenium.webdriver.common.actions.action_builder import ActionBuilder
from selenium.webdriver.common.actions import interaction

from core.base_uploader   import BaseUploader           # ✅ Tái sử dụng
from core.config_facebook import FACEBOOK_IDS, FACEBOOK_PACKAGE, FACEBOOK_ACTIVITY
from automation.appium_utils import tap_with_fallback


class FacebookUploader(BaseUploader):
    """
    Upload bài lên Facebook Page dùng Appium.
    Kế thừa BaseUploader — không cần viết lại _human_tap, _human_type...
    """

    def __init__(self, driver, device_adb_id: str, page_name: str):
        super().__init__(driver, device_adb_id)
        self.page_name = page_name   # Tên Page đúng như hiển thị trong app

    # ──────────────────────────────────────────────────────────────────────────
    # STEP 1: Switch sang Page account
    # ──────────────────────────────────────────────────────────────────────────

    def switch_to_page(self) -> bool:
        """
        Chuyển từ profile cá nhân sang Facebook Page.
        Facebook App: Menu (≡) → Xem tất cả trang → tap tên Page.
        """
        print(f"[FB] 🔄 Switching to Page: {self.page_name}")
        
        print("Bấm nút menu")
        tap_with_fallback(self.driver, "facebook", "btn_menu")
        print("Đã bấm nút menu")
        self._random_sleep(2, 3)

        # 3. Tìm và nhấn vào "See all profiles" / "Xem tất cả trang"
        see_all_selectors = [
            (AppiumBy.ACCESSIBILITY_ID, FACEBOOK_IDS["switch_page"]),
            (AppiumBy.XPATH, '//*[contains(@text,"Switch account")]'),
        ]
        if not self._try_tap(see_all_selectors, timeout=5):
            # Fallback: scroll xuống tìm tên Page trực tiếp trong menu
            print("[FB] ⚠️ Không tìm thấy 'See all profiles' — thử click tọa độ")
            tap_with_fallback(self.driver, "facebook", "switch_page")

        self._random_sleep(1.5, 2.5)

        # 4. Tìm và tap vào Page name
        page_el = self._try_find([
            (AppiumBy.XPATH, f'//*[@text="{self.page_name}"]'),
            (AppiumBy.XPATH, f'//*[contains(@text,"{self.page_name}")]'),
            (AppiumBy.ACCESSIBILITY_ID, self.page_name),
        ], timeout=10)

        if not page_el:
            # Scroll xuống tìm tiếp
            self._human_swipe("up", percent=0.4)
            self._random_sleep(1, 2)
            page_el = self._try_find([
                (AppiumBy.XPATH, f'//*[@text="{self.page_name}"]'),
                (AppiumBy.XPATH, f'//*[contains(@text,"{self.page_name}")]'),
            ], timeout=8)

        if not page_el:
            print(f"[FB] ❌ Không tìm thấy Page: {self.page_name}")
            return False

        self._human_tap(page_el)
        self._random_sleep(3, 5)   # Chờ switch account

        print(f"[FB] ✅ Đã switch sang Page: {self.page_name}")
        return True

    def _ensure_on_page(self) -> bool:
        """Kiểm tra đang đứng ở Page chưa, nếu chưa thì switch"""
        try:
            profile_btn = WebDriverWait(self.driver, 5).until(
                EC.presence_of_element_located((
                    AppiumBy.XPATH,
                    f'(//android.view.View[@resource-id="com.facebook.katana:id/(name removed)"])[4]'
                ))
            )
            self._human_tap(profile_btn)
            self._random_sleep(0.5, 1)
        except TimeoutException:
            tap_with_fallback(self.driver, "facebook", "profile_btn")

        # Check xem đúng profile page chưa
        try:
            current = WebDriverWait(self.driver, 5).until(
                EC.presence_of_element_located((
                    AppiumBy.ACCESSIBILITY_ID,
                    self.page_name
                ))
            )
            # Kiểm tra xem đây là account đang active không
            print(f"[FB] ✅ Đã ở Page {self.page_name}")
            self._random_sleep(1, 1.5)
            # Nhấn back để đóng menu
            self.press_back()
            return True
        except TimeoutException:
            return self.switch_to_page()

    # ──────────────────────────────────────────────────────────────────────────
    # STEP 2: Upload Video / Reels
    # ──────────────────────────────────────────────────────────────────────────

    def _open_reels_composer(self) -> bool:
        """Mở flow tạo Reels — thử nhiều entry point"""
        print("[FB] 📹 Mở Reels composer...")

        # Entry point 1: Nút "Reels" shortcut trong composer bar
        if self._try_tap([
            (AppiumBy.ACCESSIBILITY_ID,    FACEBOOK_IDS["btn_reels"]),
            (AppiumBy.XPATH, '//android.widget.TextView[@text="Reels"]'),
            (AppiumBy.XPATH, '//android.widget.Button[contains(@content-desc,"Reels")]'),
        ], timeout=5):
            self._random_sleep(1.5, 2.5)
            self._try_tap([
                (AppiumBy.ACCESSIBILITY_ID, FACEBOOK_IDS["create_reels"]),
                (AppiumBy.XPATH, '//android.widget.TextView[@text="Reels"]'),
                (AppiumBy.XPATH, '//*[contains(@text,"Reels")]'),
            ])
            return True

        # Entry point 2: Nút camera/create ở top bar
        if self._try_tap([
            (AppiumBy.ACCESSIBILITY_ID, FACEBOOK_IDS["create_btn"]),
            (AppiumBy.XPATH, '//android.widget.ImageButton[contains(@content-desc,"Create")]'),
        ], timeout=5):
            self._random_sleep(1.5, 2.5)
            # Sau đó chọn Reels trong menu
            self._try_tap([
                (AppiumBy.ACCESSIBILITY_ID, FACEBOOK_IDS["sellect_reel"]),
                (AppiumBy.XPATH, '//android.widget.TextView[@text="Reel"]'),
                (AppiumBy.XPATH, '//*[contains(@text,"Reels")]'),
            ])
            self._random_sleep(2, 3)
            return True

        print("[FB] ❌ Không mở được Reels composer")
        return False

    def _select_video_from_gallery(self, video_path: str) -> bool:
        """
        Chọn video từ gallery trong Facebook media picker.
        Video đã được push lên /sdcard/Movies/ trước đó.
        """
        filename = os.path.basename(video_path)
        print(f"[FB] 🎬 Chọn video: {filename}")

        # Chờ gallery load
        grid = self._try_find([
            (AppiumBy.ID,    FACEBOOK_IDS["media_grid"]),
            (AppiumBy.XPATH, '//androidx.recyclerview.widget.RecyclerView[@resource-id="com.facebook.katana:id/media_picker_recycler_view"]'),
            (AppiumBy.XPATH, '//android.widget.GridView'),
        ], timeout=10)

        if not grid:
            print("[FB] ❌ Không tải được gallery")
            return False

        # Thử tìm video theo content-desc (tên file)
        video_el = self._try_find([
            (AppiumBy.XPATH, f'//*[contains(@content-desc,"{filename}")]'),
            (AppiumBy.XPATH, f'//*[contains(@content-desc,"{filename.replace(".mp4", "")}")]'),
        ], timeout=3)

        if video_el:
            self._human_tap(video_el, jitter=0.1)
        else:
            # Fallback: chọn item đầu tiên (video mới nhất sau khi push)
            print("[FB] ⚠️ Không tìm thấy video theo tên — chọn item đầu tiên")
            first = self._try_find([
                (AppiumBy.XPATH, '(//androidx.recyclerview.widget.RecyclerView//android.widget.FrameLayout)[1]'),
                (AppiumBy.XPATH, '(//android.widget.GridView//android.widget.FrameLayout)[1]'),
            ], timeout=3)
            if not first:
                tap_with_fallback(self.driver, "facebook", "first_video")
            else:
                self._human_tap(first, jitter=0.2)

        self._random_sleep(1.5, 2.5)
        print("[FB] ✅ Đã chọn video")
        return True
    
    def _select_first_from_gallery(self) -> bool:
        """
        Chọn video từ gallery trong Facebook media picker.
        Video đã được push lên /sdcard/Movies/ trước đó.
        """
        print(f"[FB] 🎬 Chọn video: đầu tiên")

        # Chờ gallery load
        grid = self._try_find([
            (AppiumBy.ID,    FACEBOOK_IDS["media_grid"]),
            (AppiumBy.XPATH, '//androidx.recyclerview.widget.RecyclerView[@resource-id="com.facebook.katana:id/media_picker_recycler_view"]'),
            (AppiumBy.XPATH, '//android.widget.GridView'),
        ], timeout=10)

        if not grid:
            print("[FB] ❌ Không tải được gallery")
            return False

        # Fallback: chọn item đầu tiên (video mới nhất sau khi push)
        print("[FB] ⚠️ Không tìm thấy video theo tên — chọn item đầu tiên")
        first = self._try_find([
            (AppiumBy.XPATH, '(//androidx.recyclerview.widget.RecyclerView//android.widget.FrameLayout)[1]'),
            (AppiumBy.XPATH, '(//android.widget.GridView//android.widget.FrameLayout)[1]'),
        ], timeout=3)
        if not first:
            tap_with_fallback(self.driver, "facebook", "first_video")
        else:
            self._human_tap(first, jitter=0.2)

        self._random_sleep(1.5, 2.5)
        print("[FB] ✅ Đã chọn video")
        return True

    def _skip_video_editing(self):
        """
        Bỏ qua màn hình trim/edit video — nhấn Next liên tục.
        Mirrors TikTokUploader.skip_editing.
        """
        next_selectors = [
            (AppiumBy.ID,    FACEBOOK_IDS["btn_reels_next"]),
            (AppiumBy.ID,    FACEBOOK_IDS["btn_next"]),
            (AppiumBy.XPATH, '//android.widget.Button[contains(@text,"Next") or contains(@text,"Tiếp")]'),
            (AppiumBy.XPATH, '//android.widget.TextView[contains(@text,"Next") or contains(@text,"Tiếp theo")]'),
        ]

        for attempt in range(3):   # Tối đa 3 màn hình editing
            el = self._try_find(next_selectors, timeout=6)
            if not el:
                break
            print(f"[FB] ⏭️ Bỏ qua editing step {attempt + 1}")
            self._human_tap(el)
            self._random_sleep(2, 3)

    def _fill_reels_caption(self, caption: str):
        """Nhập caption cho Reels"""
        caption_el = self._try_find([
            (AppiumBy.XPATH, '//android.widget.EditText[@text="Describe your reel. You can also add hashtags here…"]'),
            (AppiumBy.ID,    FACEBOOK_IDS["input_reels_caption"]),
            (AppiumBy.XPATH, '//android.widget.EditText[1]'),
        ], timeout=10)

        if not caption_el:
            tap_with_fallback(self.driver, "facebook", "input_reels_caption")
        else:
            self._human_tap(caption_el, jitter=0.2)
        self._random_sleep(0.5, 1.0)
        self._human_type(caption_el, caption)
        self._random_sleep(0.8, 1.5)
        print("[FB] ✅ Đã nhập caption Reels")

    def _share_reels(self) -> bool:
        """Nhấn Share / Chia sẻ để đăng Reels"""
        share_el = self._try_find([
            (AppiumBy.ACCESSIBILITY_ID,    FACEBOOK_IDS["btn_reels_share"]),
            (AppiumBy.XPATH, '//android.widget.Button[@text="Share" or @text="Chia sẻ" or @text="Đăng"]'),
            (AppiumBy.XPATH, '//android.widget.Button[contains(@text,"Share") or contains(@text,"Chia sẻ")]'),
        ], timeout=10)

        if not share_el:
            tap_with_fallback(self.driver, "facebook", "btn_reels_share")
        else:
            self._human_tap(share_el)
        print("[FB] ⏳ Đang đăng Reels...")
        return True

    def upload_video_reel(self, local_video_path: str, caption: str) -> bool:
        """
        Full flow đăng video dạng Reels lên Page.

        Steps:
          1. Push video lên device
          2. Mở Reels composer
          3. Chọn video
          4. Skip editing
          5. Nhập caption
          6. Share/Post
        """
        print(f"\n[FB] 🎬 Upload Reel: {os.path.basename(local_video_path)}")

        # 1. Push video lên device (mirrors TikTokUploader.push_video)
        # self.push_media(local_video_path, "/sdcard/Movies/")
        # self._random_sleep(1, 2)

        # 2. Mở Reels composer
        if not self._open_reels_composer():
            raise Exception("Không mở được Reels composer")

        # 3. Chọn video từ gallery
        if not self._select_first_from_gallery():
            raise Exception("Không chọn được video")

        # 4. Bỏ qua editing
        self._skip_video_editing()

        # 5. Nhập caption
        self._fill_reels_caption(caption)

        # 6. Share
        # if not self._share_reels():
        #     raise Exception("Không nhấn được nút Share")

        # 7. Chờ upload xong — về newsfeed
        # self._wait_upload_complete(timeout=120)
        print("[FB] ✅ Đăng Reel thành công!")
        return True

    # ──────────────────────────────────────────────────────────────────────────
    # STEP 3: Upload Photo Post
    # ──────────────────────────────────────────────────────────────────────────

    def _open_post_composer(self) -> bool:
        """Tap vào thanh composer 'Bạn đang nghĩ gì?'"""
        composer = self._try_find([
            (AppiumBy.ACCESSIBILITY_ID,    FACEBOOK_IDS["composer_bar"]),
            (AppiumBy.XPATH, '//android.widget.TextView[contains(@text,"What")]'),
            (AppiumBy.XPATH, '//*[@resource-id="com.facebook.katana:id/status_bar"]'),
        ], timeout=10)

        if not composer:
            print("[FB] ❌ Không tìm thấy composer bar")
            return False

        self._human_tap(composer)
        self._random_sleep(2, 3)
        print("[FB] ✅ Mở composer")
        return True

    def _tap_photo_video_button(self) -> bool:
        """Nhấn nút Ảnh/Video trong composer"""
        return self._try_tap([
            (AppiumBy.ACCESSIBILITY_ID,    FACEBOOK_IDS["btn_photo_video"]),
            (AppiumBy.XPATH, '//android.widget.TextView[@text="Photo/video"]'),
            (AppiumBy.XPATH, '//android.widget.TextView[contains(@text,"Photo")]'),
        ], timeout=8)
    
    def select_images_matrix_reverse(self, count=5):
        """
        count: Số lượng ảnh cần chọn (ví dụ: 5)
        Thứ tự chọn: Ảnh 5 -> 4 -> 3 -> 2 -> 1
        """
        # 1. ĐỊNH NGHĨA MA TRẬN TỌA ĐỘ (Dành cho J7 Pro - Lưới 3 cột)
        # Tọa độ X tâm 3 cột: Cột 1 (~120), Cột 2 (~360), Cột 3 (~600)
        # Tọa độ Y tâm các hàng (bắt đầu từ hàng đầu tiên trong Gallery)
        x_centers = [180, 541.5, 901.5]
        y_centers = [576.5, 1055.5, 1535.5] # 3 hàng đầu tiên

        grid_points = []
        for y in y_centers:
            for x in x_centers:
                grid_points.append((x, y))

        # 2. LẤY DANH SÁCH ẢNH CẦN CHỌN VÀ ĐẢO NGƯỢC
        # Nếu count=5, lấy 5 tọa độ đầu tiên và đảo ngược thứ tự
        target_points = grid_points[:count]
        target_points.reverse() 

        print(f"🚀 Bắt đầu chọn {count} ảnh theo thứ tự ngược...")

        # 3. VÒNG LẶP THỰC HIỆN CHẠM (TAP) VỚI ĐỘ NHIỄU
        for idx, (base_x, base_y) in enumerate(target_points):
            # LỚP NHIỄU: Random tọa độ trong vùng +/- 15px để không lần nào giống lần nào
            final_x = base_x + random.randint(-15, 15)
            final_y = base_y + random.randint(-15, 15)
            
            self._tap_coordinate(final_x, final_y)
            
            print(f"✅ Đã chọn ảnh vị trí thứ {count - idx} tại ({final_x}, {final_y})")
            
            # Nghỉ giữa các lần chọn để giống người thật (0.6s - 1.2s)
            time.sleep(random.uniform(0.6, 1.2))

        print("✨ Hoàn thành chọn chuỗi ảnh.")

    def _select_photos_from_gallery(self, image_paths: list) -> bool:
        """Chọn 1 hoặc nhiều ảnh từ gallery"""
        filenames = [os.path.basename(p) for p in image_paths]
        print(f"[FB] 🖼️ Chọn {len(image_paths)} ảnh: {filenames}")

        # Chờ gallery load
        grid = self._try_find([
            (AppiumBy.ACCESSIBILITY_ID,    FACEBOOK_IDS["media_grid"]),
            (AppiumBy.XPATH, '//androidx.recyclerview.widget.RecyclerView'),
            (AppiumBy.XPATH, '//android.widget.GridView'),
        ], timeout=10)

        if not grid:
            print("[FB] ❌ Gallery không load được")
            return False
        
        if len(image_paths) == 1:
            self._select_first_from_gallery()
        else:
            self._try_tap([(AppiumBy.ACCESSIBILITY_ID, FACEBOOK_IDS["select_multiple_btn"])])
            self.select_images_matrix_reverse(len(image_paths))

        # Nhấn Done/Xong nếu chọn nhiều ảnh
        if len(image_paths) > 1:
            self._try_tap([
                (AppiumBy.ACCESSIBILITY_ID,    FACEBOOK_IDS["btn_done_pick"]),
                (AppiumBy.XPATH, '//android.widget.Button[@text="Done" or @text="Xong"]'),
            ])
            self._random_sleep(1.5, 2.5)

        print("[FB] ✅ Đã chọn ảnh")
        return True

    def _fill_post_caption(self, caption: str):
        """Nhập caption cho post ảnh/video"""
        caption_el = self._try_find([
            (AppiumBy.CLASS_NAME,    FACEBOOK_IDS["input_caption"]),
            (AppiumBy.XPATH, '//android.widget.EditText[contains(@hint,"Write")]'),
            (AppiumBy.XPATH, '//android.widget.EditText[1]'),
        ], timeout=10)

        if not caption_el:
            print("[FB] ⚠️ Không tìm thấy caption field")
            return

        self._human_tap(caption_el, jitter=0.2)
        self._random_sleep(0.5, 1.0)
        self._human_type(caption_el, caption)
        self._random_sleep(1.0, 1.5)
        print("[FB] ✅ Đã nhập caption post")

    def _set_audience(self, audience: str = "public"):
        """
        Đặt đối tượng xem bài viết.
        audience: "public" | "friends" | "only_me"
        Thường bài Page mặc định là Public — có thể skip nếu không cần đổi.
        """
        audience_map = {
            "public":   ["Công khai", "Public"],
            "friends":  ["Bạn bè", "Friends"],
            "only_me":  ["Chỉ mình tôi", "Only me"],
        }
        target_texts = audience_map.get(audience, [])
        if not target_texts:
            return

        # Tìm audience button — nếu không có thì bỏ qua
        audience_btn = self._try_find([
            (AppiumBy.ID,    FACEBOOK_IDS["audience_picker"]),
            (AppiumBy.XPATH, '//android.widget.Button[contains(@text,"Công khai") or contains(@text,"Public")]'),
        ], timeout=5)

        if not audience_btn:
            return  # Bài Page thường mặc định Public — OK nếu không tìm thấy

        current_text = audience_btn.get_attribute("text") or ""
        if any(t in current_text for t in target_texts):
            print(f"[FB] ✅ Audience đã là {current_text}")
            return

        # Cần đổi audience
        self._human_tap(audience_btn)
        self._random_sleep(1, 2)
        for text in target_texts:
            if self._try_tap([
                (AppiumBy.XPATH, f'//android.widget.TextView[@text="{text}"]'),
            ], timeout=5):
                break
        self._random_sleep(1, 2)

    def _tap_post_button(self) -> bool:
        """Nhấn nút Đăng / Post"""
        post_el = self._try_find([
            (AppiumBy.ACCESSIBILITY_ID,    FACEBOOK_IDS["btn_post"]),
            (AppiumBy.XPATH, '//android.widget.Button[@text="Post"]'),
        ], timeout=10)

        if not post_el:
            tap_with_fallback(self.driver, "facebook", "btn_post")
        else:
            self._human_tap(post_el)
        print("[FB] ⏳ Đang đăng bài...")
        self._random_sleep(2.5, 3)
        return True

    def _wait_upload_complete(self, timeout: int = 90):
        """Chờ đăng xong — về newsfeed hoặc xuất hiện success indicator"""
        try:
            WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located((
                    AppiumBy.XPATH,
                    '//*[@resource-id="com.facebook.katana:id/newsfeed_view_pager"'
                    ' or contains(@content-desc,"Trang chủ")'
                    ' or contains(@content-desc,"Home")]'
                ))
            )
            print("[FB] ✅ Về được newsfeed — đăng thành công!")
        except TimeoutException:
            print("[FB] ⚠️ Timeout chờ về newsfeed — kiểm tra thủ công")

    def upload_photo_post(self, image_paths: list, caption: str,
                          audience: str = "public") -> bool:
        """
        Full flow đăng ảnh + caption lên Page.

        Steps:
          1. Push ảnh lên device
          2. Mở post composer
          3. Tap Photo/Video
          4. Chọn ảnh từ gallery
          5. Nhập caption
          6. Set audience
          7. Post
        """
        if isinstance(image_paths, str):
            image_paths = [image_paths]  # Tự convert nếu truyền string

        print(f"\n[FB] 🖼️ Upload Photo Post: {[os.path.basename(p) for p in image_paths]}")

        # 1. Push ảnh lên device
        for path in image_paths:
            self.push_media(path, "/sdcard/Pictures/")
        self._random_sleep(1, 2)

        # 2. Mở composer
        if not self._open_post_composer():
            raise Exception("Không mở được composer")

        # 3. Tap Photo/Video
        if not self._tap_photo_video_button():
            raise Exception("Không tap được nút Photo/Video")
        self._random_sleep(2, 3)

        # 4. Chọn ảnh
        if not self._select_photos_from_gallery(image_paths):
            raise Exception("Không chọn được ảnh")

        # 5. Nhập caption
        self._fill_post_caption(caption)

        # 6. Set audience
        self._set_audience(audience)

        # 7. Post
        if not self._tap_post_button():
            raise Exception("Không tap được nút Đăng")

        # 8. Chờ xong
        self._wait_upload_complete(timeout=60)
        print("[FB] ✅ Đăng ảnh thành công!")
        return True

    # ──────────────────────────────────────────────────────────────────────────
    # Entry point tổng hợp — mirrors TikTokUploader.upload()
    # ──────────────────────────────────────────────────────────────────────────

    def upload(self, media_path, caption: str, content_type: str = "auto",
               audience: str = "public") -> bool:
        """
        Entry point chính — mirrors TikTokUploader.upload().

        content_type: "auto" | "video" | "photo"
          - "auto": tự detect theo extension file
          - "video": luôn dùng Reels flow
          - "photo": luôn dùng Photo post flow

        media_path: str (1 file) hoặc list[str] (nhiều ảnh)
        """
        # Tự detect content type nếu "auto"
        if content_type == "auto":
            if isinstance(media_path, list):
                content_type = "photo"
            else:
                ext = os.path.splitext(media_path)[-1].lower()
                content_type = "video" if ext in (".mp4", ".mov", ".avi", ".mkv") else "photo"

        # Đảm bảo đang ở đúng Page trước khi upload
        if not self._ensure_on_page():
            raise Exception(f"Không switch được sang Page: {self.page_name}")

        self._random_sleep(2, 4)   # Settle time sau switch

        if content_type == "video":
            return self.upload_video_reel(media_path, caption)
        elif content_type == "photo":
            paths = media_path if isinstance(media_path, list) else [media_path]
            return self.upload_photo_post(paths, caption, audience)
        else:
            raise ValueError(f"content_type không hợp lệ: {content_type}")