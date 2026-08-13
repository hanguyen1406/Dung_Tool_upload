from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from core.config import load_config, save_config, load_tiktok_ids, save_tiktok_ids, _TIKTOK_IDS_DEFAULT

router = APIRouter(tags=["Settings"])


# ── Farm config ───────────────────────────────────────────────────────────────

class ConfigPayload(BaseModel):
    poll_interval:       int    | None = None
    sheet_url:           str    | None = None
    credentials_path:    str    | None = None
    video_max_age_hours: int    | None = None

@router.get("/settings")
def get_settings():
    return load_config()

@router.post("/settings")
def update_settings(payload: ConfigPayload):
    data = {k: v for k, v in payload.model_dump().items() if v is not None}
    config = load_config()
    config.update(data)
    save_config(config)
    return config


# ── TikTok IDs ────────────────────────────────────────────────────────────────

class CoordsPayload(BaseModel):
    btn_create:       list[float] | None = None
    tab_upload:       list[float] | None = None
    video_first:      list[float] | None = None
    btn_next_1:       list[float] | None = None
    btn_next_2:       list[float] | None = None
    input_caption:    list[float] | None = None
    btn_post:         list[float] | None = None
    btn_comment_icon: list[float] | None = None
    comment_bar:      list[float] | None = None
    btn_send_comment: list[float] | None = None
    btn_follow:       list[float] | None = None
    tab_home:         list[float] | None = None
    share_btn:        list[float] | None = None

class TikTokIDsPayload(BaseModel):
    # Upload flow
    btn_create:              str | None = None
    tab_upload:              str | None = None
    tab_upload_fallback:     str | None = None
    video_first:             str | None = None
    btn_next_1:              str | None = None
    btn_next_2:              str | None = None
    btn_next_2_fallback:     str | None = None
    btn_next_2_fallback_2:   str | None = None
    input_caption:           str | None = None
    input_caption_fallback:  str | None = None
    btn_post:                str | None = None
    btn_post_fallback:       str | None = None
    share_btn:               str | None = None
    share_btn_fallback:      str | None = None
    # Navigation
    tab_home:                str | None = None
    # Comment
    btn_comment_icon:        str | None = None
    comment_bar:             str | None = None
    input_comment:           str | None = None
    btn_send_comment:        str | None = None
    # Profile
    btn_follow:              str | None = None
    text_following:          str | None = None
    # Ads
    ads_sign:                str | None = None
    live_sign:               str | None = None
    # Coords
    coords:                  CoordsPayload | None = None

@router.get("/settings/tiktok-ids")
def get_tiktok_ids():
    return load_tiktok_ids()

@router.get("/settings/tiktok-ids/default")
def get_tiktok_ids_default():
    """Trả về hardcode default — dùng để reset"""
    return _TIKTOK_IDS_DEFAULT

@router.post("/settings/tiktok-ids")
def update_tiktok_ids(payload: TikTokIDsPayload):
    current = load_tiktok_ids()
    data    = payload.model_dump(exclude_none=True)

    # Xử lý coords riêng — merge nested dict thay vì overwrite
    if "coords" in data:
        new_coords = {k: v for k, v in data.pop("coords").items() if v is not None}
        current_coords = current.get("coords", {})
        current_coords.update(new_coords)
        current["coords"] = current_coords

    current.update(data)
    save_tiktok_ids(current)
    return current

@router.post("/settings/tiktok-ids/reset")
def reset_tiktok_ids():
    """Reset về hardcode default"""
    save_tiktok_ids(_TIKTOK_IDS_DEFAULT)
    return _TIKTOK_IDS_DEFAULT