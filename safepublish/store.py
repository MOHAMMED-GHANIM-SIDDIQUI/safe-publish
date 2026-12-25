"""Sealed releases, and one shortcut called `current` that points at the live one.

    live/
      releases/3f9a0c1b22de/        a sealed copy of the site
      releases/3f9a0c1b22de.json    its hashes, and what was live when it was made
      history.json                  what was live before
      current -> releases/3f9a0c1b22de

The web server serves live/current. Replacing a shortcut is a single step for the
operating system, so a visitor gets the old site or the new one, never a mix.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
from contextlib import contextmanager
from pathlib import Path
from typing import Callable

from .checks import check, manifest

Step = Callable[[str, str], None]
quiet: Step = lambda what, detail: None


class PublishError(Exception):
    pass


def release_name(files: dict[str, str]) -> str:
    """The same files always get the same name."""
    return hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()[:12]


def write_whole(path: Path, data: object) -> None:
    """Replaces a file in one step, so it is never found half written."""
    temp = path.with_name(path.name + ".tmp")
    with open(temp, "w") as f:
        json.dump(data, f, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(temp, path)


def current(live: Path) -> str | None:
    link = live / "current"
    return Path(os.readlink(link)).name if link.is_symlink() else None


def history(live: Path) -> list[str]:
    """What was live before, newest first."""
    path = live / "history.json"
    now = current(live)
    return [name for name in (json.loads(path.read_text()) if path.exists() else []) if name != now]


@contextmanager
def one_at_a_time(live: Path):
    lock = live / "publish.lock"
    try:
        os.close(os.open(lock, os.O_CREAT | os.O_EXCL))
    except FileExistsError:
        raise PublishError(f"Someone else is publishing right now. If nobody is, delete {lock}.") from None
    try:
        yield
    finally:
        lock.unlink()


def switch(live: Path, name: str) -> None:
    temp = live / "current.tmp"
    temp.unlink(missing_ok=True)
    temp.symlink_to(Path("releases") / name, target_is_directory=True)
    os.replace(temp, live / "current")


def read_seal(live: Path, name: str) -> dict:
    path = live / "releases" / f"{name}.json"
    if not re.fullmatch(r"[0-9a-f]{12}", name) or not path.exists():
        raise PublishError(f"There is no release called {name}.")
    return json.loads(path.read_text())


def stage(site: Path, live: Path, on_step: Step = quiet) -> str:
    """Checks a folder and seals a copy of it. Visitors notice nothing."""
    on_step("check", "")
    if problems := check(site):
        raise PublishError("\n".join(problems))
    files = manifest(site)
    name = release_name(files)
    releases = live / "releases"
    target = releases / name
    if not target.exists():
        temp = releases / f"{name}.partial"
        shutil.rmtree(temp, ignore_errors=True)
        for file in files:
            (temp / file).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(site / file, temp / file)
            on_step("copy", file)
        if manifest(temp) != files:
            raise PublishError("The copy does not match the original. Try again.")
        os.replace(temp, target)
    write_whole(releases / f"{name}.json", {"files": files, "based_on": current(live)})
    on_step("seal", name)
    return name


def go(live: Path, name: str, looks_right: Callable[[Path], bool] | None = None) -> None:
    """Makes a sealed release live.

    `looks_right` is an optional last look at the live site, such as opening it over
    the internet. If it says no, or fails, the previous release comes straight back.
    """
    with one_at_a_time(live):
        seal = read_seal(live, name)
        before = current(live)
        if before == name:
            return
        if seal["based_on"] != before:
            raise PublishError("Someone published after you staged. Stage again, on top of their version.")
        if manifest(live / "releases" / name) != seal["files"]:
            raise PublishError("The sealed copy has changed since it was checked. Stage again.")
        write_whole(live / "history.json", [n for n in [before, *history(live)] if n][:20])
        switch(live, name)
        try:
            fine = looks_right is None or looks_right(live / "current")
        except Exception:
            fine = False
        if not fine:
            if before:
                switch(live, before)
                raise PublishError("The live site did not look right. The previous release is back.")
            raise PublishError("The live site does not look right, and there is no earlier release to return to.")


def back(live: Path) -> str:
    """Returns to the release that was live before this one."""
    with one_at_a_time(live):
        earlier = history(live)
        if not earlier:
            raise PublishError("There is no earlier release.")
        name = earlier[0]
        if manifest(live / "releases" / name) != read_seal(live, name)["files"]:
            raise PublishError(f"Release {name} has been changed since it was sealed.")
        switch(live, name)
        write_whole(live / "history.json", earlier[1:])
        return name
