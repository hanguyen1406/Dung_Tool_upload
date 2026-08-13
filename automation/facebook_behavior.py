from core.base_uploader import BaseUploader
from core.config_facebook import FACEBOOK_IDS
from automation.appium_utils import tap_with_fallback

from appium.webdriver.common.appiumby import AppiumBy
from selenium.webdriver.common.actions.action_builder import ActionBuilder
from selenium.webdriver.common.actions import interaction
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import random

VN_COMMENTS = [
    "hay quá", "đỉnh thật", "haha cười không nhặt được mồm",
    "ủa sao giống tôi thế", "xem mãi không chán", "chất lượng vãi",
    "thật không vậy", "cái này có thật không", "ôi trời ơi",
    "haha y chang tôi", "đúng quá đi", "bao giờ có phần 2",
    "xem đi xem lại mấy lần rồi", "tôi đã bị lừa vào đây",
    "không thể tin được", "bình luận để ghim", "hay thiệt",
    "sao giống tôi vậy 😂", "cười té ghế 😂😂", "quá đỉnh 🔥",
    "❤️❤️❤️", "thích quá đi", "ước gì mình làm được vậy",
    "học được rồi cảm ơn", "lưu lại xem sau", "ủa cái này mới à",
]

class FacebookBehavior(BaseUploader):

    # ── Tỉ lệ tương tác ──────────────────────────────────────────────────────
    # Dựa trên nghiên cứu hành vi người dùng thực tế trên Facebook
    LIKE_RATE        = 0.30   # 30% bài được like/react
    COMMENT_RATE     = 0.06   # 6% bài được comment
    SHARE_RATE       = 0.04   # 4% bài được share
    BROWSE_ONLY_RATE = 0.15   # 15% mở comment rồi đóng, không comment
    SKIP_RATE        = 0.35   # 35% lướt qua nhanh không đọc

    REACTIONS = ["like", "love", "haha", "wow"]
    REACTION_WEIGHTS = [0.55, 0.25, 0.12, 0.08]  # like nhiều nhất

    def __init__(self, driver):
        super().__init__(driver, device_adb_id = None)

    def scroll_feed(self):
        """
        Điều hướng Newsfeed: Tự động tính toán độ trễ và lực vuốt 
        ngẫu nhiên trước khi gọi hàm thực thi swipe.
        """
        # 1. Random hóa quãng đường (Percent)
        # 0.5 - 0.65: Vuốt ngắn (đang đọc dở)
        # 0.7 - 0.9: Vuốt dài (lướt qua bài không hay)
        random_percent = random.uniform(0.5, 0.9)
        
        # 2. Random hóa tốc độ (Speed)
        # 1500 - 2500: Vuốt chậm, từ tốn
        # 2501 - 4000: Vuốt nhanh, dứt khoát
        random_speed = random.randint(1500, 4000)

        print(f"[Behavior {self.adb_id}]🕵️ Đang lướt feed: Lực {int(random_percent*100)}% - Tốc độ {random_speed}")

        # 3. Gọi hàm thực thi gốc
        self._human_swipe(
            direction="up", 
            percent=random_percent, 
            speed=random_speed
        )

    def like_post(self, reaction: str):
        like_selector = [
            (AppiumBy.ACCESSIBILITY_ID, FACEBOOK_IDS["like_btn"])
        ]
        like_btn = self._try_find(like_selector)
        if like_btn:
            self.drop_reaction_dynamic(like_btn, reaction)
        else:
            print("[Behavior {self.adb_id}]Cannot detect like button")

    def _open_comment_drawer(self) -> bool:
        """Chỉ mở comment drawer — KHÔNG focus EditText, KHÔNG mở keyboard"""
        try:
            print(f"[Behavior {self.adb_id}] Bắt đầu tìm nút comment {FACEBOOK_IDS['btn_comment_icon']}")
            btn = WebDriverWait(self.driver, 6).until(
                EC.presence_of_element_located((
                    AppiumBy.ID, FACEBOOK_IDS["btn_comment_icon"]
                ))
            )

            self._human_tap(btn)
            self._random_sleep(1.5, 2.5)
        except (TimeoutException, NoSuchElementException):
            print("[Behavior {self.adb_id}] ⚠️ Không tìm thấy btn_comment_icon")
            return False
        
        try:
            print(f"Bắt đầu check drawer mở chưa {FACEBOOK_IDS['comment_bar']}")
            # Verify drawer mở — chỉ cần comment_bar xuất hiện
            WebDriverWait(self.driver, 5).until(
                EC.presence_of_element_located((
                    AppiumBy.CLASS_NAME, 'android.widget.EditText'
                ))
            )
            return True
        except TimeoutException:
            return False
        
    def _open_comment_box(self) -> bool:
        try:
            comment_box = self._try_find([
                (AppiumBy.ACCESSIBILITY_ID, FACEBOOK_IDS["comment_box"])
            ])
            if comment_box:
                self._human_tap(comment_box, 0,2)
                return True
            return False
        except (TimeoutException, NoSuchElementException):
            return False
        
    def _browse_comments(self):
        """Lướt xem comment một lúc trước khi comment"""
        scroll_count = random.randint(1, 3)
        for _ in range(scroll_count):
            # Đọc comment — dừng lại xem
            self._random_sleep(1.5, 3.5)

            # Scroll lên xem thêm comment
            self._human_swipe(
                direction="up",
                percent=random.uniform(0.3, 0.6),
                speed=random.randint(1000, 2500),
            )
            self._random_sleep(0.5, 1.2)

        # 30% scroll ngược lại lên đầu comment
        if random.random() < 0.3:
            self._human_swipe(
                direction="down",
                percent=random.uniform(0.4, 0.7),
                speed=random.randint(1500, 3000),
            )
            self._random_sleep(0.5, 1.0)
        
    def _close_comment_drawer(self):
        self.driver.press_keycode(4)
        self._random_sleep(0.5, 1)
        self.driver.press_keycode(4)
        self._random_sleep(0.5, 1)

    def leave_comment(self):
        if not self._open_comment_box():
            print(f"[Behavior {self.adb_id}] ⚠️ Không mở được comment box")
            return
        self._random_sleep(1, 1.5)
        print(f"[Behavior {self.adb_id}] 📝 Đang comment...")
        if random.random() < 0.6:
            print(f"[Behavior {self.adb_id}] 👀 Lướt xem comment trước khi comment")
            self._browse_comments()
        text = random.choice(VN_COMMENTS)
        self._human_type(None, text)
        self._random_sleep(1.5, 2)
        self.click_btn("ACCESSIBILITY_ID", "Send", "send_comment_btn")
        self._random_sleep(0.5, 1)

        # Đọc thêm vài comment sau khi gửi (40% xác suất)
        if random.random() < 0.4:
            self._random_sleep(1, 2.5)
            self._human_swipe(
                direction="up",
                percent=random.uniform(0.2, 0.4),
                speed=random.randint(800, 1800),
            )
            self._random_sleep(1.0, 2.0)

        self._close_comment_drawer()
        self._random_sleep(0.8, 1.5)

    def share_post(self):
        if not self._try_tap([(AppiumBy.ACCESSIBILITY_ID, FACEBOOK_IDS["share_btn"])]):
            print(f"[Behavior {self.adb_id}] ⚠️ Không tìm được nút share")
            return
        self.click_btn("ACCESSIBILITY_ID", "Share now", "share_public_btn")
        

    def drop_reaction_dynamic(self, element, reaction_type="love"):
        # 1. LẤY BOUNDS CỦA PHẦN TỬ (Vùng an toàn của nút Like)
        rect = element.rect
        x_min, y_min = rect['x'], rect['y']
        x_max = x_min + rect['width']
        y_max = y_min + rect['height']

        # LỚP NHIỄU 1: Random điểm chạm đầu tiên bên trong nút Like (không phải lúc nào cũng ở tâm)
        # Chúng ta trừ đi 5-10px lề để tránh chạm vào mép nút
        start_x = random.randint(int(x_min + 10), int(x_max - 10))
        start_y = random.randint(int(y_min + 5), int(y_max - 5))

        # 2. TÍNH TOÁN ĐÍCH ĐẾN (REACTION)
        offsets = {"love": 220, "haha": 330, "wow": 440, "sad": 550, "angry": 660}
        
        # LỚP NHIỄU 2: Random tọa độ đích (Target)
        # Thêm độ lệch ngẫu nhiên +/- 15px cho cả X và Y để ngón tay ảo không chạm đúng 1 chỗ
        noise_x = random.randint(-15, 15)
        noise_y = random.randint(-20, 20)
        
        target_x = start_x + offsets.get(reaction_type, 110) + noise_x
        target_y = start_y - 180 + noise_y # Di chuyển lên trên thanh reaction

        # 3. RANDOM THỜI GIAN (LỚP NHIỄU 3 & 4)
        long_press_time = random.uniform(1.2, 1.8) # Thời gian nhấn giữ
        glide_duration = random.randint(500, 900)   # Tốc độ trượt ngón tay

        print(f"[Behavior {self.adb_id}] 🕵️ Gesture Noise: Start({start_x},{start_y}) -> Target({target_x},{target_y}) "
            f"trong {glide_duration}ms")

        # 4. THỰC THI CHUỖI HÀNH ĐỘNG
        actions = ActionBuilder(self.driver)
        finger = actions.add_pointer_input(interaction.POINTER_TOUCH, "finger")

        # Bước 1: Di chuyển tới điểm chạm ngẫu nhiên
        finger.create_pointer_move(duration=0, x=start_x, y=start_y)
        
        # Bước 2: Nhấn xuống
        finger.create_pointer_down(button=0)
        
        # Bước 3: Giữ (Long press) với thời gian biến thiên
        finger.create_pause(long_press_time)

        # Bước 4: Trượt tới icon với tốc độ biến thiên
        finger.create_pointer_move(duration=glide_duration, x=target_x, y=target_y)
        
        # Bước 5: Thả tay
        finger.create_pointer_up(button=0)

        actions.perform()
        self._random_sleep(1, 2)

    def click_next_btn(self, fallback: str):
        print(f"[Behavior {self.adb_id}] Click Next button")
        next_bio_btn = self._try_find([
            (AppiumBy.XPATH, '//android.widget.Button[@content-desc="Next"]')
        ])
        if next_bio_btn:
            self._human_tap(next_bio_btn)
        else:
            tap_with_fallback(self.driver, "facebook", fallback)
        self._random_sleep(1.5, 2)

    def click_btn(self, by: str, selector: str, fallback: str):
        print(f"[Behavior {self.adb_id}] Click btn {fallback}")
        btn = None
        if by == "XPATH":
            btn = self._try_find([
                (AppiumBy.XPATH, selector)
            ])
        elif by == "ACCESSIBILITY_ID":
            btn = self._try_find([
                (AppiumBy.ACCESSIBILITY_ID, selector)
            ])
        elif by == "CLASS_NAME":
            btn = self._try_find([
                (AppiumBy.CLASS_NAME, selector)
            ])
        if btn:
            self._human_tap(btn)
        else:
            tap_with_fallback(self.driver, "facebook", fallback)
        self._random_sleep(1.5, 2)



    # ── Create Page ──────────────────────────────────────────────────────────

    def create_page(self, page_name: str, category: str, bio: str, website: str = None, email: str = None, phone: str = None):
        # Click Menu button
        print(f"[Behavior {self.adb_id}] Click Menu button")
        tap_with_fallback(self.driver, "facebook", "btn_menu_profile")
        # Click Create facebook page
        self.click_btn("XPATH", '//android.view.ViewGroup[@content-desc="Create Facebook Page"]', "create_page_button")

        self.click_btn("XPATH", '//android.view.View[@content-desc="Next"]', "next_create_page_button")

        print(f"[Behavior {self.adb_id}] Tap input")
        self._try_tap(
            [
                (AppiumBy.CLASS_NAME, 'android.widget.TextView')
            ]
        )
        self._random_sleep(1, 1.5)

        print(f"[Behavior {self.adb_id}] Type Page name")
        self._human_type(field=None, text=page_name)
        self._random_sleep(1.5, 2)

        self.click_next_btn("next_page_button")

        self.click_btn("CLASS_NAME", 'android.widget.EditText', "input_category")

        print(f"[Behavior {self.adb_id}] Type Page Category")
        self._human_type(None, category)
        self._random_sleep(0.5, 1)

        tap_with_fallback(self.driver, "facebook", "first_category")
        self._random_sleep(1, 1.5)

        self.click_btn("XPATH", '//android.widget.Button[@content-desc="Create"]/android.view.ViewGroup/android.view.ViewGroup', "create_page")
        
        self.click_btn("XPATH", '//android.widget.EditText[@text="Bio"]', "bio_input")

        print(f"[Behavior {self.adb_id}] Type bio")
        self._human_type(None, bio)
        self._random_sleep(1.5, 2)

        if website:
            self.click_btn("XPATH", '//android.widget.TextView[@text="Website"]', "website_input")
            self._human_type(None, website)

        if email:
            self.click_btn("XPATH", '//android.widget.TextView[@text="Email"]', "email_input")
            self._human_type(None, email)

        if phone:
            print("Input phone")
            self._human_swipe(percent=0.7, speed=2000)
            phone_input = self._try_find([
                (AppiumBy.XPATH, '//android.widget.TextView[@text="Phone number"]')
            ])
            if phone_input:
                self._human_tap(phone_input)
                self._random_sleep(0.5, 1)
                self._human_type(phone_input, phone)

        self.click_next_btn("next_bio_btn")

        self.click_next_btn("next_bio_btn")
              
        self.click_next_btn("next_bio_btn")
        
        print("Next button")
        done_btn = self._try_find([
            (AppiumBy.XPATH, '//android.widget.Button[@content-desc="Done"]')
        ])
        if done_btn:
            self._human_tap(done_btn)
        else:
            tap_with_fallback(self.driver, "facebook", "next_bio_btn")
        self._random_sleep(2, 2.5)

        self.click_btn("ACCESSIBILITY_ID", "Skip", "skip_btn")
        self.click_btn("ACCESSIBILITY_ID", "Skip", "skip_btn")
        self.click_btn("ACCESSIBILITY_ID", "Skip", "skip_btn")

    def _scroll_past(self):
        """
        Lướt qua bài — xử lý trường hợp lực ngẫu nhiên không đủ để
        đến bài tiếp theo. Thử tối đa 3 lần với lực tăng dần.
        """
        for attempt in range(3):
            percent = random.uniform(0.5 + attempt * 0.1, 0.7 + attempt * 0.1)
            speed   = random.randint(2000 + attempt * 500, 3500 + attempt * 500)
            self._human_swipe(direction="up", percent=percent, speed=speed)
            self._random_sleep(0.4, 0.8)

            # Kiểm tra đã sang bài mới chưa bằng cách check like button
            # Nếu không tìm thấy nút like → vẫn đang ở bài cũ → swipe thêm
            if attempt < 2:  # Không check lần cuối
                try:
                    from appium.webdriver.common.appiumby import AppiumBy
                    from selenium.webdriver.support.ui import WebDriverWait
                    from selenium.webdriver.support import expected_conditions as EC
                    WebDriverWait(self.driver, 2).until(
                        EC.presence_of_element_located((
                            AppiumBy.ID,
                            self._get_fb_id("like_btn")
                        ))
                    )
                    break   # Tìm thấy like btn → đã vào bài mới
                except Exception:
                    continue  # Chưa thấy → swipe thêm

    def _get_fb_id(self, key: str) -> str:
        """Helper lấy Facebook element ID từ config"""
        from core.config_facebook import FACEBOOK_IDS
        return FACEBOOK_IDS.get(key, "")

    def _can_interact(self) -> bool:
        """
        Kiểm tra bài hiện tại có đủ element để tương tác không.
        Trả về False nếu không tìm thấy nút like (chưa scroll đến vùng action bar).
        """
        from appium.webdriver.common.appiumby import AppiumBy
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC
        from selenium.common.exceptions import TimeoutException
        try:
            WebDriverWait(self.driver, 2).until(
                EC.presence_of_element_located((
                    AppiumBy.ACCESSIBILITY_ID, self._get_fb_id("like_btn")
                ))
            )
            return True
        except TimeoutException:
            return False

    def _scroll_to_action_bar(self) -> bool:
        """
        Scroll nhẹ xuống trong bài để hiện action bar (like/comment/share).
        Trả về True nếu tìm thấy, False nếu không.
        """
        for _ in range(3):
            if self._can_interact():
                return True
            # Scroll nhẹ xuống trong bài (không lướt sang bài khác)
            self._human_swipe(
                direction="up",
                percent=random.uniform(0.15, 0.25),
                speed=random.randint(800, 1200)
            )
            self._random_sleep(0.5, 1.0)
        return self._can_interact()

    def _read_post(self, read_time: float):
        """
        Giả lập đọc bài trong read_time giây.
        Đôi khi scroll nhẹ để đọc caption dài.
        """
        elapsed = 0.0
        while elapsed < read_time:
            # 25% xác suất scroll nhẹ để đọc thêm
            if random.random() < 0.25 and elapsed < read_time - 2:
                self._human_swipe(
                    direction="up",
                    percent=random.uniform(0.1, 0.2),
                    speed=random.randint(600, 1000)
                )
                self._random_sleep(0.3, 0.6)
                elapsed += 0.5

            chunk = random.uniform(1.5, 3.0)
            import time
            time.sleep(min(chunk, read_time - elapsed))
            elapsed += chunk

    def browse_session(self, min_minutes: float = 5.0, max_minutes: float = 10.0):
        """
        Lướt Facebook feed và tương tác giống người thật.

        Luồng mỗi bài:
          1. Scroll đến bài (lực random — đôi khi phải scroll thêm)
          2. Quyết định skip nhanh hay đọc
          3. Nếu đọc → thử scroll để hiện action bar
          4. Tương tác (like/comment/share) theo tỉ lệ thực tế
          5. Lặp lại đến hết thời gian session
        """
        import time
        import random

        session_secs = random.uniform(min_minutes * 60, max_minutes * 60)
        start        = time.time()
        post_count   = 0

        print(f"[FB Behavior] ▶ Session {session_secs/60:.1f} phút")

        while True:
            elapsed = time.time() - start
            if elapsed >= session_secs:
                print(f"[FB Behavior] ✅ Session kết thúc sau {elapsed/60:.1f} phút "
                      f"({post_count} bài)")
                break

            post_count += 1

            # ── Bước 1: Lướt sang bài mới ────────────────────────────────────
            self.scroll_feed()
            self._random_sleep(0.5, 1.2)

            # ── Bước 2: Skip nhanh hay đọc? ──────────────────────────────────
            if random.random() < self.SKIP_RATE:
                watch = random.uniform(0.8, 2.0)
                print(f"[FB Behavior] ⏩ Skip bài {post_count} sau {watch:.1f}s")
                time.sleep(watch)
                continue

            # Thời gian đọc bài — phân phối bình thường, clamp 3-30s
            read_time = min(30.0, max(3.0, random.gauss(mu=7.0, sigma=3.5)))

            # 15% xem lại lần 2 (scroll lên đọc lại)
            if random.random() < 0.15:
                read_time += random.uniform(3.0, 8.0)
                print(f"[FB Behavior] 🔁 Xem lại, tổng {read_time:.1f}s")

            print(f"[FB Behavior] 👁 Đọc bài {post_count} trong {read_time:.1f}s")
            self._read_post(read_time * 0.6)   # Đọc 60% thời gian trước

            # ── Bước 3: Scroll để hiện action bar (like/comment/share) ───────
            can_act = self._scroll_to_action_bar()

            # Đọc phần còn lại sau khi đã thấy action bar
            self._read_post(read_time * 0.4)

            if not can_act:
                # Không tìm thấy action bar → bài này không tương tác được
                print(f"[FB Behavior] ⚠️ Bài {post_count}: không hiện action bar")
                continue

            # ── Bước 4: Tương tác theo tỉ lệ ────────────────────────────────
            rand = random.random()

            if rand < self.LIKE_RATE:
                # Like / React
                reaction = random.choices(
                    self.REACTIONS,
                    weights=self.REACTION_WEIGHTS
                )[0]
                print(f"[FB Behavior] ❤️ React [{reaction}] bài {post_count}")
                self.like_post(reaction)
                self._random_sleep(0.5, 1.5)

                # Sau khi like, 20% comment thêm
                if random.random() < 0.20:
                    print(f"[FB Behavior] 💬 Comment thêm sau khi like")
                    self.leave_comment()

            elif rand < self.LIKE_RATE + self.COMMENT_RATE:
                # Comment (không nhất thiết like trước)
                print(f"[FB Behavior] 💬 Comment bài {post_count}")
                self.leave_comment()

            elif rand < self.LIKE_RATE + self.COMMENT_RATE + self.SHARE_RATE:
                # Share
                print(f"[FB Behavior] 🔗 Share bài {post_count}")
                # Like trước khi share (tự nhiên hơn)
                if random.random() < 0.6:
                    self.like_post("like")
                    self._random_sleep(0.8, 1.5)
                self.share_post()

            elif rand < self.LIKE_RATE + self.COMMENT_RATE + self.SHARE_RATE + self.BROWSE_ONLY_RATE:
                # Mở comment đọc rồi đóng, không comment
                print(f"[FB Behavior] 👀 Xem comment bài {post_count}")
                if self._open_comment_drawer():
                    self._browse_comments()
                    self._close_comment_drawer()

            else:
                # Không tương tác gì — chỉ đọc
                print(f"[FB Behavior] 📖 Đọc xong, không tương tác")

            # ── Nghỉ giữa các bài ────────────────────────────────────────────
            # 8% bị distract (dừng lại lâu hơn)
            if random.random() < 0.08:
                pause = random.uniform(8.0, 25.0)
                print(f"[FB Behavior] ⏸ Distracted, nghỉ {pause:.0f}s")
                time.sleep(pause)
            else:
                self._random_sleep(0.5, 1.5)