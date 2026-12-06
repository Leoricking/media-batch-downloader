"""Threads video downloader (v1.0). Isolated from IG/FB paths.

Requires: pip install yt-dlp yt-dlp-threads
Only public video posts currently supported; image/text-only posts are not
reported SUCCESS. The plugin binds the requested Threads post identity.
"""
from __future__ import annotations

import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from urllib.parse import urlparse

from config import DOWNLOAD_DIR
from utils.logger import get_logger

logger = get_logger("threads")
_VALID_HOSTS = {"threads.com", "www.threads.com", "threads.net", "www.threads.net"}
_ALLOWED = re.compile(r"^/(?:share/[A-Za-z0-9_-]{5,}|@[A-Za-z0-9._]+/post/[A-Za-z0-9_-]{5,})/?$", re.I)


def is_threads_url(value: str) -> bool:
    try:
        p = urlparse((value or "").strip())
        return p.scheme == "https" and (p.hostname or "").lower() in _VALID_HOSTS and bool(_ALLOWED.fullmatch(p.path))
    except (ValueError, TypeError):
        return False


def _safe_name(s: str, default: str = "Threads_Post") -> str:
    s = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "_", str(s or "")).strip(" .")
    return (s[:100].rstrip(" .") or default)


def _file_is_complete_mp4(path: Path) -> bool:
    """Check top-level MP4 boxes; reject isolated fMP4 fragments or HTML errors."""
    try:
        size = path.stat().st_size
        if size < 4096:
            return False
        atoms = set()
        with path.open("rb") as f:
            offset = 0
            while offset + 8 <= size:
                f.seek(offset)
                head = f.read(8)
                if len(head) != 8:
                    return False
                atom_size = int.from_bytes(head[:4], "big")
                atom_type = head[4:8]
                header_size = 8
                if atom_size == 1:
                    extended = f.read(8)
                    if len(extended) != 8:
                        return False
                    atom_size = int.from_bytes(extended, "big")
                    header_size = 16
                elif atom_size == 0:
                    atom_size = size - offset
                if atom_size < header_size or offset + atom_size > size:
                    return False
                atoms.add(atom_type)
                offset += atom_size
            if offset != size:
                return False
        if not {b"ftyp", b"moov", b"mdat"}.issubset(atoms):
            return False
        # Prefer actual demux integrity if ffprobe is available.
        ffprobe = shutil.which("ffprobe")
        if ffprobe:
            p = subprocess.run(
                [ffprobe, "-v", "error", "-select_streams", "v:0",
                 "-show_entries", "stream=codec_type", "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=25, check=False,
            )
            if p.returncode != 0 or b"video" not in p.stdout:
                return False
        return True
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return False


def _has_threads_extractor() -> bool:
    try:
        from yt_dlp.extractor import gen_extractor_classes
        return any(cls.__name__ == "ThreadsIE" or
                   getattr(cls, "IE_NAME", "") == "Threads" for cls in gen_extractor_classes())
    except Exception:
        return False


def download(url: str) -> tuple[str, str]:
    """Download all selected public Threads videos to app's DOWNLOAD_DIR.

    No checkpointed SUCCESS unless at least one validated MP4 exists and all
    discovered media files validate; failed attempts never publish partials.
    """
    if not is_threads_url(url):
        return "FAILED", "Threads URL 格式不支援；請使用 /share/<code> 或 /@user/post/<code>"
    try:
        import yt_dlp
    except ImportError:
        return "FAILED", "缺少 yt-dlp：python -m pip install -U yt-dlp yt-dlp-threads"
    if not _has_threads_extractor():
        return "FAILED", "缺少 Threads extractor：python -m pip install -U yt-dlp-threads"

    logger.info("Threads v1.0 public video extractor active; verify complete MP4 before SUCCESS")
    target_root = Path(DOWNLOAD_DIR) / "Threads"
    work_root = Path(DOWNLOAD_DIR).parent
    work_root.mkdir(parents=True, exist_ok=True)
    try:
        with tempfile.TemporaryDirectory(prefix="threads_", dir=str(work_root)) as temporary:
            stage = Path(temporary)
            opts = {
                "paths": {"home": str(stage)},
                "outtmpl": {"default": "%(id)s_%(playlist_index|0)s.%(ext)s"},
                "format": "best[ext=mp4]/best",
                "noplaylist": False,
                "quiet": True,
                "no_warnings": False,
                "retries": 2,
                "fragment_retries": 2,
                "socket_timeout": 20,
                "ignoreerrors": False,
                "restrictfilenames": True,
                "overwrites": False,
            }
            try:
                with yt_dlp.YoutubeDL(opts) as ydl:
                    meta = ydl.extract_info(url, download=True)
            except Exception as exc:
                detail = str(exc)
                low = detail.lower()
                if any(x in low for x in ("unsupported url", "no suitable extractor")):
                    return "FAILED", "Threads extractor 無法解析網址，請更新 yt-dlp-threads"
                if any(x in low for x in ("404", "not found", "deleted")):
                    return "MISSING", "Threads 貼文不存在或已刪除"
                if any(x in low for x in ("private", "login required", "not available to everyone")):
                    return "NO_ACCESS", "Threads 貼文需要登入或沒有觀看權限"
                if any(x in low for x in ("429", "too many", "timeout", "timed out", "403")):
                    return "RETRY", "Threads 來源暫時拒絕或逾時（未產出檔案）"
                if "no video" in low or "no media" in low:
                    return "UNAVAILABLE", "Threads 貼文沒有可下載影片（圖片貼文尚未支援）"
                logger.warning(f"Threads extractor failed: {type(exc).__name__}: {detail[:240]}")
                return "RETRY", "Threads 解析失敗，沒有通過完整性驗證"
            if not meta:
                return "UNAVAILABLE", "Threads 貼文沒有可下載影片"
            media_files = [p for p in stage.rglob("*") if p.is_file() and p.suffix.lower() in {".mp4", ".m4v", ".mkv", ".webm"}]
            if not media_files:
                return "UNAVAILABLE", "Threads 貼文未取得影片（可能是圖片或純文字貼文）"
            # This plugin supplies muxed MP4; reject unexpected streams and fragment-only results.
            if any(p.suffix.lower() != ".mp4" or not _file_is_complete_mp4(p) for p in media_files):
                logger.warning("Threads downloaded video failed standalone MP4 integrity check")
                return "RETRY", "Threads 影片檔案不完整或格式不符，未標記 SUCCESS"
            title = _safe_name(meta.get("title") if isinstance(meta, dict) else "", "Threads_Post")
            identity = _safe_name(meta.get("id") if isinstance(meta, dict) else "", "post")
            # Atomic publish within same disk; avoid replacing an existing correct download.
            target_root.mkdir(parents=True, exist_ok=True)
            folder = target_root / _safe_name(f"{title}_{identity}")
            if folder.exists():
                suffix = 2
                while (target_root / f"{folder.name}_{suffix}").exists():
                    suffix += 1
                folder = target_root / f"{folder.name}_{suffix}"
            payload = stage / "_published"
            payload.mkdir()
            for i, src in enumerate(sorted(media_files), 1):
                shutil.move(str(src), str(payload / f"{i:02d}.mp4"))
            os.replace(str(payload), str(folder))
            logger.info(f"Threads 影片下載完成: count={len(media_files)}, folder={folder.name}")
            return "SUCCESS", f"Threads 影片 {len(media_files)} 個，已驗證完整 MP4"
    except Exception as exc:
        logger.warning(f"Threads output error: {type(exc).__name__}: {str(exc)[:180]}")
        return "RETRY", "Threads 輸出或檔案驗證失敗，未標記 SUCCESS"
