# douyin-publish

给本地 Codex 使用的抖音视频发布助手。默认在聊天里预览，只有明确要求存草稿或发布时才进入抖音。上传依赖支持文件选择的浏览器工具和已登录的创作者账号。脚本本身只检查文件或写入本地偏好。

## Windows PowerShell 安装

准备 Git、Python 3 和带 ffprobe 的 FFmpeg。若已有同名目录，先确认来源，避免覆盖自己改过的版本。

```powershell
$dir = "$HOME/.agents/skills/douyin-publish"
git clone https://github.com/dai-shifu/douyin-publish.git "$dir"
py -3 -X utf8 "$dir/scripts/profile.py" "账号昵称" "抖音号" --style "品牌标签、封面和旁白偏好"
```

macOS / Linux 用相同的 clone 地址和目录，首行改成 `dir="$HOME/.agents/skills/douyin-publish"`，将 `py -3` 换为 `python3`。

个人配置保存在 `~/.config/douyin-publish/profile.json`。首次运行前替换示例昵称及抖音号。后续直接编辑该文件，不要填写密码、Cookie 或令牌。

## 使用

在 Codex 里输入 `$douyin-publish 预览 D:\video\final.mp4 和 D:\video\cover.png，只审稿，不上传`。若仅需本地技术检查，可运行以下命令。

```powershell
py -3 -X utf8 "$dir/scripts/check.py" "D:\video\final.mp4" "D:\video\cover.png"
```

检查需要 PATH 中同时有 ffprobe 和 ffmpeg。支持 MP4、MOV、MKV、WebM、AVI、FLV、MPEG、TS、ASF、Ogg、MXF 等视频容器和 PNG、JPEG、WebP、BMP 封面。播放列表不受支持。脚本完整解码首个非附图视频流和所有音轨，并解码指定封面。长视频耗时会增加，单次解码超时为 30 秒和素材时长三倍中的较大值。

摘要包含 SHA-256 前 16 位、旋转后的像素尺寸、编码、时长及音轨存在情况。竖屏提醒按至少 1080×1920 像素和 9:16 显示比例计算，非方形像素会额外标注显示比例。仍需试听旁白并查看实际封面裁切。

## 更新与维护

```powershell
cd "$HOME/.agents/skills/douyin-publish"
git status --short
git pull --ff-only
py -3 -X utf8 tests/smoke.py
```

测试使用 FFmpeg 7.1+ 和 libx264 在临时目录生成素材，不登录抖音。若本地有改动，先查看 git diff，保存修改后再更新。维护时只提交通用规则和脱敏测试，不要提交个人配置、作品、登录信息和后台截图。新增源码文件时同步更新 .gitignore 白名单。
