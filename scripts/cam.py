"""CAM preview for VLC. Original on the left, filtered on the right.

python cam.py input.mkv --start 00:20:00 --compare
python cam.py input.mkv --profile gentle --seconds 60 --output preview.mkv
Requires FFmpeg with libx264 on PATH or imageio-ffmpeg. No admin rights needed.
"""
import argparse
import shutil
import subprocess
from pathlib import Path

# Spatial / temporal luma and chroma reduction, then luma-only sharpening.
PROFILES = {
    "gentle": "hqdn3d=1.2:2:1.8:2.5,unsharp=5:5:0.18:3:3:0",
    "balanced": "hqdn3d=2:3:2.8:4,unsharp=5:5:0.28:3:3:0",
    "noisy": "hqdn3d=3:4:4:5,unsharp=5:5:0.22:3:3:0",
}


def graph(profile, compare):
    filters = PROFILES[profile]
    if compare:
        # Identical center crops at native resolution make fine edges comparable.
        return ("[0:v:0]split[a][b];[a]crop=trunc(iw/4)*2:ih[left];"
                f"[b]{filters},crop=trunc(iw/4)*2:ih[right];"
                "[left][right]hstack=inputs=2[v]")
    return f"[0:v:0]{filters}[v]"


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("video", type=Path)
    p.add_argument("--start", default="0")
    p.add_argument("--seconds", type=int, default=15)
    p.add_argument("--compare", action="store_true")
    p.add_argument("--profile", choices=PROFILES, default="balanced")
    p.add_argument("--output", type=Path, default=Path("cam-preview.mkv"))
    p.add_argument("--ffmpeg", default=shutil.which("ffmpeg"))
    p.add_argument("--vlc", default=shutil.which("vlc") or r"C:\Program Files\VideoLAN\VLC\vlc.exe")
    p.add_argument("--no-play", action="store_true")
    a = p.parse_args()
    if not a.video.is_file() or a.seconds <= 0:
        p.error("Provide an existing video and a positive duration.")
    if a.output.exists() or a.output.suffix.lower() != ".mkv":
        p.error("Choose a new .mkv output path. Existing files are protected.")
    if not a.ffmpeg:
        try:
            import imageio_ffmpeg
        except ImportError:
            p.error("Install imageio-ffmpeg or supply --ffmpeg PATH.")
        a.ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    out = a.output.resolve()
    subprocess.run([a.ffmpeg, "-nostdin", "-n", "-hide_banner", "-loglevel", "error",
                    "-abort_on", "empty_output", "-ss", a.start, "-i", str(a.video.resolve()),
                    "-ss", "0", "-t", str(a.seconds), "-filter_complex", graph(a.profile, a.compare),
                    "-map", "[v]", "-map", "0:a:0?", "-map_metadata", "-1", "-map_chapters", "-1",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-c:a", "copy",
                    str(out)], check=True)
    print(out)
    if not a.no_play:
        subprocess.Popen([a.vlc, "--no-one-instance", str(out)])


if __name__ == "__main__":
    main()
