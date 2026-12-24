"""将仓库工作流文档同步到可单独安装的适配 Skill。"""

import argparse
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REFERENCES = ROOT / ".agents" / "skills" / "ascend-pr-adaptation" / "references"
DOCUMENTS = (
    "AGENTS.md",
    "README.md",
    "batch.md",
    "validation.md",
    "mindie-runbook.md",
    "config/global.example.md",
    "templates/task.md",
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="检查已有副本是否与仓库文档一致")
    args = parser.parse_args()

    changed = []
    for name in DOCUMENTS:
        source = (ROOT / name).read_bytes()
        target = REFERENCES / name
        if target.is_file():
            current = target.read_bytes()
            if current.replace(b"\r\n", b"\n") == source.replace(b"\r\n", b"\n"):
                continue
        changed.append(name)
        if not args.check:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(source)

    if args.check and changed:
        print("Skill 文档副本缺失或过期：" + "、".join(changed))
        return 1
    print(f"Skill 文档已同步（更新 {len(changed)} 份）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
