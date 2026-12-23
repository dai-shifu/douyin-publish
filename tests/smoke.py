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
        assert p.returncode == (0 if success else 1), (cmd, p.stdout, p.stderr)
        assert "Traceback" not in p.stderr, p.stderr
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
    assert "复核竖屏" not in result, result
    run(*ff, "-i", "cover.png", "-frames:v", "1", "cover.jpg")
    run(*check, "a.mp4", "cover.jpg")
    run(*ff, "-f", "lavfi", "-i", "color=size=1080x1920:duration=0.2",
        "-f", "lavfi", "-i", "anullsrc=d=0.2", "-c:v", "libx264",
        "-threads", "2", "-movflags", "+faststart", "portrait.mp4")
    result = run(*check, "portrait.mp4")
    assert "有音轨" in result and "复核竖屏" not in result, result
    run(*ff, "-i", "portrait.mp4", "-c", "copy", "-aspect", "1:1", "square.mp4")
    result = run(*check, "square.mp4")
    assert "显示比例1:1" in result and "复核竖屏" in result, result

    root = Path(home)
    video = (root / "portrait.mp4").read_bytes()
    offset = video.index(b"mdat") + 4
    (root / "broken.mp4").write_bytes(video[:offset] + bytes(len(video) - offset))
    run(*check, "broken.mp4", success=False)
    (root / "bad.png").write_bytes((root / "cover.png").read_bytes()[:40])
    run(*check, "a.mp4", "bad.png", success=False)
    (root / "list.mp4").write_text("ffconcat version 1.0\nfile a.mp4\nduration 0.2\n",
                                  encoding="ascii")
    run(*check, "list.mp4", success=False)
    run(*check, "a.mp4", "a.mp4", success=False)
    run(*check, "missing", success=False)
    profile = [*py, scripts / "profile.py"]
    run(*profile, "示例", "example")
    run(*profile, "其他", "other", success=False)
    assert "example" in (Path(home) / ".config/douyin-publish/profile.json").read_text(encoding="utf-8")
    print("OK")
