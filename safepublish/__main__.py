"""Updates a folder of web pages without ever showing visitors a half-finished site.

    safe-publish check   ./site           list the problems, change nothing
    safe-publish stage   ./site ./live    check the site and seal a copy
    safe-publish go      ./live <name>    make that copy live
    safe-publish back    ./live           return to the previous release
    safe-publish status  ./live
"""

from __future__ import annotations

import sys
from pathlib import Path

from . import PublishError, back, check, current, go, history, stage


def main(args: list[str] | None = None) -> int:
    try:
        match sys.argv[1:] if args is None else args:
            case ["check", site]:
                problems = check(Path(site))
                print("\n".join(problems) or "Ready to publish.")
                return 1 if problems else 0
            case ["stage", site, live]:
                print("Sealed", stage(Path(site), Path(live)))
            case ["go", live, name]:
                go(Path(live), name)
                print("Live:", name)
            case ["back", live]:
                print("Live again:", back(Path(live)))
            case ["status", live]:
                print("Live:", current(Path(live)) or "nothing yet")
                for name in history(Path(live)):
                    print("Before:", name)
            case _:
                print(__doc__.strip())
                return 2
    except PublishError as error:
        print(f"Stopped. {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
