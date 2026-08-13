"""
config_facebook.py — Thêm vào config.py hiện có của TikTok.

CÁCH SỬ DỤNG:
  Thêm nội dung file này vào cuối config.py hiện tại,
  HOẶC import riêng: from core.config_facebook import FACEBOOK_IDS, FACEBOOK_DEVICES
"""

# ── Facebook App ───────────────────────────────────────────────────────────────
FACEBOOK_PACKAGE  = "com.facebook.katana"
FACEBOOK_ACTIVITY = "com.facebook.katana.MainActivity"

# ── Facebook UI Selectors ──────────────────────────────────────────────────────
# ⚠️ QUAN TRỌNG: Verify tất cả ID/XPath bằng Appium Inspector trước khi chạy.
# Resource-ID thay đổi theo version Facebook App — fallback XPath luôn ổn định hơn.

FACEBOOK_IDS = {
    # ── Navigation ──
    # Nút hamburger menu (≡) góc trên phải
    "btn_menu":         "Menu, tab 5 of 5",   # ACCESSIBILITY_ID
    "switch_page":      "Open profile switcher",  # ACCESSIBILITY_ID

    # Search bar / composer area trên newsfeed
    "composer_bar":     "Make a post on Facebook",  # ACCESSIBILITY_ID

    # ── Post Composer ──
    # Nút "Ảnh/Video" trong composer
    "btn_photo_video":  "Photo/video",  # ACCESSIBILITY_ID
    # Nút tạo bài viết
    "create_btn":       "Create, Double tap to create a new post, story, or reel", # ACCESSIBILITY_ID
    "sellect_reel":     "Reel",
    # Nút "Reels" shortcut
    "btn_reels":        "Reels", # ACCESSIBILITY_ID
    "create_reels":     "Create reel",
    # Nút "Câu chuyện" (Story)
    "btn_story":        "com.facebook.katana:id/story_button",

    # ── Media Picker ──
    # Grid ảnh/video trong picker
    "media_grid":       "Gallery", # ACCESSIBILITY_ID
    # Item đầu tiên trong grid
    "media_first":      "com.facebook.katana:id/media_picker_item",
    # Nút select multiple
    "select_multiple_btn": "Select multiple", # ACCESSIBILITY_ID
    # Nút xác nhận chọn ảnh/video
    "btn_done_pick":    "Next", # ACCESSIBILITY_ID
    # Nút "Next" sau chọn media
    "btn_next":         "com.facebook.katana:id/next_button",

    # ── Caption / Post Screen ──
    # EditText nhập caption
    "input_caption":    "android.widget.EditText", # CLASSNAME
    # Dropdown audience (Public / Friends)
    "audience_picker":  "com.facebook.katana:id/audience_button",
    # Nút "Đăng" / "Post" cuối cùng
    "btn_post":         "NEXT", # ACCESSIBILITY_ID

    # ── Reels specific ──
    # Nút "Tiếp theo" sau trim video
    "btn_reels_next":   "Next", # ACCESSIBILITY_ID
    # Input caption Reels
    "input_reels_caption": "com.facebook.katana:id/reels_caption_input",
    # Nút Share Reel
    "btn_reels_share":  "Share now", # ACCESSIBILITY_ID

    # ── Confirmations ──
    # Success toast / back to feed indicator
    "feed_indicator":   "com.facebook.katana:id/newsfeed_view_pager",
    "like_btn":         "Like. Double tap and hold to react.", # ACCESSIBILITY_ID
    "comment_box":      "Write a comment…", # ACCESSIBILITY_ID
    "btn_comment_icon":      "Comment", # ACCESSIBILITY_ID
    "share_btn":      "Share", # ACCESSIBILITY_ID

    "coords": {
        "switch_page":         (0.89, 0.22),   # nút + giữa thanh tab dưới
        "profile_btn":         (0.50, 0.06),
        "btn_menu":            (0.92, 0.06),
        "btn_menu_profile":    (0.92, 0.12),
        "first_video":         (0.17, 0.39),
        "input_reels_caption": (),
        "btn_reels_share":     (),
        "btn_post":            (0.90, 0.63),
        "create_page_button":  (0.50, 0.31),
        "next_page_button":    (0.26, 0.88),
        "input_category":      (0.47, 0.33),
        "first_category":      (0.50, 0.41),
        "create_page":         (0.50, 0.88),
        "next_create_page_button": (0.50, 0.82),
        "bio_input":           (0.50, 0.38),
        "website_input":       (0.50, 0.60),
        "email_input":         (0.50, 0.70),
        "next_bio_btn":        (0.50, 0.91),
        "skip_btn":            (0.93, 0.07),
        "send_comment_btn":    (0.94, 0.87),
        "share_public_btn":    (0.82, 0.47),
    }
}

# ── Thiết bị chạy Facebook ─────────────────────────────────────────────────────
# Copy từ DEVICES trong config.py, thêm trường "platform" và "facebook_pages"
#
# Cấu trúc mới hỗ trợ multi-platform:
# - Một device có thể chạy TikTok hoặc Facebook (không nên chạy cả 2 cùng lúc)
# - "platform": "tiktok" | "facebook" | "both"  (mặc định "tiktok" nếu không có)

# ── Thêm vào DEFAULT_CONFIG ────────────────────────────────────────────────────
# Paste vào DEFAULT_CONFIG trong config.py:
FACEBOOK_DEFAULT_CONFIG_ADDITIONS = {
    "facebook_sheet_url":    "",            # URL sheet riêng cho Facebook (hoặc dùng chung)
    "facebook_poll_interval": 60,           # Giây
    "facebook_audience":     "public",      # public | friends | only_me
}