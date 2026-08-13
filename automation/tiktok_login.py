import time
import random
from appium.webdriver.common.appiumby import AppiumBy
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException

class TikTokLogin:
    def __init__(self, driver, account: dict):
        self.driver = driver
        self.account = account
        self.wait = WebDriverWait(driver, 20)

    def _human_type(self, element, text: str):
        """Gõ từng ký tự với delay ngẫu nhiên"""
        element.clear()
        for char in text:
            element.send_keys(char)
            time.sleep(random.uniform(0.05, 0.15))

    def _random_sleep(self, min_s=1.0, max_s=3.0):
        time.sleep(random.uniform(min_s, max_s))

    def _human_scroll(self, direction: str = "up"):
        """Cuộn màn hình giống người: chậm ở hai đầu, nhanh ở giữa.

        * direction='down' hoặc 'up'.
        * Chia hành trình thành 3 đoạn: start chậm, giữa nhanh, cuối chậm.
        """
        size = self.driver.get_window_size()
        w, h = size["width"], size["height"]
        x = w // 2

        if direction == "down":
            start_y = int(h * 0.8)
            end_y = int(h * 0.2)
        else:
            start_y = int(h * 0.2)
            end_y = int(h * 0.8)

        total_dist = abs(end_y - start_y)
        # phân chia: 10% đầu, 80% giữa, 10% cuối
        segments = [
            (0.1 * total_dist, random.uniform(800, 1200)),
            (0.8 * total_dist, random.uniform(200, 400)),
            (0.1 * total_dist, random.uniform(800, 1200)),
        ]

        current_y = start_y
        for dist, duration in segments:
            next_y = current_y + ( -dist if direction == "down" else dist )
            # driver.swipe dùng giữ nguyên toạ độ cố định x
            try:
                self.driver.swipe(x, int(current_y), x, int(next_y), int(duration))
            except Exception:
                # Appium 3+ uses W3C actions; build a pointer action manually
                actions = [{
                    "type": "pointer",
                    "id": "finger1",
                    "parameters": {"pointerType": "touch"},
                    "actions": [
                        {"type": "pointerMove", "duration": 0, "x": x, "y": int(current_y)},
                        {"type": "pointerDown", "button": 0},
                        {"type": "pause", "duration": int(duration)},
                        {"type": "pointerMove", "duration": int(duration), "x": x, "y": int(next_y)},
                        {"type": "pointerUp", "button": 0},
                    ],
                }]
                self.driver.perform_actions(actions)
                self.driver.release_actions()
            current_y = next_y
            time.sleep(random.uniform(0.05, 0.15))

    # alias với tên rõ hơn
    human_swipe = _human_scroll

    def _human_tap(self, element, jitter: float = 0.3):
        """Nhấn vào element nhưng thêm nhiễu tọa độ để không bấm chính giữa.

        jitter là tỷ lệ phần trăm của kích thước element.
        """
        loc = element.location
        size = element.size
        cx = loc["x"] + size["width"] / 2
        cy = loc["y"] + size["height"] / 2
        dx = random.uniform(-size["width"] * jitter / 2, size["width"] * jitter / 2)
        dy = random.uniform(-size["height"] * jitter / 2, size["height"] * jitter / 2)
        tx, ty = int(cx + dx), int(cy + dy)
        actions = [{
            "type": "pointer",
            "id": "finger1",
            "parameters": {"pointerType": "touch"},
            "actions": [
                {"type": "pointerMove", "duration": 0, "x": tx, "y": ty},
                {"type": "pointerDown", "button": 0},
                {"type": "pause", "duration": random.randint(50, 150)},
                {"type": "pointerUp", "button": 0},
            ],
        }]
        self.driver.perform_actions(actions)
        self.driver.release_actions()

    def dismiss_initial_popups(self):
        """Đóng các popup chào mừng / cookie"""
        popups = [
            '//android.widget.Button[@text="Allow"]',
            '//android.widget.Button[@text="Accept"]',
            '//android.widget.Button[@text="Skip"]',
            '//android.widget.Button[@text="Continue"]',
        ]
        for xpath in popups:
            try:
                btn = WebDriverWait(self.driver, 5).until(
                    EC.element_to_be_clickable((AppiumBy.XPATH, xpath))
                )
                self._human_tap(btn)
                self._random_sleep(1, 2)
            except TimeoutException:
                pass

    def login_with_email(self):
        """Đăng nhập bằng email/username"""
        print("[Login] Bắt đầu đăng nhập...")

        # Nhấn nút "Profile" hoặc "Log in"
        try:
            profile_tab = self.wait.until(
                EC.element_to_be_clickable((
                    AppiumBy.XPATH,
                    '//android.widget.FrameLayout[@content-desc="Profile"]'
                ))
            )
            self._human_tap(profile_tab)
        except TimeoutException:
            pass

        self._random_sleep()

        # Nhấn "Log in"
        login_btn = self.wait.until(
            EC.element_to_be_clickable((
                AppiumBy.XPATH,
                '//android.widget.Button[contains(@text,"Log in")]'
            ))
        )
        self._human_tap(login_btn)
        self._random_sleep()

        # Chọn "Use phone / email / username"
        email_option = self.wait.until(
            EC.element_to_be_clickable((
                AppiumBy.XPATH,
                '//*[contains(@text,"phone") or contains(@text,"email")]'
            ))
        )
        self._human_tap(email_option)
        self._random_sleep()

        # Chuyển sang tab Email nếu cần
        try:
            email_tab = self.wait.until(
                EC.element_to_be_clickable((
                    AppiumBy.XPATH, '//android.widget.TextView[@text="Email"]'
                ))
            )
            self._human_tap(email_tab)
        except TimeoutException:
            pass

        self._random_sleep()

        # Nhập email
        email_field = self.wait.until(
            EC.element_to_be_clickable((AppiumBy.XPATH, '//android.widget.EditText[1]'))
        )
        self._human_type(email_field, self.account["username"])
        self._random_sleep()

        # Nhấn Next
        next_btn = self.wait.until(
            EC.element_to_be_clickable((
                AppiumBy.XPATH,
                '//android.widget.Button[contains(@text,"Next") or contains(@text,"Continue")]'
            ))
        )
        self._human_tap(next_btn)
        self._random_sleep(2, 4)

        # Nhập password
        pass_field = self.wait.until(
            EC.element_to_be_clickable((AppiumBy.XPATH, '//android.widget.EditText[1]'))
        )
        self._human_type(pass_field, self.account["password"])
        self._random_sleep()

        # Nhấn Log in
        login_confirm = self.wait.until(
            EC.element_to_be_clickable((
                AppiumBy.XPATH,
                '//android.widget.Button[contains(@text,"Log in")]'
            ))
        )
        self._human_tap(login_confirm)

        print("[Login] ⏳ Đang chờ đăng nhập...")
        self._random_sleep(5, 8)

        # Kiểm tra đăng nhập thành công
        self._check_login_success()

    def _check_login_success(self):
        """Xác nhận đã vào được home feed"""
        try:
            self.wait.until(
                EC.presence_of_element_located((
                    AppiumBy.XPATH,
                    '//android.widget.FrameLayout[@content-desc="Home"]'
                ))
            )
            print("[Login] ✅ Đăng nhập thành công!")
        except TimeoutException:
            raise Exception("[Login] ❌ Đăng nhập thất bại - kiểm tra lại account/captcha")

    def login(self):
        self.dismiss_initial_popups()
        if self.account["method"] == "email":
            self.login_with_email()
        # Có thể thêm method "phone", "google", "facebook"...