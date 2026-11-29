"""A new service comes out complete and clean, and `check` names each way a repository can leave the road."""

import ast
import re
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

from atlas_road.cli import main
from atlas_road.road import TEMPLATE, Refused, check, new

LONGEST = "a" + "-bcdefghijklm" * 3  # 40 characters, the most a name may have


@pytest.fixture
def service(tmp_path) -> Path:
    new("aegis-notifier", 8090, "Sends a message when a run needs a person.", tmp_path / "aegis-notifier")
    return tmp_path / "aegis-notifier"


def swap(file: Path, old: str, new_text: str) -> None:
    text = file.read_text()
    assert old in text, f"{old!r} is not in {file.name}, so this test would change nothing"
    file.write_text(text.replace(old, new_text))


def test_a_new_service_has_every_file_under_its_own_name(service):
    files = {str(path.relative_to(service)) for path in service.rglob("*") if path.is_file()}
    assert len(files) == len([path for path in TEMPLATE.rglob("*") if path.is_file() and "__pycache__" not in path.parts])
    wanted = ".github/workflows/ci.yml .github/workflows/publish.yml .gitignore .dockerignore Dockerfile requirements.lock"
    for expected in (*wanted.split(), "aegis_notifier/app.py", "aegis_notifier/__main__.py", "tests/test_app.py"):
        assert expected in files
    assert not [name for name in files if "dot_" in name or "__PACKAGE__" in name]


def test_no_placeholder_is_left_in_any_file(service):
    for path in service.rglob("*"):
        if path.is_file():
            assert not re.search(r"__[A-Z]+__", path.read_text()), path.name
    assert 'name = "aegis-notifier"' in (service / "pyproject.toml").read_text()
    main = (service / "aegis_notifier/__main__.py").read_text()
    assert 'os.environ.get("AEGIS_NOTIFIER_LISTEN_PORT", "8090")' in main
    assert 'get("AEGIS_NOTIFIER_PORT"' not in main, (
        "Kubernetes sets that name to an address next to a Service called aegis-notifier"
    )
    assert "EXPOSE 8090" in (service / "Dockerfile").read_text()
    assert "Sends a message when a run needs a person." in (service / "README.md").read_text()


@pytest.mark.parametrize("name", ["x", "aegis-notifier", LONGEST])
def test_a_new_service_is_valid_python_and_passes_lint_whatever_the_length_of_its_name(tmp_path, name):
    into = tmp_path / name
    new(name, 8090, "A sample.", into)
    for path in into.rglob("*.py"):
        ast.parse(path.read_text())
    for command in (["check"], ["format", "--check"]):
        done = subprocess.run([sys.executable, "-m", "ruff", *command, "."], cwd=into, capture_output=True, text=True)
        assert done.returncode == 0, done.stdout + done.stderr


def test_a_new_service_is_on_the_road(service):
    looked, off = check(service)
    assert off == [] and looked > 40


@pytest.mark.parametrize(
    "name", ["Notifier", "aegis_notifier", "9lives", "a--b", "a-", "-a", "../escape", "a b", "", LONGEST + "x"]
)
def test_a_name_that_is_not_a_repository_name_is_refused(tmp_path, name):
    with pytest.raises(Refused, match="not a service name"):
        new(name, 8090, "A sample.", tmp_path / "out")
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize("port", [0, 80, 1023, 65536])
def test_a_port_outside_the_range_is_refused(tmp_path, port):
    with pytest.raises(Refused, match="not between 1024 and 65535"):
        new("aegis-notifier", port, "A sample.", tmp_path / "out")


@pytest.mark.parametrize(
    "about", ['Says "hello"', "two\nlines", "back\\slash", "a `command`", "${{ secrets.TOKEN }}", "", "x" * 201]
)
def test_a_description_that_could_break_a_file_it_is_written_into_is_refused(tmp_path, about):
    with pytest.raises(Refused, match="one-line description"):
        new("aegis-notifier", 8090, about, tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_atlas_never_writes_over_existing_files(tmp_path, service):
    before = (service / "README.md").read_text()
    with pytest.raises(Refused, match="already has something in it"):
        new("aegis-notifier", 8090, "Something else.", service)
    assert (service / "README.md").read_text() == before
    (tmp_path / "a-file").write_text("mine")
    with pytest.raises(Refused, match="already has something in it"):
        new("aegis-notifier", 8090, "A sample.", tmp_path / "a-file")
    new("aegis-notifier", 8090, "A sample.", tmp_path / "empty-is-fine")


def problems(service: Path) -> str:
    return "\n".join(check(service)[1])


def test_check_names_a_missing_file(service):
    (service / "SECURITY.md").unlink()
    (service / ".github/workflows/publish.yml").unlink()
    assert problems(service) == "SECURITY.md is missing\n.github/workflows/publish.yml is missing"


def test_check_names_an_action_that_fell_behind_and_one_that_is_not_pinned(service):
    ci = service / ".github/workflows/ci.yml"
    swap(ci, "actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1", "actions/checkout@" + "1" * 40)
    swap(ci, "aquasecurity/trivy-action@ed142fd0673e97e23eac54620cfb913e5ce36c25", "aquasecurity/trivy-action@v0.36.0")
    assert problems(service) == (
        ".github/workflows/ci.yml uses actions/checkout@1111111, the road has @3d3c42e\n"
        ".github/workflows/ci.yml uses aquasecurity/trivy-action without pinning it to a commit"
    )


def test_check_names_the_shared_workflows_when_they_fell_behind(service):
    swap(service / ".github/workflows/security.yml", "security.yml@ecfdc74", "security.yml@" + "2" * 7)
    assert "aegis-pipelines/.github/workflows/security.yml@2222222, the road has @ecfdc74" in problems(service)


def test_an_action_the_road_does_not_use_only_has_to_be_pinned(service):
    ci = service / ".github/workflows/ci.yml"
    ci.write_text(
        ci.read_text() + "      - uses: some/other-action@" + "3" * 40 + " # v1\n      - uses: ./.github/actions/local\n"
    )
    assert check(service)[1] == []


def test_check_names_a_base_image_that_fell_behind_and_one_with_no_digest(service):
    dockerfile = service / "Dockerfile"
    swap(dockerfile, "nonroot@sha256:72de1dda9d4c", "nonroot@sha256:000000000000")
    swap(
        dockerfile,
        "python:3.13-slim-trixie@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7",
        "python:3.13-slim-trixie",
    )
    assert problems(service) == (
        "Dockerfile takes docker.io/library/python:3.13-slim-trixie without pinning it to a digest\n"
        "Dockerfile has gcr.io/distroless/python3-debian13:nonroot at 000000000000, the road has 72de1dda9d4c"
    )


def test_check_names_tool_settings_that_differ(service):
    pyproject = service / "pyproject.toml"
    swap(pyproject, "ruff==0.17.6", "ruff==0.1.0")
    swap(pyproject, "line-length = 130", "line-length = 200")
    swap(pyproject, '"S", "BLE"]', '"BLE"]')
    swap(pyproject, 'requires-python = ">=3.11"', 'requires-python = ">=3.9"')
    assert problems(service) == (
        "pyproject.toml: requires-python is not >=3.11\n"
        "pyproject.toml: the dev tools do not pin ruff==0.17.6\n"
        "pyproject.toml: ruff line-length is not 130\n"
        "pyproject.toml: ruff does not select all of E, F, I, B, UP, S, BLE"
    )


def test_more_lint_rules_than_the_road_is_fine(service):
    swap(service / "pyproject.toml", '"S", "BLE"]', '"S", "BLE", "N"]')
    assert check(service)[1] == []


def test_check_names_a_missing_make_target_and_a_readme_that_is_not_a_runbook(service):
    swap(service / "Makefile", "\nlock:", "\nlocks:")
    swap(service / "README.md", "## If something goes wrong", "## Troubleshooting")
    assert problems(service) == (
        "Makefile has no 'lock' target\nREADME.md has no 'If something goes wrong' heading, so it does not read as a runbook"
    )


def test_check_names_a_shared_package_pinned_to_another_commit(service):
    swap(service / "requirements-aegis.txt", "d67d4bc93a25", "0" * 12)
    assert problems(service) == "requirements-aegis.txt has aegis-contracts at 0000000, the road has d67d4bc"


def test_a_library_is_not_asked_for_an_image_or_a_run_target(service):
    for path in (
        "Dockerfile",
        ".dockerignore",
        ".github/workflows/publish.yml",
        "requirements-run.lock",
        "requirements-aegis.txt",
    ):
        (service / path).unlink()
    makefile = service / "Makefile"
    makefile.write_text(re.sub(r"\n(run|image):.*\n\t.*\n", "\n", makefile.read_text()))
    looked, off = check(service)
    assert off == [] and looked < 40


def test_a_folder_that_is_not_a_python_repository_is_refused(tmp_path):
    with pytest.raises(Refused, match="no pyproject.toml"):
        check(tmp_path)


def test_the_command_writes_a_service_and_says_what_to_do_next(tmp_path, capsys):
    into = tmp_path / "svc"
    assert main(["new", "aegis-notifier", "--port", "8090", "--about", "A sample.", "--into", str(into)]) == 0
    assert "files written" in capsys.readouterr().out and (into / "Dockerfile").is_file()
    assert main(["new", "aegis-notifier", "--port", "8090", "--about", "A sample.", "--into", str(into)]) == 1
    assert "already has something in it" in capsys.readouterr().err


def test_the_command_checks_several_repositories_and_exits_1_when_any_left_the_road(tmp_path, service, capsys):
    other = tmp_path / "other-service"
    new("other-service", 8091, "A sample.", other)
    assert main(["check", str(service), str(other)]) == 0
    assert capsys.readouterr().out.count("on the road (") == 2
    (other / "LICENSE").unlink()
    assert main(["check", str(service), str(other)]) == 1
    out = capsys.readouterr().out
    assert "aegis-notifier: on the road" in out and "other-service: 1 of" in out and "  - LICENSE is missing" in out


def test_the_template_is_inside_the_package_that_gets_installed(tmp_path):
    repo = Path(__file__).parent.parent
    build = [sys.executable, "-m", "pip", "wheel", "--quiet", "--no-deps", "--no-build-isolation"]
    subprocess.run([*build, "--wheel-dir", str(tmp_path), str(repo)], check=True, capture_output=True)
    (wheel,) = tmp_path.glob("atlas_paved_road-*.whl")
    inside = set(zipfile.ZipFile(wheel).namelist())
    for path in TEMPLATE.rglob("*"):
        if path.is_file() and "__pycache__" not in path.parts:
            assert f"atlas_road/template/{path.relative_to(TEMPLATE).as_posix()}" in inside
