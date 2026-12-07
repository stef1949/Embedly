from __future__ import annotations

import os
import tempfile
from dataclasses import dataclass

DEFAULT_UPLOAD_LIMIT_BYTES = 18 * 1024 * 1024
DEFAULT_INSTAGRAM_EMOJI = "<:instagram:1544047809169195039>"
DEFAULT_TIKTOK_EMOJI = "<:tiktok:1544047807596597248>"
DEFAULT_TWITTER_EMOJI = "<:twitter:1544400500290486373>"


def _get_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _get_int(name: str, default: int, minimum: int = 0) -> int:
    raw = os.getenv(name)
    if raw is None:
        return default
    try:
        value = int(raw)
    except ValueError:
        return default
    return max(value, minimum)


@dataclass(frozen=True)
class BotConfig:
    discord_token: str
    rate_limit_seconds: int = 10
    global_rate_limit_per_minute: int = 30
    ytdlp_timeout_seconds: int = 120
    ffprobe_timeout_seconds: int = 15
    ffmpeg_timeout_seconds: int = 120
    upload_limit_bytes: int = DEFAULT_UPLOAD_LIMIT_BYTES
    default_emulation: bool = True
    log_level: str = "INFO"
    temp_directory: str = tempfile.gettempdir()
    use_nvidia_gpu: bool = False
    ffmpeg_headroom_ratio: float = 0.95
    media_concurrency: int = 3
    state_database_path: str = "embedly_state.sqlite3"
    instagram_emoji: str = DEFAULT_INSTAGRAM_EMOJI
    tiktok_emoji: str = DEFAULT_TIKTOK_EMOJI
    twitter_emoji: str = DEFAULT_TWITTER_EMOJI
    youtube_emoji: str = ""
    ownership_retention_days: int = 30
    source_behavior: str = "delete"



def load_config() -> BotConfig:
    token = os.getenv("DISCORD_BOT_TOKEN", "").strip()
    if not token:
        raise ValueError("No Discord token provided. Please set DISCORD_BOT_TOKEN.")

    log_level = os.getenv("LOG_LEVEL", "INFO").upper()
    if log_level not in {"CRITICAL", "ERROR", "WARNING", "INFO", "DEBUG"}:
        log_level = "INFO"

    headroom_raw = os.getenv("FFMPEG_HEADROOM_RATIO", "0.95")
    try:
        headroom = float(headroom_raw)
    except ValueError:
        headroom = 0.95
    if not (0.5 <= headroom <= 0.99):
        headroom = 0.95

    return BotConfig(
        discord_token=token,
        rate_limit_seconds=_get_int("RATE_LIMIT_SECONDS", 10, 1),
        global_rate_limit_per_minute=_get_int("GLOBAL_RATE_LIMIT", 30, 1),
        ytdlp_timeout_seconds=_get_int("YTDLP_TIMEOUT_SECONDS", 120, 10),
        ffprobe_timeout_seconds=_get_int("FFPROBE_TIMEOUT_SECONDS", 15, 1),
        ffmpeg_timeout_seconds=_get_int("FFMPEG_TIMEOUT_SECONDS", 120, 10),
        upload_limit_bytes=_get_int("UPLOAD_LIMIT_BYTES", DEFAULT_UPLOAD_LIMIT_BYTES, 1024),
        default_emulation=_get_bool("DEFAULT_EMULATION", True),
        log_level=log_level,
        temp_directory=os.getenv("TEMP_DIRECTORY", tempfile.gettempdir()),
        use_nvidia_gpu=_get_bool("USE_NVIDIA_GPU", False),
        ffmpeg_headroom_ratio=headroom,
        media_concurrency=_get_int("MEDIA_CONCURRENCY", 3, 1),
        state_database_path=os.getenv("STATE_DATABASE_PATH", "embedly_state.sqlite3"),
        instagram_emoji=os.getenv("INSTAGRAM_EMOJI", DEFAULT_INSTAGRAM_EMOJI),
        tiktok_emoji=os.getenv("TIKTOK_EMOJI", DEFAULT_TIKTOK_EMOJI),
        twitter_emoji=os.getenv("TWITTER_EMOJI", DEFAULT_TWITTER_EMOJI),
        youtube_emoji=os.getenv("YOUTUBE_EMOJI", ""),
        ownership_retention_days=_get_int("OWNERSHIP_RETENTION_DAYS", 30, 1),
        source_behavior=os.getenv("SOURCE_BEHAVIOR", "delete") if os.getenv("SOURCE_BEHAVIOR", "delete") in {"delete", "suppress", "keep"} else "delete",
    )
