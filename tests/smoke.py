"""Offline test. Requires FFmpeg 7.1+ and ffprobe on PATH."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

scripts = Path(__file__).resolve().parents[1] / "scripts"
with tempfile.TemporaryDirectory() as home:
    def run(*cmd, success=True):
        p = subprocess.run(cmd, cwd=home, capture_output=True, encoding="utf-8",
                           env=dict(os.environ, HOME=home, USERPROFILE=home))
        assert (p.returncode == 0) == success, p.stderr
        return p.stdout

    py = [sys.executable, "-X", "utf8"]
    check = [*py, scripts / "check.py"]
    ff = ["ffmpeg", "-loglevel", "error"]
    run(*ff, "-f", "lavfi", "-i", "color=size=1920x1080:duration=0.2",
        "-c:v", "libx264", "-threads", "2", "a.mp4")
    run(*ff, "-display_rotation", "90", "-i", "a.mp4", "-c", "copy", "旋转 视频.mp4")
    run(*ff, "-i", "a.mp4", "-frames:v", "1", "-threads", "1", "cover.png")
    result = run(*check, "旋转 视频.mp4", "cover.png")
    for marker in ["1080x1920", "缺音轨", "检查裁切"]:
        assert marker in result, result
    run(*check, "a.mp4", "a.mp4", success=False)
    run(*check, "missing", success=False)
    profile = [*py, scripts / "profile.py"]
    run(*profile, "示例", "example")
    run(*profile, "其他", "other", success=False)
    assert "example" in (Path(home) / ".config/douyin-publish/profile.json").read_text(encoding="utf-8")
    print("OK")
