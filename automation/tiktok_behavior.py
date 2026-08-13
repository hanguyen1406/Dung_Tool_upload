import time
import random
from appium.webdriver.common.appiumby import AppiumBy
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from core.config import TIKTOK_IDS
from core.base_uploader import BaseUploader
from automation.appium_utils import tap_with_fallback

# ── Dữ liệu thực tế ───────────────────────────────────────────────────────────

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

LIKE_RATE    = 0.35
COMMENT_RATE      = 0.08  # 8%  vừa xem vừa comment
BROWSE_ONLY_RATE  = 0.12  # 12% chỉ vào xem comment rồi thoát
PROFILE_RATE = 0.12
FOLLOW_RATE  = 0.40
SKIP_RATE    = 0.30


class TikTokBehavior(BaseUploader):
    def __init__(self, driver, device_adb_id=None):
        super().__init__(driver, device_adb_id=device_adb_id)
        self._keyboard_open = False

    def _get_size(self):
        return self.driver.get_window_size()

    def _human_scroll(self, direction: str = "down"):
        """Swipe dứt khoát như người thật"""
        self._human_swipe(
            direction="up" if direction == "down" else "down",
            percent=random.uniform(0.75, 0.95),
            speed=random.randint(3000, 6000),
        )

    # ── Double tap like ───────────────────────────────────────────────────────

    def double_tap_like(self):
        size = self._get_size()
        w, h = size["width"], size["height"]

        tx = int(w * random.uniform(0.20, 0.70))
        ty = int(h * random.uniform(0.30, 0.65))

        gap_ms = random.randint(80, 180)
        self._tap_coordinate(tx, ty)
        time.sleep(gap_ms / 1000)
        self._tap_coordinate(
            tx + random.randint(-8, 8),
            ty + random.randint(-8, 8)
        )
        print(f"[Behavior {self.adb_id}] ❤️ Double tap like tại ({tx}, {ty})")
        self._random_sleep(0.3, 0.8)

    # ── Comment ───────────────────────────────────────────────────────────────

    def _open_comment_box(self) -> bool:
        """Mở drawer + tap vào EditText để mở keyboard"""
        if not self._open_comment_drawer():
            return False

        try:
            comment_bar = WebDriverWait(self.driver, 6).until(
                EC.presence_of_element_located((
                    AppiumBy.ID, TIKTOK_IDS["comment_bar"]
                ))
            )
            self._human_tap(comment_bar, jitter=0.3)
            self._random_sleep(1.0, 1.5)

            WebDriverWait(self.driver, 5).until(
                EC.presence_of_element_located((
                    AppiumBy.ID, TIKTOK_IDS["input_comment"]
                ))
            )
            return True
        except (TimeoutException, NoSuchElementException):
            return False
        
    def _close_comment_drawer(self):
        """Đóng comment drawer bằng cách tap vào vùng trên drawer"""
        size = self._get_size()
        w, h = size["width"], size["height"]

        # Vùng phía trên drawer (khoảng 10-29% chiều cao)
        # Đây là vùng tối bên ngoài drawer — tap vào đây để đóng
        tx = int(w * random.uniform(0.15, 0.85))
        ty = int(h * random.uniform(0.10, 0.29))

        self.driver.execute_script("mobile: clickGesture", {
            "x": tx + random.randint(-10, 10),
            "y": ty + random.randint(-10, 10),
        })
        self._random_sleep(0.8, 1.5)
        print(f"[Behavior {self.adb_id}] 💬 Đóng comment drawer")
        
    def _is_keyboard_open(self) -> bool:
        """Kiểm tra bàn phím ảo có đang mở không"""
        try:
            return self.driver.is_keyboard_shown()
        except Exception:
            return False

    def _open_comment_drawer(self) -> bool:
        """Chỉ mở comment drawer — KHÔNG focus EditText, KHÔNG mở keyboard"""
        try:
            print(f"bắt đầu tìm nút comment {TIKTOK_IDS['btn_comment_icon']}")
            btn = WebDriverWait(self.driver, 6).until(
                EC.presence_of_element_located((
                    AppiumBy.ID, TIKTOK_IDS["btn_comment_icon"]
                ))
            )

            self._human_tap(btn)
            self._random_sleep(1.5, 2.5)
        except (TimeoutException, NoSuchElementException):
            print(f"[Behavior {self.adb_id}] ⚠️ Không tìm thấy btn_comment_icon — dùng coords")
            if not tap_with_fallback(self.driver, "tiktok", "btn_comment_icon", timeout=0):
                return False
        
        try:
            print(f"Bắt đầu check drawer mở chưa {TIKTOK_IDS['comment_bar']}")
            # Verify drawer mở — chỉ cần comment_bar xuất hiện
            WebDriverWait(self.driver, 5).until(
                EC.presence_of_element_located((
                    AppiumBy.ID, TIKTOK_IDS["comment_bar"]
                ))
            )

            self._keyboard_open = self._is_keyboard_open()

            return True
        except TimeoutException:
            return False
        
    def _browse_comments(self):
        """Lướt xem comment một lúc trước khi comment"""
        scroll_count = random.randint(1, 3)
        for _ in range(scroll_count):
            # Đọc comment — dừng lại xem
            time.sleep(random.uniform(1.5, 3.5))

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

    def _open_and_browse_comments_only(self):
        """Vào xem comment rồi thoát, không comment"""
        if not self._open_comment_drawer():
            return

        if self._keyboard_open:
            print("Không có comment")
            self._random_sleep(1, 1.5)
            self._close_comment_drawer()
            self._close_comment_drawer()
            return

        # Lướt xem comment
        self._browse_comments()

        # Đôi khi đọc lâu hơn
        if random.random() < 0.3:
            time.sleep(random.uniform(2.0, 4.0))

        # Đóng drawer
        self._close_comment_drawer()

        self._random_sleep(0.8, 1.5)
        print(f"[Behavior {self.adb_id}] 👀 Xem comment xong, không comment")

    def leave_comment(self):
        self._keyboard_open = False
        if not self._open_comment_drawer():
            print(f"[Behavior {self.adb_id}] ⚠️ Không mở được comment box")
            return
        comment_bar = None
        try:
            if not self._keyboard_open:
                print(f"[Behavior {self.adb_id}] 📝 Đang comment...")
                # Thỉnh thoảng lướt xem comment trước (60% xác suất)
                if random.random() < 0.6:
                    print(f"[Behavior {self.adb_id}] 👀 Lướt xem comment trước khi comment")
                    self._browse_comments()

                try:
                    comment_bar = WebDriverWait(self.driver, 6).until(
                        EC.presence_of_element_located((
                            AppiumBy.ID, TIKTOK_IDS["comment_bar"]
                        ))
                    )
                    self._human_tap(comment_bar, jitter=0.1)
                except TimeoutException:
                    tap_with_fallback(self.driver, "tiktok", "comment_bar")
                print(f"[Behavior {self.adb_id}] 👆 Đã tap vào comment bar")
                self._random_sleep(1, 1.5)
            else:
                print(f"[Behavior {self.adb_id}] 📝 Bàn phím đã mở, sẵn sàng comment")

            text = random.choice(VN_COMMENTS)
            self._human_type(None, text)
            print(f"[Behavior {self.adb_id}] 📝 Comment đã nhập: {text}")
            self._random_sleep(2, 2.5)
            # print(f"[Behavior] 📝 Comment đã nhập: {text}")

            if not comment_bar:
                tap_with_fallback(self.driver, "tiktok", "comment_bar")
            else:
                self._human_tap(comment_bar, jitter=0.3)

            self._random_sleep(0.5, 1)

            try:
                send_btn = WebDriverWait(self.driver, 4).until(
                    EC.presence_of_element_located((
                        AppiumBy.ID, TIKTOK_IDS["btn_send_comment"]
                    ))
                )
                self._human_tap(send_btn)
            except TimeoutException:
                if not tap_with_fallback(self.driver, "tiktok", "btn_send_comment"):
                    raise Exception("Không tìm thấy nút gửi comment")

            print(f"[Behavior {self.adb_id}] 💬 Comment: {text}")
            self._random_sleep(1.0, 2.0)

            # Đọc thêm vài comment sau khi gửi (40% xác suất)
            if random.random() < 0.4:
                time.sleep(random.uniform(1.0, 2.5))
                self._human_swipe(
                    direction="up",
                    percent=random.uniform(0.2, 0.4),
                    speed=random.randint(800, 1800),
                )
                self._random_sleep(1.0, 2.0)

            # Đóng comment drawer
            self._close_comment_drawer()

            self._random_sleep(0.8, 1.5)

        except Exception as e:
            print(f"[Behavior {self.adb_id}] ⚠️ Comment lỗi: {e}")

    # ── View profile ──────────────────────────────────────────────────────────

    def view_profile(self) -> bool:
        """Swipe trái để xem profile tác giả"""
        self._human_swipe(
            direction="left",
            percent=random.uniform(0.6, 0.85),
            speed=random.randint(1500, 3000),
        )
        self._random_sleep(2.0, 3.5)

        try:
            WebDriverWait(self.driver, 6).until(
                EC.presence_of_element_located((
                    AppiumBy.ID, TIKTOK_IDS["btn_follow"]
                ))
            )
            print(f"[Behavior {self.adb_id}] 👤 Đang xem profile")
            return True
        except TimeoutException:
            print(f"[Behavior {self.adb_id}] ⚠️ Không vào được profile")
            return False

    def _is_following(self) -> bool:
        """Khi chưa follow: text = 'Follow', khi đã follow: text = 'Nhắn tin'"""
        try:
            btn = self.driver.find_element(
                AppiumBy.ID, TIKTOK_IDS["btn_follow"]
            )
            return "Nhắn tin" in btn.text or "Message" in btn.text
        except Exception:
            return False

    def _browse_profile(self):
        """Scroll lướt qua vài video trên profile"""
        scroll_count = random.randint(1, 3)
        for _ in range(scroll_count):
            self._human_scroll(direction="down")
            self._random_sleep(0.8, 2.0)

    def follow_user(self) -> bool:
        try:
            follow_btn = WebDriverWait(self.driver, 5).until(
                EC.presence_of_element_located((
                    AppiumBy.ID, TIKTOK_IDS["btn_follow"]
                ))
            )

            # Chỉ follow nếu chưa follow
            if "Nhắn tin" in follow_btn.text or "Message" in follow_btn.text:
                print(f"[Behavior {self.adb_id}] ℹ️ Đã follow rồi")
                return False
            
            self._human_tap(follow_btn, jitter=0.3)
            print(f"[Behavior {self.adb_id}] ➕ Followed!")
            self._random_sleep(0.8, 1.5)
            return True
        except TimeoutException:
            print(f"[Behavior {self.adb_id}] ⚠️ Không tìm thấy nút Follow")
            return False

    # ── Main behavior engine ──────────────────────────────────────────────────

    def _is_ad(self) -> bool:
        """Kiểm tra video hiện tại có phải quảng cáo không"""
        ad_indicators = [
            (AppiumBy.ID, TIKTOK_IDS["ads_sign"]),
            (AppiumBy.ID, TIKTOK_IDS["live_sign"]),
            (AppiumBy.ACCESSIBILITY_ID, 'Close'),
            (AppiumBy.XPATH, '//*[contains(@text,"Learn more") or contains(@text,"Sponsored") or contains(@text,"Shop now") or contains(@text,"Install now")]'),
        ]
        for by, value in ad_indicators:
            try:
                # self.driver.find_element(by, value)
                WebDriverWait(self.driver, 1).until(
                    EC.presence_of_element_located((by, value))
                )
                print(f"[Behavior {self.adb_id}] 🚫 Video quảng cáo — bỏ qua tương tác")
                return True
            except Exception:
                continue
        print(f"[Behavior {self.adb_id}] ✅ Không phát hiện dấu hiệu quảng cáo")
        return False
    
    def _handle_redirected_app(self):
        """
        Xử lý khi bị chuyển sang app khác do bấm vào quảng cáo.
        Nhấn back liên tục cho đến khi về TikTok.
        """
        from core.config import TIKTOK_PACKAGE
        max_back = 5

        for _ in range(max_back):
            try:
                current = self.driver.current_activity
                package = self.driver.current_package
                if package == TIKTOK_PACKAGE:
                    print("[Behavior] ✅ Đã về TikTok")
                    return True
            except Exception:
                pass

            print(f"[Behavior {self.adb_id}] 🔙 Nhấn back về TikTok...")
            self.driver.press_keycode(4)
            self._random_sleep(1.0, 2.0)

        print(f"[Behavior {self.adb_id}] ⚠️ Không về được TikTok sau 5 lần back")
        return False

    def interact_with_current_video(self, watch_time: float):
        did_like  = False
        did_visit = False

        if self._is_ad():
            print(f"[Behavior {self.adb_id}] 🚫 Bỏ qua tương tác với quảng cáo")
            return {"liked": False, "visited_profile": False}

        if random.random() < LIKE_RATE:
            self.double_tap_like()
            did_like = True

        if watch_time > 5:
            rand = random.random()
            if rand < COMMENT_RATE:
                # Vào xem rồi comment
                self.leave_comment()
            elif rand < COMMENT_RATE + BROWSE_ONLY_RATE:
                # Chỉ vào xem, không comment
                self._open_and_browse_comments_only()

        if watch_time > 8 and random.random() < PROFILE_RATE:
            if self.view_profile():
                # Kiểm tra có bị redirect không
                from core.config import TIKTOK_PACKAGE
                if self.driver.current_package != TIKTOK_PACKAGE:
                    print(f"[Behavior {self.adb_id}] ⚠️ Bị redirect sang app khác!")
                    self._handle_redirected_app()
                    return {"liked": did_like, "visited_profile": False}

                did_visit = True
                self._browse_profile()
                if watch_time > 15 and not self._is_following():
                    if random.random() < FOLLOW_RATE:
                        self.follow_user()
                self.press_back()

        return {"liked": did_like, "visited_profile": did_visit}

    def watch_and_interact(self) -> float:
        # ── Không hứng thú ────────────────────────────────────────────────────
        if random.random() < SKIP_RATE:
            skip_style = random.choice(["instant", "glance"])

            if skip_style == "instant":
                watch_time = random.uniform(0.8, 1.5)
            else:
                watch_time = random.uniform(1.5, 2.5)
                # Micro-swipe như đang do dự trước khi lướt
                if random.random() < 0.4:
                    self._human_swipe(
                        direction="up",
                        percent=random.uniform(0.08, 0.18),
                        speed=random.randint(1500, 2500),
                    )
                    time.sleep(random.uniform(0.3, 0.7))

            print(f"[Behavior {self.adb_id}] ⏩ Skip ({skip_style}) sau {watch_time:.1f}s")
            time.sleep(watch_time)
            return watch_time

        # ── Hứng thú ──────────────────────────────────────────────────────────
        watch_time = random.gauss(mu=8.0, sigma=4.0)
        watch_time = max(3.0, min(45.0, watch_time))

        if random.random() < 0.20:
            watch_time += random.uniform(3.0, 8.0)
            print(f"[Behavior {self.adb_id}] 🔁 Xem lại, tổng {watch_time:.1f}s")

        print(f"[Behavior {self.adb_id}] 👁 Xem {watch_time:.1f}s")
        time.sleep(watch_time)

        self.interact_with_current_video(watch_time)
        return watch_time

    def browse_session(self, min_minutes: float = 5.0, max_minutes: float = 8.0):
        """Lướt và tương tác trong khoảng min-max phút"""
        session_duration = random.uniform(min_minutes * 60, max_minutes * 60)
        start_time       = time.time()
        video_count      = 0

        print(f"[Session {self.adb_id}] ▶ Bắt đầu session {session_duration/60:.1f} phút")

        while True:
            elapsed = time.time() - start_time
            if elapsed >= session_duration:
                print(f"[Session {self.adb_id}] ✅ Kết thúc sau {elapsed/60:.1f} phút"
                      f" ({video_count} videos)")
                break

            self.watch_and_interact()
            video_count += 1

            # 5% nghỉ giữa chừng như bị distract
            if random.random() < 0.05:
                pause = random.uniform(5.0, 20.0)
                print(f"[Session {self.adb_id}] ⏸ Nghỉ {pause:.0f}s")
                time.sleep(pause)

            remaining = session_duration - (time.time() - start_time)
            if remaining <= 0:
                break

            self._human_scroll()
            self._random_sleep(0.3, 0.8)
