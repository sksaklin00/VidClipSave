import ipaddress
import base64
import os
import socket
import time
from urllib.parse import urlparse
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from pydantic import BaseModel


ROOT = os.path.dirname(os.path.abspath(__file__))
MEDIA_EXTENSIONS = (".mp4", ".webm", ".mov", ".m4v", ".mp3", ".m4a")
PLATFORM_HOSTS = ("youtube.com", "youtu.be", "instagram.com", "facebook.com", "fb.watch")
DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)

app = FastAPI()


class PrepareRequest(BaseModel):
    url: str
    quality: str = "best"


def ytdlp_available():
    try:
        import yt_dlp  # noqa: F401
        return True
    except Exception:
        return False


def is_safe_public_url(raw_url):
    try:
        parsed = urlparse(raw_url)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            return False, "Please paste a valid http or https URL."

        host = parsed.hostname
        if not host:
            return False, "URL host is missing."

        for entry in socket.getaddrinfo(host, None):
            ip = ipaddress.ip_address(entry[4][0])
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast:
                return False, "Local or private network URLs are blocked."
        return True, ""
    except Exception:
        return False, "This URL could not be checked safely."


def classify_url(raw_url):
    parsed = urlparse(raw_url)
    host = (parsed.hostname or "").lower()
    path = parsed.path.lower()

    if path.endswith(MEDIA_EXTENSIONS):
        return "direct"
    if any(host == item or host.endswith("." + item) for item in PLATFORM_HOSTS):
        return "platform"
    return "unknown"


def content_type_for(path):
    lower = path.lower()
    if lower.endswith((".mp4", ".m4v")):
        return "video/mp4"
    if lower.endswith(".webm"):
        return "video/webm"
    if lower.endswith(".mov"):
        return "video/quicktime"
    if lower.endswith(".mp3"):
        return "audio/mpeg"
    if lower.endswith(".m4a"):
        return "audio/mp4"
    return "application/octet-stream"


def safe_filename(raw_url, fallback="clipsave-download"):
    name = os.path.basename(urlparse(raw_url).path) or fallback
    return name.replace('"', "").replace("\\", "-").replace("/", "-")


def format_for_quality(quality):
    upper = quality.upper()
    if "AUDIO" in upper or "MP3" in upper:
        return "bestaudio[ext=m4a]/bestaudio/best"
    if "720" in upper:
        return "best[height<=720][ext=mp4][acodec!=none]/best[height<=720][ext=mp4]/best[height<=720]/best"
    if "1080" in upper:
        return "best[height<=1080][ext=mp4][acodec!=none]/best[height<=1080][ext=mp4]/best[height<=1080]/best"
    return "best[ext=mp4][acodec!=none]/best[ext=mp4]/best"


def cookies_file_path():
    raw_cookies = os.environ.get("YTDLP_COOKIES")
    b64_cookies = os.environ.get("YTDLP_COOKIES_B64")
    if not raw_cookies and not b64_cookies:
        return None

    try:
        cookie_text = raw_cookies or base64.b64decode(b64_cookies).decode("utf-8")
        path = "/tmp/clipsave-cookies.txt"
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(cookie_text)
        return path
    except Exception:
        return None


def friendly_download_error(exc):
    text = str(exc)
    lower = text.lower()
    if "sign in to confirm" in lower or "not a bot" in lower or "cookies" in lower:
        return {
            "ok": False,
            "message": "YouTube ne server ko bot/sign-in challenge diya. Vercel par is link ke liye cookies required hain.",
            "detail": "Vercel Environment Variable me YTDLP_COOKIES_B64 add karo, phir redeploy karo. Public/small links cookies ke bina bhi chal sakte hain."
        }
    if "private" in lower or "login" in lower or "members-only" in lower:
        return {
            "ok": False,
            "message": "Ye video private/login-required lag raha hai.",
            "detail": "Sirf apne ya permission wale content ke liye cookies configured backend par try karein."
        }
    return {
        "ok": False,
        "message": "Download failed. Try a smaller public link, or configure cookies for YouTube restricted links.",
        "detail": text,
    }


@app.get("/")
def home():
    return FileResponse(os.path.join(ROOT, "index.html"))


@app.get("/{asset_name}")
def asset(asset_name: str):
    allowed = {"app.js", "styles.css", "vercel.json", "requirements.txt"}
    if asset_name not in allowed:
        raise HTTPException(status_code=404, detail="Not found")
    return FileResponse(os.path.join(ROOT, asset_name))


@app.get("/api/status")
def status():
    return {
        "ok": True,
        "backend": "connected",
        "platform": "vercel-fastapi",
        "ytdlp": ytdlp_available(),
    }


@app.post("/api/prepare")
def prepare(payload: PrepareRequest):
    raw_url = payload.url.strip()
    quality = payload.quality.strip()
    safe, reason = is_safe_public_url(raw_url)
    if not safe:
        return JSONResponse({"ok": False, "message": reason}, status_code=400)

    url_kind = classify_url(raw_url)
    has_ytdlp = ytdlp_available()
    response = {
        "ok": True,
        "kind": url_kind,
        "quality": quality,
        "downloadUrl": "/api/download?%s" % urlencode({"url": raw_url, "quality": quality}),
        "ytdlp": has_ytdlp,
    }

    if url_kind == "direct":
        response["title"] = safe_filename(raw_url, "Direct video file")
        response["message"] = "Direct media link is ready to download."
    elif url_kind == "platform" and has_ytdlp:
        response["title"] = "Platform video"
        response["message"] = "Vercel backend is ready to fetch this public/allowed link."
    elif url_kind == "platform":
        response["title"] = "Platform video"
        response["message"] = "yt-dlp dependency is missing in the Vercel deployment."
        response["needsYtdlp"] = True
    else:
        response["title"] = "Unknown link"
        response["message"] = "Use a direct media URL or a supported public platform link."
    return response


@app.get("/api/download")
def download(url: str = Query(...), quality: str = "best"):
    safe, reason = is_safe_public_url(url)
    if not safe:
        return JSONResponse({"ok": False, "message": reason}, status_code=400)

    url_kind = classify_url(url)
    if url_kind == "direct":
        return stream_direct(url)
    if url_kind == "platform":
        return download_platform(url, quality)
    return JSONResponse({"ok": False, "message": "Unsupported URL."}, status_code=422)


def stream_direct(raw_url):
    try:
        request = Request(raw_url, headers={"User-Agent": DEFAULT_USER_AGENT})
        upstream = urlopen(request, timeout=25)
        filename = safe_filename(raw_url)

        def chunks():
            while True:
                chunk = upstream.read(1024 * 128)
                if not chunk:
                    break
                yield chunk

        return StreamingResponse(
            chunks(),
            media_type=upstream.headers.get("Content-Type", content_type_for(filename)),
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )
    except (HTTPError, URLError, TimeoutError) as exc:
        return JSONResponse({"ok": False, "message": "Could not download the remote file.", "detail": str(exc)}, status_code=502)


def download_platform(raw_url, quality):
    if not ytdlp_available():
        return JSONResponse({"ok": False, "message": "yt-dlp dependency is not available in this Vercel deployment."}, status_code=422)

    from yt_dlp import YoutubeDL

    stamp = str(int(time.time()))
    output_template = f"/tmp/clipsave-{stamp}.%(ext)s"
    options = {
        "format": format_for_quality(quality),
        "outtmpl": output_template,
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "cachedir": False,
        "socket_timeout": 20,
        "http_headers": {
            "User-Agent": DEFAULT_USER_AGENT,
            "Accept-Language": "en-US,en;q=0.9",
        },
        "extractor_args": {
            "youtube": {
                "player_client": ["android", "web"]
            }
        },
    }
    cookiefile = cookies_file_path()
    if cookiefile:
        options["cookiefile"] = cookiefile

    try:
        with YoutubeDL(options) as downloader:
            downloader.download([raw_url])

        candidates = ["/tmp/" + name for name in os.listdir("/tmp") if name.startswith("clipsave-" + stamp)]
        if not candidates:
            return JSONResponse({"ok": False, "message": "Downloader finished but no file was created."}, status_code=500)

        file_path = candidates[0]
        filename = os.path.basename(file_path)

        def file_chunks():
            with open(file_path, "rb") as handle:
                while True:
                    chunk = handle.read(1024 * 128)
                    if not chunk:
                        break
                    yield chunk
            try:
                os.remove(file_path)
            except OSError:
                pass

        return StreamingResponse(
            file_chunks(),
            media_type=content_type_for(filename),
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )
    except Exception as exc:
        return JSONResponse(friendly_download_error(exc), status_code=502)
