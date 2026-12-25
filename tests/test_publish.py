import os
import tempfile
import unittest
from pathlib import Path

import safepublish as sp
from safepublish.__main__ import main


class Publishing(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.site, self.live = root / "site", root / "live"
        self.site.mkdir()
        self.write("index.html", "<a href='about.html'>About</a>")
        self.write("about.html", "<h1>About</h1>")

    def write(self, name, text):
        (self.site / name).parent.mkdir(parents=True, exist_ok=True)
        (self.site / name).write_text(text)

    def publish(self, **changes):
        for name, text in changes.items():
            self.write(f"{name}.html", text)
        release = sp.stage(self.site, self.live)
        sp.go(self.live, release)
        return release

    def shown(self, name="about.html"):
        return (self.live / "current" / name).read_text()

    def test_staging_changes_nothing_for_visitors(self):
        self.publish()
        self.write("about.html", "<h1>New</h1>")
        seen = set()
        sp.stage(self.site, self.live, on_step=lambda *_: seen.add(self.shown()))
        self.assertEqual(seen, {"<h1>About</h1>"})

    def test_same_files_give_the_same_name(self):
        self.assertEqual(sp.stage(self.site, self.live), sp.stage(self.site, self.live))

    def test_go_live_and_back_and_no_further(self):
        first = self.publish()
        second = self.publish(about="<h1>About us</h1>")
        self.assertEqual((sp.current(self.live), sp.history(self.live)), (second, [first]))
        self.assertEqual(sp.back(self.live), first)
        self.assertEqual(self.shown(), "<h1>About</h1>")
        with self.assertRaisesRegex(sp.PublishError, "no earlier release"):
            sp.back(self.live)

    def test_a_broken_link_is_refused(self):
        self.write("index.html", "<a href='prices.html'>Prices</a>")
        with self.assertRaisesRegex(sp.PublishError, "prices.html, which is not there"):
            sp.stage(self.site, self.live)

    def test_links_that_are_fine_are_left_alone(self):
        self.write("a b/index.html", "<a href='../about.html?x=1#top'>x</a>")
        self.write("index.html", "<a href='https://example.com'>1</a><a href='#top'>2</a><a href='mailto:a@b.c'>3</a><a href='a%20b/'>4</a><a href='/about.html'>5</a>")
        self.assertEqual(sp.check(self.site), [])

    def test_a_key_in_the_code_is_refused(self):
        self.write("app.js", "const t = 'EAA" + "x" * 40 + "'")
        with self.assertRaisesRegex(sp.PublishError, "key or token"):
            sp.stage(self.site, self.live)

    def test_an_empty_file_and_a_shortcut_are_refused(self):
        self.write("empty.css", "")
        (self.site / "link.html").symlink_to("/etc/hostname")
        self.assertEqual(sp.check(self.site), ["empty.css is empty.", "link.html is a shortcut to somewhere else. Use the real file."])

    def test_an_old_copy_cannot_overwrite_newer_work(self):
        self.publish()
        self.write("about.html", "<h1>Mine</h1>")
        mine = sp.stage(self.site, self.live)
        theirs = self.publish(about="<h1>Theirs</h1>")
        with self.assertRaisesRegex(sp.PublishError, "published after you staged"):
            sp.go(self.live, mine)
        self.assertEqual(sp.current(self.live), theirs)

    def test_a_changed_copy_never_goes_live(self):
        first = self.publish()
        self.write("about.html", "<h1>New</h1>")
        second = sp.stage(self.site, self.live)
        (self.live / "releases" / second / "about.html").write_text("cut sho")
        with self.assertRaisesRegex(sp.PublishError, "changed since it was checked"):
            sp.go(self.live, second)
        self.assertEqual(sp.current(self.live), first)

    def test_a_bad_last_look_brings_the_old_site_back(self):
        first = self.publish()
        self.write("about.html", "<h1>New</h1>")
        second = sp.stage(self.site, self.live)
        for bad in (lambda folder: False, lambda folder: 1 / 0):
            with self.assertRaisesRegex(sp.PublishError, "previous release is back"):
                sp.go(self.live, second, looks_right=bad)
            self.assertEqual(sp.current(self.live), first)
            self.assertEqual(sp.history(self.live), [])

    def test_two_people_cannot_publish_at_once(self):
        name = sp.stage(self.site, self.live)
        (self.live / "publish.lock").touch()
        with self.assertRaisesRegex(sp.PublishError, "Someone else is publishing"):
            sp.go(self.live, name)

    def test_a_made_up_release_name_is_refused(self):
        self.publish()
        for name in ("../../etc", "000000000000"):
            with self.assertRaisesRegex(sp.PublishError, "no release called"):
                sp.go(self.live, name)

    def test_the_commands(self):
        with open(os.devnull, "w") as nowhere:
            import contextlib
            with contextlib.redirect_stdout(nowhere), contextlib.redirect_stderr(nowhere):
                self.assertEqual(main(["check", str(self.site)]), 0)
                self.assertEqual(main(["stage", str(self.site), str(self.live)]), 0)
                self.assertEqual(main(["go", str(self.live), "nope"]), 1)
                self.assertEqual(main(["dance"]), 2)


if __name__ == "__main__":
    unittest.main()
