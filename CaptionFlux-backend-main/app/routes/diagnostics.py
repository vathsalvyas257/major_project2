from fastapi import APIRouter
import shutil, subprocess, sys, os, logging

router = APIRouter(tags=["Diagnostics"])

@router.get("/diagnostics")
async def diagnostics():
    """Return basic diagnostics about external tool availability and environment."""
    info = {}

    # Python executable
    info["python_executable"] = sys.executable

    # yt-dlp binary
    yt_bin = shutil.which("yt-dlp")
    info["yt_dlp_binary"] = yt_bin
    info["yt_dlp_binary_version"] = None
    if yt_bin:
        try:
            p = subprocess.run([yt_bin, "--version"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            info["yt_dlp_binary_version"] = p.stdout.strip() if p.returncode == 0 else (p.stderr.strip() or None)
        except Exception as e:
            logging.exception("Error running yt-dlp --version")
            info["yt_dlp_binary_version"] = str(e)

    # yt_dlp python package
    try:
        import yt_dlp as ytdlp  # type: ignore
        info["yt_dlp_package"] = True
        info["yt_dlp_package_version"] = getattr(ytdlp, "__version__", None)
    except Exception:
        info["yt_dlp_package"] = False
        info["yt_dlp_package_version"] = None

    # ffmpeg
    ff_bin = shutil.which("ffmpeg")
    info["ffmpeg_binary"] = ff_bin
    info["ffmpeg_version"] = None
    if ff_bin:
        try:
            p = subprocess.run([ff_bin, "-version"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            # usually first line contains version
            out = p.stdout.splitlines()
            info["ffmpeg_version"] = out[0] if out else (p.stderr.strip() or None)
        except Exception as e:
            logging.exception("Error running ffmpeg -version")
            info["ffmpeg_version"] = str(e)

    # fetched directory writable check
    fetched_dir = os.path.join(os.getcwd(), "fetched")
    info["fetched_dir"] = fetched_dir
    try:
        os.makedirs(fetched_dir, exist_ok=True)
        test_path = os.path.join(fetched_dir, ".write_test")
        with open(test_path, "w") as f:
            f.write("ok")
        os.remove(test_path)
        info["fetched_writable"] = True
    except Exception as e:
        info["fetched_writable"] = False
        info["fetched_writable_error"] = str(e)

    return info
