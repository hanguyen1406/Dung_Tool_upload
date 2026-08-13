# automation/appium_utils.py
import random
from appium.webdriver.common.appiumby import AppiumBy
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from core.config import TIKTOK_IDS
from core.config_facebook import FACEBOOK_IDS


def tap_with_fallback(driver, platform, key: str, timeout: int = 6, jitter: float = 0.3):
    """
    Tìm element bằng resource-id trước.
    Nếu không tìm thấy → fallback tọa độ tương đối từ config.
    Luôn thêm jitter vào tọa độ tap.
    """
    if platform == "tiktok":
        element_id = TIKTOK_IDS.get(key)
        coords = TIKTOK_IDS.get("coords", {}).get(key)
    elif platform == "facebook":
        element_id = FACEBOOK_IDS.get(key)
        coords = FACEBOOK_IDS.get("coords", {}).get(key)
    else:
        print(f"Không tìm thấy platfomr: {platform}")
        return False
    if element_id and not element_id.startswith("("):
        try:
            el = WebDriverWait(driver, timeout).until(
                EC.presence_of_element_located((AppiumBy.ID, element_id))
            )
            r  = el.rect
            cx = r["x"] + r["width"]  / 2
            cy = r["y"] + r["height"] / 2
            dx = random.uniform(-r["width"]  * jitter / 2, r["width"]  * jitter / 2)
            dy = random.uniform(-r["height"] * jitter / 2, r["height"] * jitter / 2)
            driver.execute_script("mobile: clickGesture", {
                "x":        int(cx + dx),
                "y":        int(cy + dy),
                "duration": random.randint(50, 150),
            })
            print(f"[Tap] ✅ ID hit: {key}")
            return True
        except (TimeoutException, NoSuchElementException):
            pass

    # Fallback tọa độ
    if coords:
        size = driver.get_window_size()
        w, h = size["width"], size["height"]
        cx   = int(coords[0] * w)
        cy   = int(coords[1] * h)

        # Jitter tuyệt đối ±3% màn hình
        dx = int(random.uniform(-w * 0.03, w * 0.03))
        dy = int(random.uniform(-h * 0.03, h * 0.03))

        driver.execute_script("mobile: clickGesture", {
            "x":        cx + dx,
            "y":        cy + dy,
            "duration": random.randint(50, 150),
        })
        print(f"[Tap] ⚠️ Coord fallback: {key} → ({cx+dx}, {cy+dy})")
        return True

    print(f"[Tap] ❌ Không tìm thấy {key} (cả ID lẫn coords)")
    return False


def wait_for_element(driver, key: str, timeout: int = 6):
    """Chờ element xuất hiện, trả về element hoặc None"""
    element_id = TIKTOK_IDS.get(key)
    if not element_id:
        return None
    try:
        return WebDriverWait(driver, timeout).until(
            EC.presence_of_element_located((AppiumBy.ID, element_id))
        )
    except (TimeoutException, NoSuchElementException):
        return None