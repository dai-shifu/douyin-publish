"""Create local preferences once, outside the installed directory."""
import argparse
import json
from pathlib import Path

parser = argparse.ArgumentParser(description="设置抖音账号和文案风格，不保存登录信息")
parser.add_argument("name")
parser.add_argument("account")
parser.add_argument("--style", default="")
args = parser.parse_args()
if not args.name.strip() or not args.account.strip():
    parser.error("请提供昵称与抖音号")
path = Path.home() / ".config" / "douyin-publish" / "profile.json"
path.parent.mkdir(parents=True, exist_ok=True)
try:
    with path.open("x", encoding="utf-8") as out:
        json.dump(vars(args), out, ensure_ascii=False, indent=2)
except FileExistsError:
    raise SystemExit(f"已保留原配置，请直接编辑 {path}")
print(f"已保存 {path}")
