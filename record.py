"""Records what visitors really get while a site is being updated, for the live page.

Two sites are updated on disk: one by copying files over it, one with safe-publish.
After every step a visitor "opens" both. Nothing on the page is acted out.

    python3 record.py          write site/data.json
    python3 record.py --check  fail if the saved file is out of date (used in CI)
"""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
from pathlib import Path

from safepublish import PublishError, back, check, current, go, manifest, stage

HERE = Path(__file__).parent
LENGTH = 16  # both sides are watched for the same time
contents: dict[str, str] = {}  # the text of each file version the page has to draw


def keep(folder: Path) -> dict[str, str]:
    """The files a visitor can get right now, by short hash."""
    files = {}
    for name, digest in manifest(folder).items():
        files[name] = digest[:8]
        if name == "index.html" or name.endswith((".css", ".svg")):
            contents[digest[:8]] = (folder / name).read_text()
    return files


class Side:
    """One of the two sites, and everybody who opened it."""

    def __init__(self, folder: Path, good: list[dict], wrong: dict[str, str]):
        self.folder, self.good, self.wrong, self.steps = folder, good, wrong, []
        self.building: list[str] = []

    def visit(self, say: str) -> None:
        files = keep(self.folder)
        if files not in self.good:
            trouble = "Mix of old and new files"
        elif problems := check(self.folder):
            trouble = "The key is public" if "key" in problems[0] else "Broken link"
        else:
            trouble = self.wrong.get(json.dumps(files, sort_keys=True))
        self.steps.append({"say": say, "files": files, "trouble": trouble, "built": list(self.building), "release": current(self.folder.parent) if self.folder.name == "current" else None})

    def wait(self, say: str) -> None:
        while len(self.steps) < LENGTH:
            self.visit(say)


def copy_over(side: Side, source: Path, stop_after: int = 99) -> None:
    """How most small sites are updated: file by file, on top of the live one."""
    for n, file in enumerate(sorted(p.name for p in source.iterdir())):
        if n == stop_after:
            return
        shutil.copyfile(source / file, side.folder / file)
        side.visit(f"Copying {file}")


def publish(side: Side, source: Path, live: Path) -> None:
    def step(what: str, detail: str) -> None:
        if what == "copy":
            side.building.append(detail)
            side.visit(f"Copying {detail} to one side")
        elif what == "seal":
            side.visit("Checked and sealed. The live site has not changed")

    try:
        name = stage(source, live, step)
        go(live, name)
        side.building = []
        side.visit("Switched. All visitors see the new site")
    except PublishError as error:
        side.visit(f"Stopped. {error}")


def scenario(kind: str) -> dict:
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        old, new, live, plain = root / "old", root / "new", root / "live", root / "plain"
        shutil.copytree(HERE / "examples/shop", old)
        shutil.copytree(HERE / "examples/shop-new", new)
        index = new / "index.html"
        if kind == "link":
            index.write_text(index.read_text().replace('href="order.html"', 'href="orders.html"'))
        if kind == "key":
            (new / "order.html").write_text((new / "order.html").read_text().replace("</body>", f"<script>const key = 'EAA{'x' * 40}'</script></body>"))
        if kind == "price":
            index.write_text(index.read_text().replace("₹12,500", "₹125"))

        good = [keep(old), keep(new)]
        wrong = {json.dumps(good[1], sort_keys=True): "Door listed at ₹125"} if kind == "price" else {}
        go(live, stage(old, live))
        shutil.copytree(old, plain)
        a, b = Side(plain, good, wrong), Side(live / "current", good, wrong)

        if kind == "price":  # the mistake is already live, and somebody notices
            go(live, stage(new, live))
            shutil.copytree(new, plain, dirs_exist_ok=True)
            for side in (a, b):
                side.visit("The new site is live, with a wrong price")
                side.visit("A customer calls about the ₹125 door")
            copy_over(a, old)
            (plain / "lamp.svg").unlink()
            back(live)
            b.visit("Rolled back. The previous site is restored")
        elif kind == "colleague":  # both started from the same old site
            mine = stage(new, live, lambda what, detail: None)
            fixed = root / "fixed"
            shutil.copytree(old, fixed)
            page = fixed / "index.html"
            page.write_text(page.read_text().replace("<body>\n", '<body>\n<p class="note">Closed this Friday</p>\n'))
            good.append(keep(fixed))
            wrong[json.dumps(good[1], sort_keys=True)] = "The Friday notice is missing"
            for side in (a, b):
                side.visit("You start work on the new site")
            shutil.copyfile(page, plain / "index.html")
            go(live, stage(fixed, live))
            for side in (a, b):
                side.visit("A colleague adds a note: closed this Friday")
            copy_over(a, new)
            try:
                go(live, mine)
            except PublishError as error:
                b.visit(f"Stopped. {error}")
        else:
            copy_over(a, new, stop_after=4 if kind == "stop" else 99)
            if kind == "stop":  # the connection drops at the same moment on both sides
                publish_until_drop(b, new, live)
            else:
                publish(b, new, live)

        a.wait({"stop": "The connection dropped. The site stays in this state until it is fixed", "price": "All files are back", "link": "Done. The Order button is broken", "key": "Done. The key is visible to visitors"}.get(kind, "Done"))
        b.wait(b.steps[-1]["say"] if b.steps[-1]["say"].startswith("Stopped") or kind == "stop" else "Done")
        return {"id": kind, "plain": a.steps[:LENGTH], "safe": b.steps[:LENGTH]}


def publish_until_drop(side: Side, source: Path, live: Path) -> None:
    class Dropped(Exception):
        pass

    def step(what: str, detail: str) -> None:
        if what == "copy":
            side.building.append(detail)
            side.visit(f"Copying {detail} to one side")
            if len(side.building) == 4:
                raise Dropped

    try:
        stage(source, live, step)
    except Dropped:
        side.visit("The connection dropped. The live site was not affected")


def build() -> str:
    runs = [scenario(k) for k in ("normal", "stop", "link", "key", "colleague", "price")]
    return json.dumps({"runs": runs, "contents": contents}, ensure_ascii=False, separators=(",", ":")) + "\n"


if __name__ == "__main__":
    target = HERE / "site/data.json"
    if "--check" in sys.argv:
        if target.read_text() != build():
            raise SystemExit("site/data.json is out of date. Run python3 record.py")
        print("site/data.json is up to date")
    else:
        text = build()
        target.write_text(text)
        for run in json.loads(text)["runs"]:
            count = lambda side: sum(bool(s["trouble"]) for s in run[side])
            print(f"{run['id']:<10} copy over: {count('plain'):>2} of {LENGTH} visitors had a problem.  safe-publish: {count('safe')}")
