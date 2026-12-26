<a href="https://mohammed-ghanim-siddiqui.github.io/safe-publish/"><picture><source media="(prefers-color-scheme: dark)" srcset="images/header-dark.svg"><img src="images/header-light.svg" width="100%" alt="Safe Publish. Publishes a website in one step, with rollback."></picture></a>

Publishes a website in one step, so visitors see either the old version or the new one and not a mix of both. The live page compares it with copying files over the live site, using a recording of the actual code.

**[Live demo](https://mohammed-ghanim-siddiqui.github.io/safe-publish/)** &nbsp; [![Tests](https://github.com/MOHAMMED-GHANIM-SIDDIQUI/safe-publish/actions/workflows/tests.yml/badge.svg)](https://github.com/MOHAMMED-GHANIM-SIDDIQUI/safe-publish/actions/workflows/tests.yml)

<a href="https://mohammed-ghanim-siddiqui.github.io/safe-publish/"><picture><source media="(prefers-color-scheme: dark)" srcset="images/demo-dark.gif"><img src="images/demo.gif" width="100%" alt="Two copies of a website are updated. One shows errors during the update and the other switches in one step"></picture></a>

## Results

`record.py` updates two real folders on disk, and a visitor opens both sites after every step. This is done for six scenarios with 16 visitors each:

| Scenario | Copying files | Safe Publish |
| --- | --- | --- |
| Normal update | 8 of 16 visitors had a problem | **0** |
| Connection drops halfway | 16 | **0** |
| Broken link in the new site | 16 | **0** |
| Key exposed in the code | 16 | **0** |
| Colleague published first | 14 | **0** |
| Wrong price, noticed after two visitors | 10 | **2** |

The last case cannot be detected automatically, because the tool does not know the correct price. It can only roll the site back quickly.

## How it works

```mermaid
flowchart LR
    A[Your folder] --> B{Check}
    B -- "dead link, empty file, key" --> X[Stop]
    B --> C[Create a release named by hash]
    C --> D{Published since then?}
    D -- yes --> X
    D -- no --> E[Switch the symbolic link]
    E --> F{Final check passed?}
    F -- no --> G[Restore previous release]
    F -- yes --> H[Live]
```

The web server serves `live/current`, which is a symbolic link to one release. Replacing the link is a single operation for the operating system.

## Usage

Requires Python 3.10 or later, with no other packages.

```bash
python3 -m safepublish check  ./site          # list the problems, change nothing
python3 -m safepublish stage  ./site ./live   # check the site and seal a copy
python3 -m safepublish go     ./live <name>   # make that copy live
python3 -m safepublish back   ./live          # return to the previous release
```

You can also add your own final check, for example opening the site over the internet:

```python
from safepublish import go, stage

name = stage(site, live)
go(live, name, looks_right=lambda folder: opens_fine("https://example.com"))
```

If the check fails or raises an error, the previous release is restored.

## Tests

```bash
python3 -m unittest          # 13 tests
python3 record.py --check    # the recording still matches the code
```

The tests cover a release that was modified after it was created, an old copy trying to replace newer work, two people publishing at the same time, a final check that crashes, and release names such as `../../etc`.

## Related work

I built a similar publishing step for Birkan's internal tools, where a partly uploaded page would stop people from working. This repository is a smaller, separate version for a folder on a single server.

## Limitations

- The web server has to follow symbolic links. Most Linux servers do.
- A visitor who is loading a page at the exact moment of the switch may get the old page with a new stylesheet. Using versioned file names such as `style.3f9a.css` avoids this.
- The key check covers a few common formats and is not a security audit.
- Old releases stay on disk until they are deleted.

## Other projects

I am the only engineer on the Birkan Engineering project, for a glass and solar manufacturer. The company's code is private, so I have rebuilt some of the main ideas as small public projects with sample data. They were developed with AI coding agents.

| Project | Description | Demo |
| --- | --- | --- |
| [Glass Cut Planner](https://github.com/MOHAMMED-GHANIM-SIDDIQUI/glass-cut-planner) | Cutting plans for glass orders | [Open](https://mohammed-ghanim-siddiqui.github.io/glass-cut-planner/) |
| [Gate Ledger](https://github.com/MOHAMMED-GHANIM-SIDDIQUI/gate-ledger) | Offline attendance tracking | [Open](https://mohammed-ghanim-siddiqui.github.io/gate-ledger/) |
| [WhatsApp Sender Guard](https://github.com/MOHAMMED-GHANIM-SIDDIQUI/whatsapp-sender-guard) | Prevents duplicate messages | [Open](https://mohammed-ghanim-siddiqui.github.io/whatsapp-sender-guard/) |
| [Order Intake AI](https://github.com/MOHAMMED-GHANIM-SIDDIQUI/order-intake-ai) | Order extraction with source checking | [Open](https://mohammed-ghanim-siddiqui.github.io/order-intake-ai/) |
| [Solar Gap Finder](https://github.com/MOHAMMED-GHANIM-SIDDIQUI/solar-gap-finder) | Separates plant faults from missing readings | [Open](https://mohammed-ghanim-siddiqui.github.io/solar-gap-finder/) |
| [Resume Evidence Match](https://github.com/MOHAMMED-GHANIM-SIDDIQUI/resume-evidence-match) | Resume matching with evidence | [Open](https://mohammed-ghanim-siddiqui.github.io/resume-evidence-match/) |
| [Lead Audit Desk](https://github.com/MOHAMMED-GHANIM-SIDDIQUI/lead-audit-desk) | Follow-up audit for sales leads | [Open](https://mohammed-ghanim-siddiqui.github.io/lead-audit-desk/) |

[Mohammed Ghanim Siddiqui](https://github.com/MOHAMMED-GHANIM-SIDDIQUI) | [Portfolio](https://mohammed-ghanim-siddiqui.github.io/) | [MIT licence](LICENSE)
