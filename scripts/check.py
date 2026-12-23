"""Local metadata and decoding checks, no upload."""
import hashlib, json, math, shutil, subprocess, sys
from fractions import Fraction
from pathlib import Path

VIDEO_FORMATS = "mov,matroska,avi,flv,mpeg,mpegts,asf,ogg,mxf"
COVER_FORMATS = "png_pipe,jpeg_pipe,webp_pipe,bmp_pipe"

def probe(path, *, cover=False):
    path = Path(path).resolve(strict=True)
    if not path.is_file():
        raise ValueError()
    # Pipe a single image so image2 cannot expand numbered file sequences.
    options = (["-protocol_whitelist", "pipe", "-format_whitelist", COVER_FORMATS]
               if cover else ["-protocol_whitelist", "file", "-format_whitelist", VIDEO_FORMATS])
    source = "pipe:0" if cover else str(path)
    with path.open("rb") as f:
        data = json.loads(subprocess.check_output([
            "ffprobe", "-v", "error", *options,
            "-show_entries", "stream=index,codec_type,codec_name,width,height,sample_aspect_ratio:stream_side_data=rotation:stream_disposition=attached_pic:format=duration",
            "-of", "json", source], stdin=f if cover else subprocess.DEVNULL,
            timeout=25, stderr=subprocess.DEVNULL))
    streams = data["streams"]
    v = next(x for x in streams if x["codec_type"] == "video"
             and not x.get("disposition", {}).get("attached_pic"))
    w, h = v["width"], v["height"]
    if w <= 0 or h <= 0:
        raise ValueError()
    seconds = 0 if cover else float(data["format"]["duration"])
    if not cover and (not math.isfinite(seconds) or seconds <= 0):
        raise ValueError()
    with path.open("rb") as f:
        subprocess.run([
            "ffmpeg", "-nostdin", "-v", "error", "-xerror", "-abort_on", "empty_output_stream",
            *options, "-err_detect", "explode", "-i", source, "-map", f"0:{v['index']}",
            *([] if cover else ["-map", "0:a?"]), "-f", "null", "-"],
            stdin=f if cover else subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            check=True, timeout=max(30, seconds * 3))
        f.seek(0)
        digest = hashlib.sha256()
        for chunk in iter(lambda: f.read(1048576), b""):
            digest.update(chunk)
    sar = v.get("sample_aspect_ratio", "1:1")
    pixel_ratio = Fraction(1) if sar in ("N/A", "0:1") else Fraction(sar.replace(":", "/"))
    if pixel_ratio <= 0:
        raise ValueError()
    ratio = Fraction(w, h) * pixel_ratio
    rotation = sum(float(x.get("rotation", 0)) for x in v.get("side_data_list", []))
    if abs(rotation) % 180 == 90:
        w, h = h, w
        ratio = 1 / ratio
    info = f"{digest.hexdigest()[:16]} {w}x{h} {v['codec_name']}"
    if pixel_ratio != 1:
        info += f" 显示比例{ratio.numerator}:{ratio.denominator}"
    return info, w, h, ratio, seconds, any(x["codec_type"] == "audio" for x in streams)

for tool in ("ffprobe", "ffmpeg"):
    if not shutil.which(tool):
        sys.exit(f"未找到 {tool}，请安装 FFmpeg 并加入 PATH")
if len(sys.argv) not in (2, 3):
    sys.exit("check.py VIDEO [COVER]")
label = "成片"
try:
    info, w, h, ratio, seconds, audio = probe(sys.argv[1])
    result = [label, info, f"{seconds:.2f}s", "有音轨" if audio else "缺音轨"]
    if w < 1080 or h < 1920 or ratio != Fraction(9, 16):
        result.append("复核竖屏尺寸或旋转")
    if len(sys.argv) == 3:
        label = "封面"
        cover, _, _, cover_ratio, _, _ = probe(sys.argv[2], cover=True)
        result.extend([label, cover])
        if cover_ratio != ratio:
            result.append("检查裁切")
    print(" ".join(result))
except FileNotFoundError:
    sys.exit(label + "文件不存在")
except subprocess.TimeoutExpired:
    sys.exit(label + "读取超时")
except (OSError, subprocess.SubprocessError, StopIteration, KeyError, ValueError, ZeroDivisionError):
    sys.exit(label + "未通过读取或解码检查，请核对文件、格式及 FFmpeg 环境")
