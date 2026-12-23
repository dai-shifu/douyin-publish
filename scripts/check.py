"""Local metadata check, no upload."""
import hashlib, json, math, shutil, subprocess, sys
from pathlib import Path

def probe(path):
    path = Path(path).resolve(strict=True)
    if not path.is_file():
        raise ValueError()
    data = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-protocol_whitelist", "file",
        "-show_entries", "stream=codec_type,codec_name,width,height:stream_side_data=rotation:stream_disposition=attached_pic:format=duration,format_name",
        "-of", "json", str(path)], timeout=25, stderr=subprocess.DEVNULL))
    streams = data["streams"]
    v = next(x for x in streams if x["codec_type"] == "video"
             and not x.get("disposition", {}).get("attached_pic"))
    with path.open("rb") as f:
        digest = hashlib.sha256()
        for chunk in iter(lambda: f.read(1048576), b""):
            digest.update(chunk)
    w, h = v["width"], v["height"]
    rotation = sum(float(x.get("rotation", 0)) for x in v.get("side_data_list", []))
    if abs(rotation) % 180 == 90:
        w, h = h, w
    return (f"{digest.hexdigest()[:16]} {w}x{h} {v['codec_name']}",
            w, h, data["format"], any(x["codec_type"] == "audio" for x in streams), v["codec_name"])

if not shutil.which("ffprobe"):
    sys.exit("未找到 ffprobe，请安装 FFmpeg 并加入 PATH")
if len(sys.argv) not in (2, 3):
    sys.exit("check.py VIDEO [COVER]")
label = "成片"
try:
    info, w, h, fmt, audio, _ = probe(sys.argv[1])
    seconds = float(fmt["duration"])
    if not math.isfinite(seconds) or seconds <= 0:
        raise ValueError()
    result = [label, info, f"{seconds:.2f}s", "有音轨" if audio else "缺音轨"]
    if w < 1080 or h < 1920 or w * 16 != h * 9:
        result.append("复核竖屏尺寸或旋转")
    if len(sys.argv) == 3:
        label = "封面"
        cover, cw, ch, cf, _, codec = probe(sys.argv[2])
        if codec not in ("png", "mjpeg", "webp", "bmp") or cf["format_name"] not in ("image2", "png_pipe", "jpeg_pipe", "webp_pipe", "bmp_pipe"):
            raise ValueError()
        result.extend([label, cover])
        if cw * h != ch * w:
            result.append("检查裁切")
    print(" ".join(result))
except FileNotFoundError:
    sys.exit(label + "文件不存在")
except subprocess.TimeoutExpired:
    sys.exit(label + "读取超时")
except (OSError, subprocess.SubprocessError, StopIteration, KeyError, ValueError):
    sys.exit(label + "未通过读取检查，请核对文件、格式及 ffprobe 环境")
