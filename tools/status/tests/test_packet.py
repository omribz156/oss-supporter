import hashlib
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import packet


class PacketTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        content = b"Fixed.\n```\nexample\n```\nAI-assisted.\n"
        (self.root / "message.md").write_bytes(content)
        (self.root / "proof.md").write_text("Test passed", encoding="utf-8")
        self.action = dict(body="message.md", sha256=hashlib.sha256(content).hexdigest(),
                           url="https://github.com/example/project/issues/7", kind="Comment")
        self.item = dict(key="A", label="Fix", why="Incorrect output", state="ready",
                         evidence="proof.md", actions=[self.action])

    def test_render(self):
        result = packet.render([self.item], self.root)
        self.assertIn("Proposed public actions · 1", result)
        self.assertIn("````text\nFixed.", result)
        self.assertIn("AI-assisted.", result)

    def test_missing_fields_and_mixed_states(self):
        for change in (dict(actions=[]), dict(evidence="none"), dict(state="waiting"),
                       dict(actions=[self.action, self.action]), dict(patch="proof.md", patch_sha256="bad")):
            with self.assertRaises(ValueError):
                packet.render([dict(self.item, **change)], self.root)
        with self.assertRaises(ValueError):
            packet.render([self.item, self.item], self.root)

    def test_evidence_or_unpinned_patch_change_invalidates_preview(self):
        patch = self.root / "change.patch"
        patch.write_text("first", encoding="utf-8")
        self.item["patch"] = patch.name
        before = packet.render([self.item], self.root)
        patch.write_text("second", encoding="utf-8")
        after = packet.render([self.item], self.root)
        self.assertNotEqual(before, after)
        (self.root / "proof.md").write_text("Changed", encoding="utf-8")
        self.assertNotEqual(after, packet.render([self.item], self.root))

    def test_title_disclosure_and_hash(self):
        for change in (dict(kind="Bug report"), dict(disclosure="Different."), dict(sha256="bad")):
            with self.assertRaises(ValueError):
                packet.render([dict(self.item, actions=[dict(self.action, **change)])], self.root)

    def test_diff_isolates_only_changed_entries(self):
        hold = dict(self.item, key="B", actions=[], state="waiting", reason="Awaiting owner.")
        before = packet.render([self.item, hold], self.root)
        after = packet.render([self.item, dict(hold, state="input", reason="Need a device.")], self.root)
        delta = list(packet.differences(before, after))
        self.assertIn("--- reviewed/B", delta)
        self.assertIn("+Need a device.", delta)
        self.assertIn("-state: waiting", delta)
        self.assertNotIn("reviewed/A", str(delta))
        self.assertEqual(list(packet.differences(before, before)), [])

    def test_diff_explains_evidence_only_edits(self):
        original = packet.render([self.item], self.root)
        (self.root / "proof.md").write_text("New results", encoding="utf-8")
        delta = list(packet.differences(original, packet.render([self.item], self.root)))
        self.assertIn("A · linked file", delta[0])

    def test_hold_explains_the_gap(self):
        hold = dict(self.item, actions=[], state="input", reason="Contributor must test on device.")
        self.assertIn("Proposed public actions · 0", packet.render([hold], self.root))
        with self.assertRaises(ValueError):
            packet.render([dict(hold, reason="")], self.root)


if __name__ == "__main__":
    unittest.main()
