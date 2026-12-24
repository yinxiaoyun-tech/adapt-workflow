"""检查独立安装的适配 Skill 是否带齐引用的文档和模板。"""

import argparse
import re
from pathlib import Path


SKILL = Path(__file__).resolve().parents[1] / ".agents" / "skills" / "ascend-pr-adaptation"
LOCAL_LINK = re.compile(r"\]\(([^)\s]+)\)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="检查随包引用（默认行为）")
    parser.parse_args()

    if not (SKILL / "SKILL.md").is_file():
        parser.error("缺少技能入口 SKILL.md")
    for document in sorted(SKILL.rglob("*.md")):
        for link in LOCAL_LINK.findall(document.read_text(encoding="utf-8")):
            if link.startswith(("https://", "http://", "#")):
                continue
            target = (document.parent / link.partition("#")[0]).resolve()
            if not target.is_relative_to(SKILL) or not target.is_file():
                parser.error(f"{document.relative_to(SKILL)} 引用了包外或缺失的文件 {link}")
    print("Skill 文档引用检查通过")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
