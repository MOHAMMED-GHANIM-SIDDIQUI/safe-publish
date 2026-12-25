<a href="https://mohammed-ghanim-siddiqui.github.io/safe-publish/"><picture><source media="(prefers-color-scheme: dark)" srcset="images/header-dark.svg"><img src="images/header-light.svg" width="100%" alt="Safe publish: nobody should see half a website"></picture></a>

Updates a website in one step, so visitors get the old site or the new one and never a mix. The live page replays a recording of the real code next to the usual way of copying files over.

**[Open the live page](https://mohammed-ghanim-siddiqui.github.io/safe-publish/)** &nbsp; [![Tests](https://github.com/MOHAMMED-GHANIM-SIDDIQUI/safe-publish/actions/workflows/tests.yml/badge.svg)](https://github.com/MOHAMMED-GHANIM-SIDDIQUI/safe-publish/actions/workflows/tests.yml)

<a href="https://mohammed-ghanim-siddiqui.github.io/safe-publish/"><picture><source media="(prefers-color-scheme: dark)" srcset="images/demo-dark.gif"><img src="images/demo.gif" width="100%" alt="Two copies of a shop are updated. One falls apart in front of its visitors while the other switches once"></picture></a>

## What visitors got

`record.py` updates two real folders on disk. After every step, a visitor opens both sites. 16 visitors, six kinds of day:

| The day | Copy the files over | Safe publish |
| --- | --- | --- |
| A normal update | 8 of 16 had a problem | **0** |
| The connection drops half way | 16 | **0** |
| A dead link in the new site | 16 | **0** |
| A key left in the code | 16 | **0** |
| A colleague published first | 14 | **0** |
| A wrong price, noticed after two visitors | 10 | **2** |

The last row is there on purpose. The tool cannot know what a door costs. It can only take you back in one step.

## How it works

```mermaid
flowchart LR
    A[Your folder] --> B{Check}
    B -- "dead link, empty file, key" --> X[Stop]
    B --> C[Seal a copy, named after its contents]
    C --> D{Did someone publish since?}
    D -- yes --> X
    D -- no --> E[Switch one shortcut]
    E --> F{Does it look right?}
    F -- no --> G[The old release returns]
    F -- yes --> H[Live]
```

The web server serves `live/current`, which is a shortcut to one sealed release. Replacing a shortcut is a single step for the operating system.

## Use it

You need Python 3.10 or later. There is nothing to install.

```bash
python3 -m safepublish check  ./site          # list the problems, change nothing
python3 -m safepublish stage  ./site ./live   # check the site and seal a copy
python3 -m safepublish go     ./live <name>   # make that copy live
python3 -m safepublish back   ./live          # return to the previous release
```

Give it a last look of your own, such as opening the site over the internet:

```python
from safepublish import go, stage

name = stage(site, live)
go(live, name, looks_right=lambda folder: opens_fine("https://example.com"))
```

If your check says no, or crashes, the old release comes straight back.

## Tests

```bash
python3 -m unittest          # 13 tests
python3 record.py --check    # the recording still matches the code
```

They cover a sealed copy that was changed, an old copy trying to replace newer work, two people publishing at once, a last look that crashes, and release names like `../../etc`.

## Where it came from

I built the publishing step for a factory's internal tools, where a half-uploaded page means people cannot work. That one also checks the files, keeps a copy, reads the result back and can return to the last version. This is a fresh, smaller version for a folder on one server.

## Limits

- Your web server must follow shortcuts (symbolic links). Most Linux servers can.
- A visitor who is loading a page at the exact moment of the switch can still get the old page with a new style sheet. Put a version in the file name, such as `style.3f9a.css`, to close that gap.
- The key check knows a few common shapes. It is a safety net, not a security audit.
- Old releases stay on the disk until you delete them.

## More from this series

I am the only engineer on a glass and solar manufacturer's AI and automation work. Their code is private, so I rebuilt the ideas that mattered most as small public projects, with AI coding agents and made-up data.

| Project | What it shows | Live |
| --- | --- | --- |
| [Glass cut planner](https://github.com/MOHAMMED-GHANIM-SIDDIQUI/glass-cut-planner) | Cut an order with less waste | [Open](https://mohammed-ghanim-siddiqui.github.io/glass-cut-planner/) |
| [Gate ledger](https://github.com/MOHAMMED-GHANIM-SIDDIQUI/gate-ledger) | Attendance on a broken network | [Open](https://mohammed-ghanim-siddiqui.github.io/gate-ledger/) |
| [WhatsApp sender guard](https://github.com/MOHAMMED-GHANIM-SIDDIQUI/whatsapp-sender-guard) | Never message anyone twice | [Open](https://mohammed-ghanim-siddiqui.github.io/whatsapp-sender-guard/) |
| [Order intake AI](https://github.com/MOHAMMED-GHANIM-SIDDIQUI/order-intake-ai) | Every value traced to its source | [Open](https://mohammed-ghanim-siddiqui.github.io/order-intake-ai/) |
| [Solar gap finder](https://github.com/MOHAMMED-GHANIM-SIDDIQUI/solar-gap-finder) | A missing reading is not zero | [Open](https://mohammed-ghanim-siddiqui.github.io/solar-gap-finder/) |
| [Resume evidence match](https://github.com/MOHAMMED-GHANIM-SIDDIQUI/resume-evidence-match) | Every score shows its proof | [Open](https://mohammed-ghanim-siddiqui.github.io/resume-evidence-match/) |
| [Lead audit desk](https://github.com/MOHAMMED-GHANIM-SIDDIQUI/lead-audit-desk) | 60,000 leads, checked in seconds | [Open](https://mohammed-ghanim-siddiqui.github.io/lead-audit-desk/) |

[Mohammed Ghanim Siddiqui](https://github.com/MOHAMMED-GHANIM-SIDDIQUI), forward deployed AI engineer. [MIT licence](LICENSE).
