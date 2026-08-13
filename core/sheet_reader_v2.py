"""
sheet_reader_v2.py — Mở rộng SheetReader để hỗ trợ multi-platform.

Thay đổi so với sheet_reader.py gốc:
  - get_pending_rows() giờ nhận thêm filter platform ("tiktok" | "facebook" | "both" | None)
  - mark_as_posted() nhận thêm platform argument để ghi vào đúng cột
  - Thêm field mới: Platform, ID Facebook, Title Facebook, Link Facebook

CẤU TRÚC GOOGLE SHEET MỚI (thêm các cột):
  ┌─────────┬──────────────┬────────────────────┬────────────┬──────────────┬──────────────┬───────────┬────────────────┬───────────────┐
  │ ID Tik  │ Title Tiktok │ Link Video Driver  │ Lịch đăng  │ Platform     │ ID Facebook  │  Status   │  Link Tiktok   │ Link Facebook │
  └─────────┴──────────────┴────────────────────┴────────────┴──────────────┴──────────────┴───────────┴────────────────┴───────────────┘

  Platform: "TikTok" | "Facebook" | "Both"  (mặc định "TikTok" nếu trống)
  ID Facebook: Tên Page — phải khớp với config
"""

import gspread
from google.oauth2.service_account import Credentials
from datetime import datetime, timedelta
import pytz
import random

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]

VN_TZ = pytz.timezone("Asia/Ho_Chi_Minh")

# Mapping platform value → chuẩn hóa
PLATFORM_MAP = {
    "tiktok":   "tiktok",
    "facebook": "facebook",
    "both":     "both",
    "fb":       "facebook",
    "tt":       "tiktok",
    "":         "tiktok",   # mặc định backward compat
}


class SheetReaderV2:
    """
    Kế thừa logic từ SheetReader gốc, thêm multi-platform support.
    Backward compatible — vẫn chạy được với sheet cũ (chỉ có TikTok).
    """

    def __init__(self, credentials_path: str, sheet_url: str, poll_interval: int = 300):
        self.creds = Credentials.from_service_account_file(
            credentials_path, scopes=SCOPES
        )
        self.client        = gspread.authorize(self.creds)
        self.sheet         = self.client.open_by_url(sheet_url).sheet1
        self.poll_interval = poll_interval

    def get_all_rows(self) -> list[dict]:
        return self.sheet.get_all_records()

    def _parse_platform(self, raw: str) -> str:
        """Chuẩn hóa giá trị Platform từ sheet"""
        return PLATFORM_MAP.get(raw.strip().lower(), "tiktok")

    def get_pending_rows(self, platform_filter: str = None) -> list[dict]:
        """
        Lọc các video chưa đăng và đến giờ.

        platform_filter: None (lấy tất cả), "tiktok", "facebook", "both"
          - None → trả về tất cả platform (scheduler tự lọc)
          - "tiktok" → chỉ lấy TikTok + Both
          - "facebook" → chỉ lấy Facebook + Both

        Trả về list dict với field mới: platform, id_facebook, title_facebook
        """
        now  = datetime.now(VN_TZ)
        rows = self.get_all_rows()
        pending = []

        for i, row in enumerate(rows, start=2):
            status    = str(row.get("Status", "")).strip()
            lich_dang = str(row.get("Lịch đăng", "")).strip()
            video_url = str(row.get("Link Video Driver", "")).strip()

            if status in ("Đã Đăng", "Đã Đăng TikTok + Facebook"):
                continue
            if not video_url:
                continue

            # Parse platform — backward compat: nếu không có cột Platform thì default "tiktok"
            raw_platform = str(row.get("Platform", "")).strip()
            platform     = self._parse_platform(raw_platform)

            # Lọc theo platform_filter
            if platform_filter:
                if platform_filter == "tiktok"   and platform not in ("tiktok", "both"):
                    continue
                if platform_filter == "facebook" and platform not in ("facebook", "both"):
                    continue

            # Bỏ qua nếu platform này đã đăng rồi (partially posted)
            if platform == "both":
                if platform_filter == "tiktok"   and status == "Đã Đăng TikTok":
                    continue
                if platform_filter == "facebook" and status == "Đã Đăng Facebook":
                    continue

            # Tự set lịch đăng nếu trống (giữ nguyên logic gốc)
            if not lich_dang:
                random_time = random.randint(15, 30)
                lich_dang = (now + timedelta(minutes=random_time)).strftime("%d/%m/%Y %H:%M")
                headers   = self.sheet.row_values(1)
                col       = headers.index("Lịch đăng") + 1
                self.sheet.update_cell(i, col, lich_dang)
                print(f"[Sheet] ⚠️ Row {i} tự set lịch đăng: {lich_dang}")

            # Parse lịch đăng
            try:
                scheduled = VN_TZ.localize(
                    datetime.strptime(lich_dang, "%d/%m/%Y %H:%M")
                )
            except ValueError:
                print(f"[Sheet] ⚠️ Sai format lịch đăng row {i}: {lich_dang}")
                continue

            diff = abs(now - scheduled).total_seconds()
            if not (0 <= diff <= self.poll_interval):
                continue

            pending.append({
                "row_index":      i,
                "platform":       platform,

                # TikTok fields (backward compat)
                "id_tiktok":      row.get("ID Tiktok", ""),
                "title":          row.get("Title Tiktok", ""),
                "video_url":      video_url,
                "scheduled":      scheduled,

                # Facebook fields mới
                "id_facebook":    str(row.get("ID Facebook", "")).strip(),
                "title_facebook": str(row.get("Title Facebook",
                                              row.get("Title Tiktok", ""))).strip(),
                # Fallback: dùng Title Tiktok nếu chưa có cột Title Facebook
            })

        return pending

    def mark_as_posted(self, row_index: int, post_link: str = "",
                       platform: str = "tiktok"):
        """
        Cập nhật Status và Link sau khi đăng.
        platform: "tiktok" | "facebook" | "both"
        """
        headers = self.sheet.row_values(1)

        status_col = headers.index("Status") + 1

        # Ghi link vào đúng cột theo platform
        if platform in ("tiktok", "both"):
            if "Link Tiktok" in headers and post_link:
                tiktok_col = headers.index("Link Tiktok") + 1
                self.sheet.update_cell(row_index, tiktok_col, post_link)

        if platform in ("facebook", "both"):
            if "Link Facebook" in headers and post_link:
                fb_col = headers.index("Link Facebook") + 1
                self.sheet.update_cell(row_index, fb_col, post_link)

        # Update Status
        current_status = self.sheet.cell(row_index, status_col).value or ""
        if platform == "both":
            new_status = "Đã Đăng TikTok + Facebook"
        elif platform == "tiktok":
            # Nếu row này còn cần đăng Facebook → đánh dấu partial
            row_data = self.get_all_rows()[row_index - 2]  # -2 vì header + 0-index
            row_platform = self._parse_platform(str(row_data.get("Platform", "")))
            new_status = "Đã Đăng TikTok" if row_platform == "both" else "Đã Đăng"
        elif platform == "facebook":
            row_data = self.get_all_rows()[row_index - 2]
            row_platform = self._parse_platform(str(row_data.get("Platform", "")))
            new_status = "Đã Đăng Facebook" if row_platform == "both" else "Đã Đăng"
        else:
            new_status = "Đã Đăng"

        # Nếu đã đăng TikTok rồi giờ thêm Facebook → update thành cả 2
        if current_status == "Đã Đăng TikTok" and platform == "facebook":
            new_status = "Đã Đăng TikTok + Facebook"
        if current_status == "Đã Đăng Facebook" and platform == "tiktok":
            new_status = "Đã Đăng TikTok + Facebook"

        self.sheet.update_cell(row_index, status_col, new_status)
        print(f"[Sheet] ✅ Row {row_index} → {new_status}")

    def mark_as_failed(self, row_index: int, reason: str = "",
                       platform: str = "tiktok"):
        headers    = self.sheet.row_values(1)
        status_col = headers.index("Status") + 1
        prefix     = f"Lỗi {platform.upper()}: " if platform != "tiktok" else "Lỗi: "
        self.sheet.update_cell(row_index, status_col, f"{prefix}{reason[:50]}")
        print(f"[Sheet] ❌ Row {row_index} → Lỗi {platform}")