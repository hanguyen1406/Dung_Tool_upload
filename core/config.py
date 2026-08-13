import json
import os

# ── Paths ─────────────────────────────────────────────────────────────────────
CONFIG_PATH     = "data/farm_config.json"
TIKTOK_IDS_PATH = "data/tiktok_ids.json"

# ── Default config ────────────────────────────────────────────────────────────
DEFAULT_CONFIG = {
    "poll_interval":      300,
    "sheet_url":          "https://docs.google.com/spreadsheets/d/1Ho_FrKn5Q8ch9HSxqruNY-YaoUQA55wMMBY5CKW4k5Q/edit?gid=0#gid=0",
    "credentials_path":   "data/credential.json",
    "video_max_age_hours": 24,
}

# ── TikTok packages ───────────────────────────────────────────────────────────
TIKTOK_PACKAGE  = "com.ss.android.ugc.trill"
TIKTOK_ACTIVITY = "com.ss.android.ugc.aweme.splash.SplashActivity"
TIKTOK_APK_PATH = "./apks/tiktok.apk"

YOUTUBE_PACKAGE  = "com.google.android.youtube"
YOUTUBE_ACTIVITY = "com.google.android.youtube.app.honeycomb.Shell$HomeActivity"

# ── Paths ─────────────────────────────────────────────────────────────────────
VIDEO_DIR             = "./videos"
EMAIL_SERVICE_ACCOUNT = "vscode@lunar-crowbar-489503-q7.iam.gserviceaccount.com"

# ── Devices ───────────────────────────────────────────────────────────────────
DEVICES = [
    # {
    #     "name":        "vivo",
    #     "device_id":   "10CF641194002H9",
    #     "appium_port": 4723,
    #     "usb":         True,
    #     "account": {
    #         "id_tiktok": "testtiktok3365",
    #         "username":  "",
    #         "password":  "your_password",
    #         "method":    "email",
    #     }
    # },
    # {
    #     "name":        "j7pro1",
    #     "device_id":   "5200027dee59a42d",
    #     "appium_port": 4724,
    #     "usb":         True,
    #     "accounts": [
    #         {
    #             "platform":  "tiktok",
    #             "id_tiktok": "qun.hong.m4",
    #             "username":  "driscolkazuki00@outlook.com.vn",
    #             "password":  "pass",
    #             "method":    "email",
    #         },
    #         {
    #             "platform":    "facebook",
    #             "id_facebook": "Quần áo đẹp Hải Anh",
    #         }
    #     ]
    # },
    {
        "name":        "j7pro5",
        "device_id":   "52005fb54e1a15d3",
        "appium_port": 4728,
        "usb":         True,
        "proxy":       "171.246.106.71:19226:emma690:mzqzntyxnti2",
        "accounts": [
            {
                "platform":  "tiktok",
                "id_tiktok": "mt.khng.gai2",
                "username":  "samarthplana1993@outlook.com.vn",
                "password":  "Pf2HX@JHpnpv",
                "method":    "email",
            }
        ]
    },
    {
        "name":        "j7pro3",
        "device_id":   "520030c1b674a415",
        "appium_port": 4726,
        "usb":         True,
        "proxy":       "171.241.7.1:22263:isabella740:mjyymze0odgz",
        "accounts": [
            {
                "platform":  "tiktok",
                "id_tiktok": "qunh.bp.b697",
                "username":  "myhrthon89@outlook.com.vn",
                "password":  "rc^KV6uQr1Ns",
                "method":    "email",
            },
            {
                "platform":    "facebook",
                "id_facebook": "Tên Page Của Bạn",
            }
        ]
    },
    {
        "name":        "j7pro4",
        "device_id":   "52004f995bb4c4f5",
        "appium_port": 4727,
        "usb":         True,
        "proxy":       "171.241.65.143:49114:isabella740:mjyymze0odgz",
        "accounts": [
            {
                "platform":  "tiktok",
                "id_tiktok": "ruoukhongsay",
                "username":  "jaziagdovin1990@outlook.com.vn",
                "password":  "j1vNocE@d1K",
                "method":    "email",
            },
            {
                "platform":    "facebook",
                "id_facebook": "Tên Page Của Bạn",
            },
        ]
    },
    {
        "name":        "j7pro5",
        "device_id":   "52005fb54e1a15d3",
        "appium_port": 4728,
        "usb":         True,
        "proxy":       "171.241.68.212:1871:isabella740:mjyymze0odgz",
        "account": {
            "id_tiktok": "mt.khng.gai2",
            "username":  "samarthplana1993@outlook.com.vn",
            "password":  "Pf2HX@JHpnpv",
            "method":    "email",
        }
    },
    {
        "name":        "j7pro6",
        "device_id":   "5200844cb26015f5",
        "appium_port": 4729,
        "usb":         True,
        "proxy":       "171.252.44.123:49085:isabella740:mjyymze0odgz",
        "account": {
            "id_tiktok": "hong.hn.nh02",
            "username":  "bennisjenaro90@outlook.com.vn",
            "password":  "SS&g9TAra32^t",
            "method":    "email",
        }
    },
    {
        "name":        "j7pro7",
        "device_id":   "52009eafe23c158f",
        "appium_port": 4730,
        "usb":         True,
        "proxy":       "171.241.68.41:43686:isabella740:mjyymze0odgz",
        "account": {
            "id_tiktok": "minh.linh.tinh21",
            "username":  "leoniezunino@outlook.com.vn",
            "password":  "Adsup151121@",
            "method":    "email",
        }
    },
    {
        "name":        "j7pro8",
        "device_id":   "5200b3e55a9994ed",
        "appium_port": 4731,
        "usb":         True,
        "proxy":       "171.252.38.178:46074:isabella740:mjyymze0odgz",
        "account": {
            "id_tiktok": "chanh.khng.chua7104",
            "username":  "norissavose90@outlook.com.vn",
            "password":  "71wKiOGKGNZ@",
            "method":    "email",
        }
    },
    # {
    #     "name":        "j7pro9",
    #     "device_id":   "5200b40aea3c64fb",
    #     "appium_port": 4732,
    #     "usb":         True,
    #     "account": {
    #         "id_tiktok": "",
    #         "username":  "",
    #         "password":  "your_password",
    #         "method":    "email",
    #     }
    # },
    # {
    #     "name":        "j7pro10",
    #     "device_id":   "5200b6a2e83254cb",
    #     "appium_port": 4733,
    #     "usb":         True,
    #     "account": {
    #         "id_tiktok": "",
    #         "username":  "",
    #         "password":  "your_password",
    #         "method":    "email",
    #     }
    # },
    # {
    #     "name":        "j7pro11",
    #     "device_id":   "5200b87553a074cd",
    #     "appium_port": 4734,
    #     "usb":         True,
    #     "account": {
    #         "id_tiktok": "",
    #         "username":  "",
    #         "password":  "your_password",
    #         "method":    "email",
    #     }
    # },
    # {
    #     "name":        "j7pro12",
    #     "device_id":   "5200bc5d538f1517",
    #     "appium_port": 4735,
    #     "usb":         True,
    #     "account": {
    #         "id_tiktok": "",
    #         "username":  "",
    #         "password":  "your_password",
    #         "method":    "email",
    #     }
    # },
    # {
    #     "name":        "j7pro13",
    #     "device_id":   "5200becf525d15e9",
    #     "appium_port": 4736,
    #     "usb":         True,
    #     "account": {
    #         "id_tiktok": "",
    #         "username":  "",
    #         "password":  "your_password",
    #         "method":    "email",
    #     }
    # },
    # {
    #     "name":        "j7pro14",
    #     "device_id":   "5200ce71e272251f",
    #     "appium_port": 4737,
    #     "usb":         True,
    #     "account": {
    #         "id_tiktok": "",
    #         "username":  "",
    #         "password":  "your_password",
    #         "method":    "email",
    #     }
    # },
    # {
    #     "name":        "j7pro15",
    #     "device_id":   "5200d299fa4bc471",
    #     "appium_port": 4738,
    #     "usb":         True,
    #     "account": {
    #         "id_tiktok": "",
    #         "username":  "",
    #         "password":  "your_password",
    #         "method":    "email",
    #     }
    # },
    # {
    #     "name":        "j7pro16",
    #     "device_id":   "5200db41faa57437",
    #     "appium_port": 4739,
    #     "usb":         True,
    #     "account": {
    #         "id_tiktok": "",
    #         "username":  "",
    #         "password":  "your_password",
    #         "method":    "email",
    #     }
    # },
    # {
    #     "name":        "j7pro17",
    #     "device_id":   "5200e475c02dc45f",
    #     "appium_port": 4740,
    #     "usb":         True,
    #     "account": {
    #         "id_tiktok": "",
    #         "username":  "",
    #         "password":  "your_password",
    #         "method":    "email",
    #     }
    # },
    # {
    #     "name":        "j7pro18",
    #     "device_id":   "5200ecfcf481c415",
    #     "appium_port": 4741,
    #     "usb":         True,
    #     "account": {
    #         "id_tiktok": "",
    #         "username":  "",
    #         "password":  "your_password",
    #         "method":    "email",
    #     }
    # },
    # {
    #     "name":        "j7pro19",
    #     "device_id":   "5200f064eca8a4ab",
    #     "appium_port": 4742,
    #     "usb":         True,
    #     "account": {
    #         "id_tiktok": "",
    #         "username":  "",
    #         "password":  "your_password",
    #         "method":    "email",
    #     }
    # },
    # {
    #     "name":        "j7pro20",
    #     "device_id":   "5200fc88c0f1b4f7",
    #     "appium_port": 4743,
    #     "usb":         True,
    #     "account": {
    #         "id_tiktok": "",
    #         "username":  "",
    #         "password":  "your_password",
    #         "method":    "email",
    #     }
    # }
]

# ── TikTok UI IDs — hardcode default ─────────────────────────────────────────
_TIKTOK_IDS_DEFAULT = {
    # Upload flow
    "btn_create":        "com.ss.android.ugc.trill:id/myb",
    "tab_upload":        "com.ss.android.ugc.trill:id/zhl",
    "tab_upload_fallback":        "com.ss.android.ugc.trill:id/hgb",
    "video_first":       "com.ss.android.ugc.trill:id/js3",
    "btn_next_1":        "com.ss.android.ugc.trill:id/vnq",
    "btn_next_2":        "com.ss.android.ugc.trill:id/vhh",
    "btn_next_2_fallback":        "com.ss.android.ugc.trill:id/o_k",
    "btn_next_2_fallback_2":        "com.ss.android.ugc.trill:id/o6e",
    "input_caption":     "com.ss.android.ugc.trill:id/g9v",
    "input_caption_fallback":     "com.ss.android.ugc.trill:id/g89",
    "btn_post":          "com.ss.android.ugc.trill:id/rcv",
    "btn_post_fallback": "com.ss.android.ugc.trill:id/r8j",
    "share_btn":         "com.ss.android.ugc.trill:id/tya",
    "share_btn_fallback":         "com.ss.android.ugc.trill:id/tsh",
    

    # Navigation
    "tab_home":          "Đề xuất",   # ACCESSIBILITY_ID

    # Comment
    "btn_comment_icon":  "com.ss.android.ugc.trill:id/dul",
    "comment_bar":       "com.ss.android.ugc.trill:id/du5",
    "input_comment":     "com.ss.android.ugc.trill:id/dv0",
    "btn_send_comment":  "com.ss.android.ugc.trill:id/cfm",

    # Profile
    "btn_follow":        "com.ss.android.ugc.trill:id/esb",
    "text_following":    "Nhắn tin",

    # Ads
    "ads_sign":           "com.ss.android.ugc.trill:id/h3e",
    "live_sign":          "com.ss.android.ugc.trill:id/yf4",

    # Fallback tọa độ tương đối (% width, % height) cho Samsung J7 Pro 1080x1920
    # Tất cả là tọa độ trung tâm của nút — sẽ thêm jitter khi tap
    "coords": {
        "btn_create":       (0.50, 0.90),   # nút + giữa thanh tab dưới
        "tab_upload":       (0.81, 0.79),   # tab Upload góc phải màn hình chọn video
        "video_first":      (0.17, 0.26),   # video đầu tiên trong grid (cột 1, hàng 1)
        "btn_next_1":       (0.88, 0.95),   # nút Next góc phải dưới
        "btn_next_2":       (0.88, 0.95),   # nút Next editing
        "input_caption":    (0.33, 0.21),   # ô caption
        "btn_post":         (0.74, 0.88),   # nút Đăng
        "btn_comment_icon": (0.93, 0.57),   # icon comment bên phải video
        "comment_bar":      (0.42, 0.89),   # thanh comment dưới drawer
        "btn_send_comment": (0.91, 0.55),   # nút gửi comment
        "btn_follow":       (0.30, 0.55),   # nút Follow trên profile
        "tab_home":         (0.10, 0.95),   # tab Đề xuất
        "share_btn":        (0.93, 0.70),   
    }
}

# ── Config functions ──────────────────────────────────────────────────────────
def load_config() -> dict:
    if not os.path.exists(CONFIG_PATH):
        save_config(DEFAULT_CONFIG)
        return DEFAULT_CONFIG.copy()
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
    merged = DEFAULT_CONFIG.copy()
    merged.update(data)
    return merged

def save_config(data: dict):
    os.makedirs(os.path.dirname(CONFIG_PATH), exist_ok=True)
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def update_config(**kwargs) -> dict:
    config = load_config()
    config.update(kwargs)
    save_config(config)
    return config

# ── TikTok IDs functions ──────────────────────────────────────────────────────
def load_tiktok_ids() -> dict:
    """Đọc từ file nếu có, merge với default để không thiếu key mới"""
    if os.path.exists(TIKTOK_IDS_PATH):
        with open(TIKTOK_IDS_PATH, "r", encoding="utf-8") as f:
            saved = json.load(f)
        merged = _TIKTOK_IDS_DEFAULT.copy()
        merged.update(saved)
        return merged
    return _TIKTOK_IDS_DEFAULT.copy()

def save_tiktok_ids(ids: dict):
    os.makedirs(os.path.dirname(TIKTOK_IDS_PATH), exist_ok=True)
    with open(TIKTOK_IDS_PATH, "w", encoding="utf-8") as f:
        json.dump(ids, f, indent=2, ensure_ascii=False)

# ── Runtime variables — load khi import ──────────────────────────────────────
# Các module khác import TIKTOK_IDS từ đây
TIKTOK_IDS = load_tiktok_ids()