#!/usr/bin/env python3
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def description(path):
    block = re.match(r"---\n(.*?)\n---\n", path.read_text(encoding="utf-8"), re.S)
    for line in block.group(1).splitlines() if block else []:
        key, _, value = line.partition(":")
        value = value.strip()
        if key == "description":
            return value[1:-1] if len(value) > 1 and value[0] in "\"'" and value[-1] == value[0] else value
    return ""


def main():
    print(f"mystack is installed. Its skills are the files {ROOT}/skills/<name>/SKILL.md. Read a skill in full before you apply it.")
    for path in sorted(ROOT.glob("skills/*/SKILL.md")):
        print(f"- mystack:{path.parent.name}: {description(path)}")


if __name__ == "__main__":
    main()
