"""The installer, with stand-ins for git's network commands and for uv."""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

INSTALLER = Path(__file__).parent.parent / "install.sh"
pytestmark = pytest.mark.skipif(not shutil.which("bash"), reason="needs bash")


@pytest.fixture
def install(tmp_path):
    bin = tmp_path / "bin"
    bin.mkdir()
    log = tmp_path / "log"
    for name in ("git", "uv", "ollama"):
        tool = bin / name
        tool.write_text(f'#!/bin/sh\necho "{name} $*" >> "{log}"\necho "{name} version 1.0"\n')
        tool.chmod(0o755)

    def run(folder):
        log.write_text("")
        env = {**os.environ, "PATH": f"{bin}:{os.environ['PATH']}", "PROJECT_DIR": str(folder)}
        done = subprocess.run(["bash", INSTALLER], env=env, capture_output=True, text=True)
        return done.returncode, done.stdout + done.stderr, log.read_text()

    return run


def test_a_folder_of_something_else_is_left_alone(install, tmp_path):
    other = tmp_path / "my app"
    other.mkdir()
    (other / "pyproject.toml").write_text('[project]\nname = "my-app"\n')
    file = tmp_path / "file"
    file.write_text("text")
    for path in (other, file):
        code, said, ran = install(path)
        assert code == 1 and "is not agent-reasoning. Nothing was changed." in said
        assert "Repository ready" not in said and "uv " not in ran and "clone" not in ran
    assert [p.name for p in other.iterdir()] == ["pyproject.toml"] and file.read_text() == "text"


def test_an_existing_copy_is_updated(install, tmp_path):
    copy = tmp_path / "copy"
    copy.mkdir()
    (copy / "pyproject.toml").write_text('[project]\nname = "agent-reasoning"\n')
    code, said, ran = install(copy)
    assert code == 0 and "Could not update it" in said
    assert "pull" not in ran and "uv sync" in ran
    (copy / ".git").mkdir()
    code, said, ran = install(copy)
    assert code == 0 and "Could not update it" not in said
    assert f"git -C {copy} pull" in ran


def test_a_new_or_empty_folder_gets_a_clone(install, tmp_path):
    (tmp_path / "empty").mkdir()
    for name in ("empty", "new"):
        _, _, ran = install(tmp_path / name)
        assert f"{tmp_path / name}\n" in ran and "clone" in ran
