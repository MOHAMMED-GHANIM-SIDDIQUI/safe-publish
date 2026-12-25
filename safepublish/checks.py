"""Problems a visitor would see, or a stranger would enjoy finding."""

from __future__ import annotations

import hashlib
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote

SECRET = re.compile(r"EAA[A-Za-z0-9]{30,}|sk-[A-Za-z0-9\-_]{20,}|AIza[0-9A-Za-z\-_]{30,}|gh[pousr]_[A-Za-z0-9]{30,}|-----BEGIN [A-Z ]*PRIVATE KEY")
TEXT = {".html", ".js", ".css", ".json", ".svg", ".txt", ".md"}
ELSEWHERE = re.compile(r"[a-z][a-z0-9+.\-]*:|//", re.I)


def manifest(folder: Path) -> dict[str, str]:
    """Every file, with the SHA-256 hash of what is inside it."""
    return {
        p.relative_to(folder).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(folder.rglob("*")) if p.is_file()
    }


class Links(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.found: list[str] = []

    def handle_starttag(self, tag, attrs):
        self.found += [value for key, value in attrs if key in ("href", "src") and value]


def broken_links(folder: Path, page: Path, text: str) -> list[str]:
    parser = Links()
    parser.feed(text)
    broken = []
    for link in parser.found:
        target = unquote(re.split(r"[?#]", link)[0])
        if not target or ELSEWHERE.match(target):
            continue
        path = folder / target.lstrip("/") if target.startswith("/") else page.parent / target
        if path.is_dir():
            path = path / "index.html"
        if not path.exists():
            broken.append(link)
    return broken


def check(folder: Path) -> list[str]:
    """What is wrong with this site, in plain words. An empty list means it can go out."""
    problems = []
    if not (folder / "index.html").is_file():
        problems.append("index.html is missing.")
    for path in sorted(folder.rglob("*")):
        name = path.relative_to(folder).as_posix()
        if path.is_symlink():
            problems.append(f"{name} is a shortcut to somewhere else. Use the real file.")
        elif not path.is_file():
            continue
        elif path.stat().st_size == 0:
            problems.append(f"{name} is empty.")
        elif path.suffix in TEXT or path.name.startswith(".env"):
            text = path.read_text("utf-8", errors="replace")
            if SECRET.search(text):
                problems.append(f"{name} looks like it holds a key or token.")
            if path.suffix == ".html":
                problems += [f"{name} links to {link}, which is not there." for link in broken_links(folder, path, text)]
    return problems
