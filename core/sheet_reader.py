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

class SheetReader:
    def __init__(self, credentials_path: str, sheet_url: str, poll_interval: int = 300):
        self.creds = Credentials.from_service_account_file(
            credentials_path, scopes=SCOPES
        )
        self.client = gspread.authorize(self.creds)
        self.sheet  = self.client.open_by_url(sheet_url).sheet1
        self.poll_interval = poll_interval

    def get_all_rows(self) -> list[dict]:
        """Đọc toàn bộ sheet thành list of dict"""
        return self.sheet.get_all_records()

    def get_pending_rows(self) -> list[dict]:
        """Lọc các video chưa đăng và đến giờ rồi"""
        now  = datetime.now(VN_TZ)
        rows = self.get_all_rows()
        pending = []

        for i, row in enumerate(rows, start=2):  # start=2 vì row 1 là header
            status    = str(row.get("Status", "")).strip()
            lich_dang = str(row.get("Lịch đăng", "")).strip()
            video_url = str(row.get("Link Video Driver", "")).strip()

            # Bỏ qua nếu đã đăng hoặc thiếu thông tin
            if status == "Đã Đăng":
                continue
            if not video_url:
                continue

            if not lich_dang:
                random_time = random.randint(15, 30)
                lich_dang = (now + timedelta(minutes=random_time)).strftime("%d/%m/%Y %H:%M")

                headers = self.sheet.row_values(1)
                lich_dang_col = headers.index("Lịch đăng") + 1
                self.sheet.update_cell(i, lich_dang_col, lich_dang)

                print(f"[Sheet] ⚠️ Row {i} thiếu lịch đăng, tự set lịch đăng random thành {lich_dang}")

            # Parse lịch đăng — format: "25/12/2024 08:30"
            try:
                scheduled = datetime.strptime(lich_dang, "%d/%m/%Y %H:%M")
                scheduled = VN_TZ.localize(scheduled)
            except ValueError:
                print(f"[Sheet] ⚠️ Sai format lịch đăng row {i}: {lich_dang}")
                continue

            # Đến giờ chưa? Cho phép trễ tối đa bằng thời gian poll_interval để chắc chắn không bỏ sót video nào
            diff = abs(now - scheduled).total_seconds()
            if 0 <= diff <= self.poll_interval:
                pending.append({
                    "row_index":   i,
                    "title":       row.get("Title Tiktok", ""),
                    "video_url":   video_url,
                    "id_tiktok":   row.get("ID Tiktok", ""),
                    "scheduled":   scheduled
                })

        return pending

    def mark_as_posted(self, row_index: int, tiktok_link: str = ""):
        """Cập nhật Status = Đã Đăng và Link Tiktok"""
        # Tìm cột Status và Link Tiktok
        headers = self.sheet.row_values(1)
        status_col    = headers.index("Status") + 1
        link_col      = headers.index("Link Tiktok") + 1 if "Link Tiktok" in headers else None

        self.sheet.update_cell(row_index, status_col, "Đã Đăng")
        if link_col and tiktok_link:
            self.sheet.update_cell(row_index, link_col, tiktok_link)

        print(f"[Sheet] ✅ Row {row_index} → Đã Đăng")

    def mark_as_failed(self, row_index: int, reason: str = ""):
        headers = self.sheet.row_values(1)
        status_col = headers.index("Status") + 1
        self.sheet.update_cell(row_index, status_col, f"Lỗi: {reason[:50]}")
        print(f"[Sheet] ❌ Row {row_index} → Lỗi")
