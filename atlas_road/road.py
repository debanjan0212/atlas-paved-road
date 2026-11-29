"""The paved road is the `template/` folder next to this file: one small, complete Aegis service.

`new` copies it under a new name. `check` compares a repository with it. There is no second list of versions
anywhere: the pinned actions, base images and tool versions that `check` expects are read from the template itself.
"""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

TEMPLATE = Path(__file__).parent / "template"
NAME = r"^[a-z][a-z0-9]*(-[a-z0-9]+)*$"
ABOUT = r"^[A-Za-z0-9 ,.:;'()/-]{1,200}$"  # one plain line: it is written into Python, TOML and Markdown as it is
PLACEHOLDER = re.compile(r"__(NAME|PACKAGE|PORT|ABOUT|ENV)__")

EVERY_REPOSITORY = (
    ".github/CODEOWNERS",
    ".github/dependabot.yml",
    ".github/workflows/ci.yml",
    ".github/workflows/security.yml",
    ".gitignore",
    "CHANGELOG.md",
    "CONTRIBUTING.md",
    "LICENSE",
    "Makefile",
    "README.md",
    "SECURITY.md",
    "pyproject.toml",
    "requirements.lock",
)
A_SERVICE_ALSO = (".dockerignore", ".github/workflows/publish.yml", "requirements-run.lock")
RUNBOOK = ("Before you start", "Do it", "After", "If something goes wrong")
USES = re.compile(r"^\s*(?:-\s*)?uses:\s*([^\s@#]+)(?:@(\S+))?", re.MULTILINE)
FROM = re.compile(r"^FROM\s+(?:--platform=\S+\s+)?([^\s@]+)(?:@(sha256:[0-9a-f]{64}))?", re.MULTILINE)
PACKAGE_PIN = re.compile(
    r"^([a-z0-9-]+) @ https://github\.com/debanjan0212/[a-z0-9-]+/archive/([0-9a-f]{40})\.tar\.gz$", re.MULTILINE
)
COMMIT = re.compile(r"^[0-9a-f]{40}$")


class Refused(Exception):
    """Atlas will not do this. The message says why."""


def new(name: str, port: int, about: str, into: Path) -> list[Path]:
    """Write a new service into `into`. Never writes into a folder that already has something in it."""
    if not re.match(NAME, name) or len(name) > 40:
        raise Refused(f"'{name}' is not a service name: lower-case letters, digits and single dashes, starting with a letter")
    if not 1024 <= port <= 65535:
        raise Refused(f"port {port} is not between 1024 and 65535")
    if not re.match(ABOUT, about):
        raise Refused("the one-line description may hold letters, digits, spaces and , . : ; ' ( ) / - only, 200 at most")
    if into.exists() and (not into.is_dir() or any(into.iterdir())):
        raise Refused(f"{into} already has something in it. Atlas never writes over existing files")

    package = name.replace("-", "_")
    words = {"__NAME__": name, "__PACKAGE__": package, "__PORT__": str(port), "__ABOUT__": about, "__ENV__": package.upper()}

    def fill(text: str) -> str:
        return PLACEHOLDER.sub(lambda found: words[found.group(0)], text)

    written = []
    for source in sorted(path for path in TEMPLATE.rglob("*") if path.is_file() and "__pycache__" not in path.parts):
        parts = [fill(re.sub(r"^dot_", ".", part)) for part in source.relative_to(TEMPLATE).parts]
        target = into.joinpath(*parts)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(fill(source.read_text()))
        written.append(target)
    return written


def _road(path: str) -> str:
    return TEMPLATE.joinpath(*(re.sub(r"^\.", "dot_", part) for part in path.split("/"))).read_text()


def _read(path: Path) -> str:
    return path.read_text(errors="replace") if path.is_file() else ""


def check(repo: Path) -> tuple[int, list[str]]:
    """How many things were looked at, and every place where `repo` has left the road."""
    if not (repo / "pyproject.toml").is_file():
        raise Refused(f"{repo} has no pyproject.toml. Atlas checks Python services and libraries")
    looked, off = 0, []

    def expect(ok: bool, problem: str) -> None:
        nonlocal looked
        looked += 1
        if not ok:
            off.append(problem)

    service = (repo / "Dockerfile").is_file()
    for path in EVERY_REPOSITORY + (A_SERVICE_ALSO if service else ()):
        expect((repo / path).is_file(), f"{path} is missing")

    wanted = {}
    for workflow in ("ci.yml", "security.yml", "publish.yml"):
        wanted |= dict(USES.findall(_road(f".github/workflows/{workflow}")))
    for workflow in sorted((repo / ".github/workflows").glob("*.y*ml")):
        for action, version in USES.findall(_read(workflow)):
            if action.startswith("./"):
                continue
            where = f".github/workflows/{workflow.name} uses {action}"
            expect(bool(COMMIT.match(version)), f"{where} without pinning it to a commit")
            if action in wanted and COMMIT.match(version):
                expect(version == wanted[action], f"{where}@{version[:7]}, the road has @{wanted[action][:7]}")

    if service:
        images = dict(FROM.findall(_road("Dockerfile")))
        for image, digest in FROM.findall(_read(repo / "Dockerfile")):
            expect(bool(digest), f"Dockerfile takes {image} without pinning it to a digest")
            if digest and image in images:
                expect(digest == images[image], f"Dockerfile has {image} at {digest[7:19]}, the road has {images[image][7:19]}")

    try:
        project, road = tomllib.loads(_read(repo / "pyproject.toml")), tomllib.loads(_road("pyproject.toml"))
    except tomllib.TOMLDecodeError as why:
        raise Refused(f"{repo / 'pyproject.toml'} cannot be read: {why}") from why
    expect(
        project.get("project", {}).get("requires-python") == road["project"]["requires-python"],
        f"pyproject.toml: requires-python is not {road['project']['requires-python']}",
    )
    dev, road_dev = (p.get("project", {}).get("optional-dependencies", {}).get("dev", []) for p in (project, road))
    ruff = next(line for line in road_dev if line.startswith("ruff=="))
    expect(ruff in dev, f"pyproject.toml: the dev tools do not pin {ruff}")
    for setting in ("line-length", "target-version"):
        expect(
            project.get("tool", {}).get("ruff", {}).get(setting) == road["tool"]["ruff"][setting],
            f"pyproject.toml: ruff {setting} is not {road['tool']['ruff'][setting]}",
        )
    rules = road["tool"]["ruff"]["lint"]["select"]
    have = project.get("tool", {}).get("ruff", {}).get("lint", {}).get("select", [])
    expect(set(rules) <= set(have), f"pyproject.toml: ruff does not select all of {', '.join(rules)}")

    makefile = _read(repo / "Makefile")
    for target in ("install", "lint", "test", "check", "lock") + (("run", "image") if service else ()):
        expect(bool(re.search(rf"^{target}:", makefile, re.MULTILINE)), f"Makefile has no '{target}' target")

    headings = "\n".join(line for line in _read(repo / "README.md").splitlines() if line.startswith("#"))
    for heading in RUNBOOK:
        expect(heading in headings, f"README.md has no '{heading}' heading, so it does not read as a runbook")

    pins = dict(PACKAGE_PIN.findall(_road("requirements-aegis.txt")))
    for package, commit in PACKAGE_PIN.findall(_read(repo / "requirements-aegis.txt")):
        if package in pins:
            expect(
                commit == pins[package], f"requirements-aegis.txt has {package} at {commit[:7]}, the road has {pins[package][:7]}"
            )
    return looked, off
