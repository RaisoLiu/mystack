#!/usr/bin/env python3
import argparse
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import urllib.parse
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
SKILL_NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
ALLOWED_KEYS = {"name", "description", "license"}
SKILL_ENTRIES = {"SKILL.md", "scripts", "references"}
MANIFESTS = ["plugin.json", ".claude-plugin/plugin.json", ".codex-plugin/plugin.json"]
MARKETPLACES = [".claude-plugin/marketplace.json", ".agents/plugins/marketplace.json"]
SHARED = ["name", "version", "description"]
ROUTER = "research-mode"


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


LAYOUT = load(SKILLS / "experiment-branch" / "scripts" / "layout.py", "layout")


def frontmatter(text):
    block = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not block:
        return None
    fields = {}
    for line in block.group(1).splitlines():
        key, colon, value = line.partition(":")
        value = value.strip()
        if not colon or not re.fullmatch(r"[a-z-]+", key) or not value:
            return None
        if value[0] in "\"'":
            if len(value) < 2 or value[-1] != value[0] or value[0] in value[1:-1] or "\\" in value:
                return None
            value = value[1:-1]
        fields[key] = value
    return fields


def skill_names():
    return sorted(path.name for path in SKILLS.iterdir() if path.is_dir())


def skill_problems():
    problems = []
    for name in skill_names():
        label = f"skills/{name}/SKILL.md"
        path = SKILLS / name / "SKILL.md"
        if not path.is_file():
            problems.append(f"{label} is missing")
            continue
        fields = frontmatter(path.read_text(encoding="utf-8"))
        if fields is None:
            problems.append(f"{label} has no frontmatter of single-line key: value pairs")
            continue
        if set(fields) - ALLOWED_KEYS:
            problems.append(f"{label} has frontmatter keys outside name, description, license: {sorted(set(fields) - ALLOWED_KEYS)}")
        if fields.get("name") != name:
            problems.append(f"{label} is named {fields.get('name')!r}, not its folder name")
        if not SKILL_NAME.fullmatch(name) or len(name) > 64:
            problems.append(f"skills/{name} is not lowercase words joined by hyphens, at most 64 characters")
        if not 1 <= len(fields.get("description", "")) <= 1024:
            problems.append(f"{label} needs a description of 1 to 1024 characters")
        extra = sorted(item.name for item in (SKILLS / name).iterdir() if item.name not in SKILL_ENTRIES)
        if extra:
            problems.append(f"skills/{name} holds {extra}; a skill is SKILL.md, scripts/ and references/, the files every harness installs")
    return problems


def documents():
    return [ROOT / "README.md"] + sorted(SKILLS.rglob("*.md"))


def link_problems():
    problems = []
    for document in documents():
        text = LAYOUT.prose(document.read_text(encoding="utf-8"))
        for _, target in LAYOUT.targets(text):
            if LAYOUT.REMOTE.match(target):
                continue
            clean = urllib.parse.unquote(re.split(r"[#?]", target, maxsplit=1)[0])
            if clean and not (document.parent / clean).exists():
                problems.append(f"{document.relative_to(ROOT)} points to {target}, which does not exist")
    return problems


def manifest_problems():
    problems, loaded = [], {}
    for item in MANIFESTS + MARKETPLACES:
        try:
            loaded[item] = json.loads((ROOT / item).read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            problems.append(f"{item} does not load: {error}")
    if problems:
        return problems
    first = loaded[MANIFESTS[0]]
    for item in MANIFESTS[1:]:
        for key in SHARED:
            if loaded[item].get(key) != first.get(key):
                problems.append(f"{item} and {MANIFESTS[0]} disagree on {key}")
    if loaded[".codex-plugin/plugin.json"].get("skills") != "./skills/":
        problems.append(".codex-plugin/plugin.json must set skills to ./skills/")
    for item in MARKETPLACES:
        names = [plugin.get("name") for plugin in loaded[item].get("plugins", [])]
        if names != [first.get("name")]:
            problems.append(f"{item} must list the one plugin {first.get('name')}")
    return problems


def index_problems():
    problems = []
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    router = (SKILLS / ROUTER / "SKILL.md").read_text(encoding="utf-8")
    for name in skill_names():
        if f"skills/{name}/SKILL.md" not in readme:
            problems.append(f"README.md does not link skills/{name}/SKILL.md")
        if name != ROUTER and f"../{name}/SKILL.md" not in router:
            problems.append(f"skills/{ROUTER}/SKILL.md does not link ../{name}/SKILL.md")
    return problems


def eval_cases():
    return sorted(path.parent for path in (ROOT / "evals").glob("*/case.yaml"))


def eval_problems():
    problems = []
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for case in eval_cases():
        label = f"evals/{case.name}"
        if not (case / "prompt.md").is_file():
            problems.append(f"{label} has no prompt.md")
        if not list((case / "graders").glob("*.md")):
            problems.append(f"{label} has no grader")
        script = re.search(r"^\s*scaffold_script:\s*(\S+)", (case / "case.yaml").read_text(encoding="utf-8"), re.M)
        if script and not (case / script.group(1)).is_file():
            problems.append(f"{label} names the scaffold script {script.group(1)}, which does not exist")
        if f"{label}/prompt.md" not in readme:
            problems.append(f"README.md does not link {label}/prompt.md")
    return problems


def code_problems():
    problems = []
    for path in sorted(ROOT.rglob("*.py")):
        relative = path.relative_to(ROOT)
        if relative.parts[0] in ("old", ".git") or "__pycache__" in relative.parts:
            continue
        problems += LAYOUT.python_problems(path, str(relative))
    return problems


def test_problems():
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"), top_level_dir=str(ROOT / "tests"))
    with open(os.devnull, "w") as quiet:
        result = unittest.TextTestRunner(stream=quiet, verbosity=0).run(suite)
    problems = [f"test {case.id()} failed:\n{trace}" for case, trace in result.failures + result.errors]
    return problems, result.testsRun


def command(args, cwd=None, env=None, timeout=300):
    try:
        done = subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return 1, f"timed out after {timeout} s"
    return done.returncode, (done.stdout + done.stderr).strip()


def harness_results():
    results = []
    if shutil.which("claude"):
        code, output = command(["claude", "plugin", "validate", str(ROOT / ".claude-plugin" / "plugin.json")])
        missing = [name for name in skill_names() if f"mystack:{name}" not in output]
        if "hooks: SessionStart" not in output:
            missing.append("the SessionStart hook")
        results.append(("Claude Code", code == 0 and not missing, output if code else f"not provided: {missing}"))
    if shutil.which("agy"):
        code, output = command(["agy", "plugin", "validate", str(ROOT)])
        results.append(("Antigravity", code == 0 and f"skills {len(skill_names())} " in output, output))
    if shutil.which("openscience"):
        failed = []
        for name in skill_names():
            code, output = command(["openscience", "skill", "validate", str(SKILLS / name / "SKILL.md")])
            if code:
                failed.append(f"{name}: {output}")
        results.append(("OpenScience", not failed, "\n".join(failed)))
    if shutil.which("codex"):
        with tempfile.TemporaryDirectory() as home:
            env = dict(os.environ, CODEX_HOME=home)
            steps = [
                ["codex", "plugin", "marketplace", "add", str(ROOT)],
                ["codex", "plugin", "add", "mystack@mystack"],
                ["codex", "debug", "prompt-input", "hello"],
            ]
            code, output = 0, ""
            for step in steps:
                code, output = command(step, cwd=home, env=env)
                if code:
                    break
            missing = [name for name in skill_names() if f"mystack:{name}" not in output]
            results.append(("Codex", code == 0 and not missing, output[-2000:] if code else f"skills not in the model's prompt: {missing}"))
    return results


def main():
    parser = argparse.ArgumentParser(description="Check the mystack repository: skill frontmatter, links, manifests, indexes, eval cases, code style and unit tests.")
    parser.add_argument("--harness", action="store_true", help="also ask each installed harness (claude, agy, openscience, codex) to validate the stack")
    args = parser.parse_args()
    problems = skill_problems() + link_problems() + manifest_problems() + index_problems() + eval_problems() + code_problems()
    failed, tests = test_problems()
    problems += failed
    lines = []
    if args.harness:
        for name, passed, detail in harness_results():
            lines.append(f"{'ok  ' if passed else 'FAIL'} {name} accepts the stack")
            if not passed:
                problems.append(f"{name} rejects the stack:\n{detail}")
    for problem in problems:
        print("FAIL " + problem)
    if problems:
        raise SystemExit(1)
    print(f"ok   {len(skill_names())} skills, {len(documents())} documents with resolving links, {len(MANIFESTS) + len(MARKETPLACES)} manifests in agreement, {len(eval_cases())} eval cases, {tests} unit tests")
    for line in lines:
        print(line)


if __name__ == "__main__":
    main()
