"""Links in the documentation, and README as PyPI shows it."""

import re
import runpy
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parent.parent
PAGES = [
    ROOT / "README.md",
    ROOT / "CHANGELOG.md",
    ROOT / "benchmarks" / "SMALL_MODELS.md",
    ROOT / "tui" / "README.md",
    *sorted((ROOT / "docs").glob("*.md")),
]


def _links(text):
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    return re.findall(r"\]\(([^)\s]+)\)", text) + re.findall(r'(?:href|src|srcset)="([^"]+)"', text)


def _anchors(page):
    headings = re.findall(r"^#+ (.+)$", page.read_text(encoding="utf-8"), flags=re.M)
    return {re.sub(r"[^\w\- ]", "", h.lower()).replace(" ", "-") for h in headings}


@pytest.mark.parametrize("page", PAGES, ids=lambda p: p.name)
def test_relative_links_resolve(page):
    for link in _links(page.read_text(encoding="utf-8")):
        if re.match(r"https?:|mailto:", link):
            continue
        path, _, anchor = link.partition("#")
        target = (page.parent / path).resolve() if path else page
        assert target.exists(), f"{page.name} links to {link}"
        if anchor:
            assert anchor in _anchors(target), f"{page.name} links to {link}"


def test_pypi_readme_has_only_absolute_links(monkeypatch):
    built = {}
    monkeypatch.setitem(sys.modules, "setuptools", SimpleNamespace(setup=built.update))
    runpy.run_path(str(ROOT / "setup.py"))

    links = _links(built["long_description"])
    assert "https://github.com/jasperan/agent-reasoning/blob/main/docs/gateway.md" in links
    assert any(link.endswith("/main/assets/brand/wordmark-light.svg") for link in links)
    assert all(link.startswith(("https://", "#")) for link in links)
