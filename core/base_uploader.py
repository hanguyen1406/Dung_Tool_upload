import time
import random
import subprocess
import os
from appium.webdriver.common.appiumby import AppiumBy
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
 
 
class BaseUploader:
    """
    Base class chứa toàn bộ helper method tương tác người dùng.
    Không có platform-specific logic — chỉ là wrapper cho Appium gestures.
    """
 
    def __init__(self, driver, device_adb_id: str):
        self.driver = driver
        self.adb_id = device_adb_id
        self.wait   = WebDriverWait(driver, 30)

    # ──────────────────────────────────────────────────────────────────────────
    # Sleep helpers
    # ──────────────────────────────────────────────────────────────────────────
 
    def _random_sleep(self, min_s: float = 0.5, max_s: float = 2.0):
        time.sleep(random.uniform(min_s, max_s))

    # ──────────────────────────────────────────────────────────────────────────
    # Gesture helpers
    # ──────────────────────────────────────────────────────────────────────────
 
    def _tap_coordinate(self, x: int, y: int, duration_ms: int = None):
        """
        Tap vào tọa độ với nhiễu ngẫu nhiên về vị trí và thời gian.
        Mô phỏng sự không chính xác tự nhiên của ngón tay người.
        """
        # 1. Nhiễu tọa độ (Coordinate Jitter)
        # Lệch trong khoảng +/- 8 pixel là vùng an toàn để không bấm trượt nút
        # nhưng đủ để tạo ra một tập dữ liệu tọa độ "mấp mô"
        noise_x = random.randint(-8, 8)
        noise_y = random.randint(-8, 8)
        
        final_x = x + noise_x
        final_y = y + noise_y

        # 2. Nhiễu thời gian nhấn (Duration Jitter)
        # Nếu không truyền vào, ta lấy random từ 60ms - 180ms 
        # (Người thật thường không chạm nhanh dưới 50ms như máy)
        if duration_ms is None:
            final_duration = random.randint(60, 180)
        else:
            # Nếu có truyền vào, vẫn cộng thêm một chút nhiễu +/- 10%
            final_duration = int(duration_ms * random.uniform(0.9, 1.1))

        # 3. Thực thi clickGesture
        params = {
            "x": final_x, 
            "y": final_y,
            "duration": final_duration
        }
        
        try:
            self.driver.execute_script("mobile: clickGesture", params)
            # print(f"📍 Tap: ({final_x}, {final_y}) | Dur: {final_duration}ms")
        except Exception as e:
            print(f"⚠️ Lỗi khi thực hiện tap: {e}")

        # 4. Nhiễu thời gian phản ứng (Post-tap Delay)
        # Rất quan trọng: Sau khi chạm, người thật cần một khoảng thời gian cực ngắn 
        # để nhận diện app đã phản hồi hay chưa trước khi làm việc tiếp theo.

    def tap_relative(driver, x_rate, y_rate):
        """
        x_rate: 0.0 -> 1.0 (từ trái sang phải)
        y_rate: 0.0 -> 1.0 (từ trên xuống dưới)
        """
        size = driver.get_window_size()
        width = size['width']
        height = size['height']
        
        real_x = int(width * x_rate)
        real_y = int(height * y_rate)
        
        print(f"Fallback: Tapping at ({real_x}, {real_y})")
        driver.tap([(real_x, real_y)])

    def _human_tap(self, element, jitter: float = 0.4, repeats: int = 1):
        if jitter == 0:
            element.click()
            return
        
        print(f"[Human Tap] Tapping element {element.get_attribute('resource-id') or element.get_attribute('content-desc') or element.tag_name}")

        # Tối ưu: Lấy tất cả thông số trong 1 lần gọi duy nhất
        r = element.rect 
        cx = r["x"] + r["width"] / 2
        cy = r["y"] + r["height"] / 2

        for i in range(repeats):
            dx = random.uniform(-r["width"]  * jitter / 2, r["width"]  * jitter / 2)
            dy = random.uniform(-r["height"] * jitter / 2, r["height"] * jitter / 2)
            tx, ty = int(cx + dx), int(cy + dy)

            self.driver.execute_script("mobile: clickGesture", {"x": tx, "y": ty, "duration": random.randint(50, 150)})

            if repeats > 1 and i < repeats - 1: # Không sleep ở lần cuối cùng
                time.sleep(random.uniform(0.1, 0.3))

    def _human_swipe(self, direction: str = "up", percent: float = None, speed: int = None):
        """Swipe dứt khoát như người thật"""
        size = self.driver.get_window_size()
        w, h = size["width"], size["height"]
 
        # Nếu vuốt ngang (vào profile), nới rộng width để có quãng đường dài hơn
        if direction in ["left", "right"]:
            left = int(w * 0.05)   # Sát mép trái
            width = int(w * 0.9)   # Chiếm gần hết chiều ngang
            top = int(h * 0.2)     # Tránh thanh status bar
            height = int(h * 0.5)  # Vuốt ở khu vực giữa màn hình
            default_speed = random.randint(3000, 5000) # Nhanh hơn
            default_percent = random.uniform(0.85, 0.95) # Dài hơn
        else:
            # Giữ nguyên cho vuốt dọc (chuyển video)
            left = int(w * 0.2)
            top = int(h * 0.15)
            width = int(w * 0.6)
            height = int(h * 0.55)
            default_speed = random.randint(1500, 3000)
            default_percent = random.uniform(0.75, 0.95)

        self.driver.execute_script("mobile: swipeGesture", {
            "left": left,
            "top": top,
            "width": width,
            "height": height,
            "direction": direction,
            "percent": percent or default_percent,
            "speed": speed or default_speed,
        })

    def _human_scroll_down(self):
        self._human_swipe("up")
 
    def _human_scroll_up(self):
        self._human_swipe("down")

    # ──────────────────────────────────────────────────────────────────────────
    # Text input helpers
    # ──────────────────────────────────────────────────────────────────────────

    def _human_type(self, field, text: str):
        """Chia text thành từng từ, dùng mobile: type với delay tự nhiên giữa các từ"""
        words = text.split(" ")

        for i, word in enumerate(words):
            if not word:
                continue

            # Dừng như đang suy nghĩ (5% xác suất)
            if random.random() < 0.05:
                time.sleep(random.uniform(0.5, 1.5))

            # Gõ từ + dấu cách (trừ từ cuối)
            chunk = word + (" " if i < len(words) - 1 else "")
            self.driver.execute_script("mobile: type", {"text": chunk})

            # Delay sau từ
            if random.random() < 0.30:
                time.sleep(random.uniform(0.05, 0.12))  # burst
            else:
                time.sleep(random.uniform(0.15, 0.35))  # bình thường

            # Dừng lâu hơn sau # hoặc dấu câu
            if word.startswith("#") or word in (",", "!", "..."):
                time.sleep(random.uniform(0.2, 0.5))

    def _human_clear(self, field):
        """Xóa text bằng backspace từng ký tự như người thật"""
        # Select all rồi xóa 1 lần — tự nhiên hơn xóa từng ký tự
        # Người thật hay giữ backspace hoặc double tap chọn hết rồi xóa
        if random.random() < 0.5:
            # Cách 1: Double tap để select all → backspace
            field.send_keys(u'\ue009' + 'a')  # Ctrl+A (select all)
            time.sleep(random.uniform(0.1, 0.3))
            field.send_keys(u'\ue003')         # Backspace xóa hết
        else:
            # Cách 2: Backspace từng ký tự với delay
            current = field.text or ""
            for _ in range(len(current)):
                field.send_keys(u'\ue003')
                time.sleep(random.uniform(0.04, 0.09))

    def _hide_keyboard(self):
        try:
            if self.driver.is_keyboard_shown():
                self.driver.hide_keyboard()
                self._random_sleep(0.5, 1.0)
        except Exception:
            pass

    # ──────────────────────────────────────────────────────────────────────────
    # ADB / media helpers
    # ──────────────────────────────────────────────────────────────────────────

    def push_video(self, local_path: str) -> str:
        """Đẩy video lên /sdcard/Movies/"""
        filename    = os.path.basename(local_path)
        remote_path = f"/sdcard/Movies/{filename}"

        subprocess.run([
            "adb", "-s", self.adb_id,
            "push", local_path, remote_path
        ], check=True)

        subprocess.run([
            "adb", "-s", self.adb_id, "shell",
            f"am broadcast -a android.intent.action.MEDIA_SCANNER_SCAN_FILE"
            f" -d file://{remote_path}"
        ])
        time.sleep(2)
        print(f"[Upload] ✅ Video pushed: {remote_path}")
        return remote_path
    
    def press_back(self, times: int = 1):
        for _ in range(times):
            self.driver.press_keycode(4)
            self._random_sleep(0.5, 1.0)

    def get_clipboard_text(self) -> str:
        try:
            return self.driver.get_clipboard_text() or ""
        except Exception:
            return ""
        
    # ──────────────────────────────────────────────────────────────────────────
    # Wait helpers
    # ──────────────────────────────────────────────────────────────────────────

    def _wait_for(self, by, value, timeout: int = 15):
        return WebDriverWait(self.driver, timeout).until(
            EC.presence_of_element_located((by, value))
        )
 
    def _wait_clickable(self, by, value, timeout: int = 15):
        return WebDriverWait(self.driver, timeout).until(
            EC.element_to_be_clickable((by, value))
        )
 
    def _try_find(self, selectors: list, timeout: int = 8):
        """
        Thử lần lượt các selectors — trả về element đầu tiên tìm được.
        selectors = list of (AppiumBy.*, "value") tuples
        """
        for by, value in selectors:
            try:
                el = WebDriverWait(self.driver, timeout).until(
                    EC.presence_of_element_located((by, value))
                )
                return el
            except TimeoutException:
                continue
        return None
 
    def _try_tap(self, selectors: list, timeout: int = 8) -> bool:
        """Thử tap vào element đầu tiên tìm được từ danh sách selectors"""
        el = self._try_find(selectors, timeout)
        if el:
            self._human_tap(el)
            return True
        return False