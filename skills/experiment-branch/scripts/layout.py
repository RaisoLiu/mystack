#!/usr/bin/env python3
import argparse
import ast
import io
import re
import subprocess
import tokenize
import urllib.parse
from pathlib import Path

RASTER = {".png", ".jpg", ".jpeg", ".gif", ".webp"}
GIF_LIMIT = 5 * 1024 * 1024
ABSTRACT_LIMIT = 150
SECTIONS = ["Abstract", "Results", "Appendix"]
TEMPLATE = "# {name}\n\n## Question\n\n## Method\n\n## Results\n\n## Conclusion\n"
FENCE = re.compile(r"^(```|~~~)")
INLINE_CODE = re.compile(r"`[^`\n]*`")
MD_TARGET = re.compile(r"(!?)\[[^\]]*\]\(\s*(<[^>]*>|[^)\s]+)[^)]*\)")
HTML_SRC = re.compile(r"<(?:img|video|source)\b[^>]*?\bsrc\s*=\s*[\"']([^\"']+)[\"']", re.I)
REMOTE = re.compile(r"^(?:[a-z][a-z0-9+.-]*:|//|#)", re.I)
PLACEHOLDER = re.compile(r"\\?<\s*to be finish\s*\\?>", re.I)
CAPTION = re.compile(r"^\*\*Figure (\d+)\.\*\*", re.M)
RULE = re.compile(r"^ {0,3}(?:(?:-[ \t]*){3,}|(?:\*[ \t]*){3,}|(?:_[ \t]*){3,})$")


def fail(message):
    raise SystemExit(message)


def git(root, *args, check=True):
    done = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    if check and done.returncode != 0:
        fail(done.stderr.strip() or "git " + " ".join(args) + " failed")
    return done


def repo_root():
    done = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    if done.returncode != 0:
        fail("not inside a git repository")
    return Path(done.stdout.strip()).resolve()


def has_branch(root, name):
    return git(root, "show-ref", "--verify", "--quiet", "refs/heads/" + name, check=False).returncode == 0


def default_branch(root):
    done = git(root, "symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD", check=False)
    names = [done.stdout.strip().split("/", 1)[1]] if done.returncode == 0 and "/" in done.stdout else []
    for name in names + ["main", "master"]:
        if has_branch(root, name):
            return name
    return None


def current_branch(root):
    done = git(root, "symbolic-ref", "--quiet", "--short", "HEAD", check=False)
    return done.stdout.strip() if done.returncode == 0 else None


def prose(text):
    kept, fence = [], None
    for line in text.splitlines():
        mark = FENCE.match(line.strip())
        if mark and fence is None:
            fence = mark.group(1)
            kept.append("")
        elif mark and mark.group(1) == fence:
            fence = None
            kept.append("")
        else:
            kept.append("" if fence else INLINE_CODE.sub("", line))
    return "\n".join(kept)


def targets(text):
    found = [(bool(bang), target.strip("<>")) for bang, target in MD_TARGET.findall(text)]
    return found + [(True, target) for target in HTML_SRC.findall(text)]


def local_path(root, target):
    if REMOTE.match(target):
        return None
    clean = urllib.parse.unquote(re.split(r"[#?]", target, maxsplit=1)[0])
    return (root / clean.lstrip("/")).resolve() if clean else None


def scan(root, label, text):
    problems, shown, linked = [], set(), set()
    for is_image, target in targets(text):
        path = local_path(root, target)
        if path is None:
            continue
        if root not in path.parents:
            problems.append(f"{label} points outside the repository: {target}")
        elif not path.exists():
            problems.append(f"{label} points to {target}, which does not exist")
        else:
            linked.add(path)
            if is_image:
                shown.add(path)
    for path in sorted(shown):
        if path.suffix.lower() == ".gif" and path.stat().st_size > GIF_LIMIT:
            problems.append(f"{path.relative_to(root)} is {path.stat().st_size / 1048576:.1f} MB; a GIF is at most 5 MB")
    return problems, shown, linked


def folder_files(root, name):
    done = git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", name + "/")
    paths = [(root / item).resolve() for item in dict.fromkeys(done.stdout.split("\0")) if item]
    return [path for path in paths if path.is_file()]


def python_problems(path, label):
    source = path.read_bytes()
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError) as error:
        return [f"{label} does not parse: {error}"]
    problems = []
    for token in tokenize.tokenize(io.BytesIO(source).readline):
        if token.type == tokenize.COMMENT and not (token.start[0] == 1 and token.string.startswith("#!")):
            problems.append(f"{label}:{token.start[0]} has a comment")
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
                problems.append(f"{label}:{first.lineno} has a docstring")
    return problems


def finish(problems, summary):
    for problem in problems:
        print("FAIL " + problem)
    if problems:
        raise SystemExit(1)
    print("ok   " + summary)


def new(args):
    root = repo_root()
    name = args.name
    if "/" in name or name.startswith((".", "-")) or git(root, "check-ref-format", "--branch", name, check=False).returncode != 0:
        fail(f"{name!r} is not a usable name: it must be one path segment and a valid branch name")
    base = args.base or default_branch(root) or "HEAD"
    resolved = git(root, "rev-parse", "--verify", "--quiet", base + "^{commit}", check=False)
    if resolved.returncode != 0:
        fail(f"base {base} is not a commit")
    if has_branch(root, name):
        fail(f"branch {name} already exists")
    for item in (name, name + ".md"):
        if (root / item).exists() or git(root, "cat-file", "-e", f"{base}:{item}", check=False).returncode == 0:
            fail(f"{item} already exists")
    if not args.carry_changes and git(root, "status", "--porcelain", "--untracked-files=no").stdout.strip():
        fail("tracked files have uncommitted changes: commit or stash them, or pass --carry-changes to take them along")
    git(root, "checkout", "--quiet", "-b", name, base)
    (root / name).mkdir()
    (root / (name + ".md")).write_text(TEMPLATE.replace("{name}", name), encoding="utf-8")
    print(f"branch  {name} (from {base} {resolved.stdout.strip()[:7]})")
    print(f"folder  {name}/")
    print(f"report  {name}.md")


def check(args):
    root = repo_root()
    name = args.name or current_branch(root)
    if not name:
        fail("HEAD is not on a branch: pass the name of the experiment")
    report, folder = root / (name + ".md"), root / name
    if not args.name and not report.exists() and not folder.exists():
        fail(f"the current branch {name} has no experiment: pass the name of the experiment")
    missing = [f"{item} is missing" for item, present in ((name + ".md", report.is_file()), (name + "/", folder.is_dir())) if not present]
    if missing:
        finish(missing, "")
    problems, shown, _ = scan(root, name + ".md", prose(report.read_text(encoding="utf-8")))
    files = folder_files(root, name)
    images = [path for path in files if path.suffix.lower() in RASTER]
    scripts = [path for path in files if path.suffix == ".py"]
    for path in images:
        label = path.relative_to(root)
        if path not in shown:
            problems.append(f"{label} is not shown in {name}.md")
            if path.suffix.lower() == ".gif" and path.stat().st_size > GIF_LIMIT:
                problems.append(f"{label} is {path.stat().st_size / 1048576:.1f} MB; a GIF is at most 5 MB")
    for path in scripts:
        problems += python_problems(path, str(path.relative_to(root)))
    finish(problems, f"{name}: {len(images)} images shown in the report, {len(scripts)} Python files without comments or docstrings")


def split_sections(text):
    titles, parts = [], []
    for line in text.splitlines():
        if line.startswith("# "):
            titles.append(line[2:].strip())
        elif line.startswith("## "):
            parts.append([line[3:].strip(), []])
        elif parts:
            parts[-1][1].append(line)
    return titles, [(heading, "\n".join(body)) for heading, body in parts]


def results_problems(body):
    if not PLACEHOLDER.sub("", body).strip():
        return []
    blocks, problems = [[]], []
    for line in body.splitlines():
        if RULE.match(line):
            blocks.append([])
        else:
            blocks[-1].append(line)
    for number, lines in enumerate(blocks, 1):
        block = "\n".join(lines)
        captions = CAPTION.findall(block)
        if len(captions) != 1:
            problems.append(f"Results block {number} has {len(captions)} captions; a figure is one image, one caption that starts **Figure N.**, and a horizontal rule before the next figure")
        elif int(captions[0]) != number:
            problems.append(f"Results block {number} is numbered Figure {captions[0]}; figures are numbered in order from 1")
        elif not any(is_image for is_image, _ in targets(block)) and not PLACEHOLDER.search(block):
            problems.append(f"Figure {number} has no image")
    return problems


def appendix_problems(body):
    lines = [line.strip() for line in body.splitlines() if line.strip()]
    if len(lines) == 1:
        link = MD_TARGET.fullmatch(lines[0])
        if PLACEHOLDER.fullmatch(lines[0]) or (link and not link.group(1) and link.group(2).strip("<>") == "APPENDIX.md"):
            return []
    return ["the Appendix part is only a link to APPENDIX.md"]


def readme(args):
    root = repo_root()
    path = root / "README.md"
    if not path.is_file():
        fail("README.md is missing")
    raw = path.read_text(encoding="utf-8")
    text = prose(raw)
    titles, parts = split_sections(text)
    lines = [line for line in text.splitlines() if line.strip()]
    structure = []
    if not lines or not lines[0].startswith("# ") or len(titles) != 1:
        structure.append("the README starts with its one title")
    if [heading for heading, _ in parts] != SECTIONS:
        structure.append("the README has four parts in this order: title, Abstract, Results, Appendix")
    bodies = dict(parts)
    words = [word for word in PLACEHOLDER.sub(" ", bodies.get("Abstract", "")).split() if re.search(r"\w", word)]
    if len(words) > ABSTRACT_LIMIT:
        structure.append(f"the abstract has {len(words)} words; the limit is {ABSTRACT_LIMIT}")
    structure += results_problems(bodies.get("Results", ""))
    if "Appendix" in bodies:
        structure += appendix_problems(bodies["Appendix"])
    if re.search(r"\.svg\b", raw, re.I):
        structure.append("the README mentions an SVG file")
    found, shown, _ = scan(root, "README.md", text)
    problems = ["README.md: " + problem for problem in structure] + found
    reports = sorted(item for item in root.glob("*.md") if item.name not in ("README.md", "APPENDIX.md") and (root / item.stem).is_dir())
    appendix = root / "APPENDIX.md"
    listed = set()
    if appendix.is_file():
        found, _, listed = scan(root, "APPENDIX.md", prose(appendix.read_text(encoding="utf-8")))
        problems += found
    problems += [f"{item.name} is not listed in APPENDIX.md" for item in reports if item.resolve() not in listed]
    figures = len(CAPTION.findall(bodies.get("Results", "")))
    finish(problems, f"README.md: {len(words)} words in the abstract, {figures} figures, {len(shown)} images, {len(reports)} experiment reports listed in APPENDIX.md")


def main():
    parser = argparse.ArgumentParser(description="Create and check the layout of a results repository: one branch, one folder and one report per experiment, and a README built from the reports.")
    commands = parser.add_subparsers(dest="command", required=True)
    opening = commands.add_parser("new", help="create the branch, the folder and the report of an experiment")
    opening.add_argument("name", help="name shared by the branch, the folder and the report")
    opening.add_argument("--from", dest="base", metavar="REF", help="commit to branch from (default: the default branch)")
    opening.add_argument("--carry-changes", action="store_true", help="take uncommitted changes to tracked files along to the new branch")
    opening.set_defaults(run=new)
    checking = commands.add_parser("check", help="check the folder and the report of an experiment")
    checking.add_argument("name", nargs="?", help="experiment to check (default: the current branch)")
    checking.set_defaults(run=check)
    reading = commands.add_parser("readme", help="check README.md and APPENDIX.md")
    reading.set_defaults(run=readme)
    args = parser.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
