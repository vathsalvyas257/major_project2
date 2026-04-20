# app/routes/fetch.py
from fastapi import APIRouter, HTTPException, Query, UploadFile, File, Form
import os, uuid, subprocess, logging, shutil, sys
from typing import Optional

router = APIRouter(prefix="/fetch", tags=["Fetch"])

FETCH_DIR = "fetched"
os.makedirs(FETCH_DIR, exist_ok=True)

@router.get("/")
async def fetch_audio(url: str = Query(..., description="YouTube or media URL")):
    """
    Downloads audio from a YouTube (or any online) source and extracts mono 16kHz WAV.
    """
    logging.info(f"fetch_audio called with url={url}")
    return await _fetch_and_convert(url=url, cookie_path=None)


@router.post("/with_cookies")
async def fetch_audio_with_cookies(url: str = Form(..., description="YouTube or media URL"), cookies: UploadFile = File(None)):
    """Fetch using an uploaded cookies file (Netscape format) to access restricted videos."""
    cookie_path = None
    try:
        if cookies is not None:
            file_id = uuid.uuid4().hex
            cookie_path = os.path.join(FETCH_DIR, f"{file_id}_cookies.txt")
            with open(cookie_path, "wb") as f:
                f.write(await cookies.read())
        return await _fetch_and_convert(url=url, cookie_path=cookie_path)
    finally:
        # cookie cleanup handled in helper, but ensure removal if something failed early
        try:
            if cookie_path and os.path.exists(cookie_path):
                os.remove(cookie_path)
        except Exception:
            pass


async def _fetch_and_convert(url: str, cookie_path: Optional[str]):
    """Internal helper to download audio (optionally using a cookies file) and convert to WAV."""
    try:
        file_id = uuid.uuid4().hex
        # Use a template for yt-dlp to allow it to choose the best extension
        temp_audio_template = os.path.join(FETCH_DIR, f"{file_id}_temp.%(ext)s")
        output_wav = os.path.join(FETCH_DIR, f"{file_id}_final.wav")

        # Step 1: Download best available audio with yt-dlp
        yt_exe = shutil.which("yt-dlp")
        
        # We prefer using the Python API for better control and error handling
        # unless user explicitly has a standalone binary they prefer.
        # But let's try the library approach first as it's more portable in venv.
        try:
            import yt_dlp
            logging.info("Using yt_dlp Python API to download audio from %s", url)
            
            ydl_opts = {
                "format": "bestaudio/best",
                "outtmpl": temp_audio_template,
                "quiet": True,
                "no_warnings": True,
                "noplaylist": True,
                "nocheckcertificate": True,
                "geo_bypass": True,
                "socket_timeout": 30,
                # Robust headers to appear more like a browser
                "http_headers": {
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
                    "Accept-Language": "en-US,en;q=0.9",
                    "Referer": "https://www.google.com/",
                },
            }
            if cookie_path:
                ydl_opts["cookiefile"] = cookie_path
                
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                # The filename yt-dlp actually used
                downloaded_file = ydl.prepare_filename(info)
                
        except Exception as e:
            msg = str(e)
            logging.error(f"yt_dlp download failed: {msg}")
            
            # If the library failed, and we have a binary, try the binary as fallback
            if yt_exe:
                logging.info(f"Retrying with yt-dlp binary...")
                # We'll force a specific extension if using binary to make it easier to find
                download_cmd = [yt_exe, "-f", "bestaudio/best", "--no-check-certificate", "-o", os.path.join(FETCH_DIR, f"{file_id}_temp.%(ext)s"), url]
                if cookie_path:
                    download_cmd.extend(["--cookies", cookie_path])
                
                dl_proc = subprocess.run(download_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                if dl_proc.returncode != 0:
                    stderr = dl_proc.stderr.decode(errors="ignore") if dl_proc.stderr else ""
                    raise HTTPException(status_code=500, detail=f"Audio download failed (binary retry): {stderr}")
                
                # Find the file created by the binary (it could have any extension)
                files = [f for f in os.listdir(FETCH_DIR) if f.startswith(f"{file_id}_temp")]
                if not files:
                    raise HTTPException(status_code=500, detail="Downloaded file not found after binary success.")
                downloaded_file = os.path.join(FETCH_DIR, files[0])
            else:
                # Re-raise original error or give helpful message
                if "403" in msg:
                    detail = "YouTube blocked the request (403 Forbidden). Try another link or check if the video is restricted."
                    raise HTTPException(status_code=500, detail=detail)
                raise HTTPException(status_code=500, detail=f"Audio download failed: {msg}")

        # Step 2: Convert to mono 16kHz WAV
        ff_exe = shutil.which("ffmpeg")
        if not ff_exe:
            if os.path.exists(downloaded_file): os.remove(downloaded_file)
            logging.error("ffmpeg not found in PATH")
            raise HTTPException(status_code=500, detail="ffmpeg is not available on the server.")

        ffmpeg_cmd = [ff_exe, "-y", "-i", downloaded_file, "-vn", "-acodec", "pcm_s16le", "-ar", "16000", "-ac", "1", output_wav]
        ff_proc = subprocess.run(ffmpeg_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        
        # Cleanup the source file immediately after conversion attempt
        if os.path.exists(downloaded_file):
            try: os.remove(downloaded_file)
            except: pass

        if ff_proc.returncode != 0:
            stderr = ff_proc.stderr.decode(errors="ignore") if ff_proc.stderr else ""
            logging.error("ffmpeg failed: %s", stderr)
            raise HTTPException(status_code=500, detail=f"Audio conversion failed: {stderr}")

        logging.info(f"Fetched audio: {output_wav}")
        return {"success": True, "audio_path": output_wav}

    finally:
        # Cleanup temporary files where possible
        try:
            if 'temp_audio' in locals() and os.path.exists(temp_audio):
                os.remove(temp_audio)
        except Exception:
            pass
        try:
            if cookie_path and os.path.exists(cookie_path):
                os.remove(cookie_path)
        except Exception:
            pass
