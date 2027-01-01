"""Make README's relative links absolute: PyPI shows it without the repository around it."""

import re
from pathlib import Path

from setuptools import setup

REPOSITORY = "jasperan/agent-reasoning"
PAGES = f"https://github.com/{REPOSITORY}/blob/main/"
FILES = f"https://raw.githubusercontent.com/{REPOSITORY}/main/"
RELATIVE = r"(?!https?:|mailto:|#)"

readme = (Path(__file__).parent / "README.md").read_text(encoding="utf-8")
readme = re.sub(rf'(src(?:set)?=")({RELATIVE}[^"]+)', rf"\1{FILES}\2", readme)
readme = re.sub(rf"(!\[[^\]]*\]\()({RELATIVE}[^)]+)", rf"\1{FILES}\2", readme)
readme = re.sub(rf'(href="|\]\()({RELATIVE}[^")]+)', rf"\1{PAGES}\2", readme)

setup(long_description=readme, long_description_content_type="text/markdown")
