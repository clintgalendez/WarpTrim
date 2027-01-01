import json
import tempfile
import unittest
from pathlib import Path

from warptrim import study


class StudyTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.a, self.b = self.root / "first", self.root / "second"
        self.records = [dict(seconds=2700, interval=10, scenario="hub",
                             graphics={"Texanisotropy": "1"})]
        for t in range(0, 2700, 10):
            self.records.append(dict(elapsed_s=t, cpu_percent=10 if t < 300 else 100,
                                     thermal=None if t < 300 else "fair", rss_KiB=2048))
        self.records.append(dict(completed=True, samples=270, duration_s=2700.1))
        self.save(self.a)

    def save(self, path):
        path.write_text("".join(json.dumps(r)+"\n" for r in self.records))

    def test_patch(self):
        prefs = self.root / "Localdata/Gameprefs.Pref"
        self.assertIsNone(study.patch_name(prefs))
        (self.root / ".patch").mkdir()
        (self.root / ".patch/patch_trivia.txt").write_bytes(
            b"Trivia PatchName ST.123.123a.1\r\nTrivia PatchSandbox ST.123.123a.0\r\n")
        self.assertEqual(study.patch_name(prefs), "ST.123.123a.1")

    def test_matched(self):
        self.records[0]["graphics"]["Texanisotropy"] = "4"
        self.records[31]["elapsed_s"] = 304
        self.save(self.b)
        data = study.compare(self.a, self.b)
        self.assertEqual(data["graphics_changes"], {"Texanisotropy": ["1", "4"]})
        self.assertEqual(data["baseline"]["overall"]["cpu_percent"], 90)
        self.assertEqual(data["candidate"]["overall"]["thermal_seconds"]["unavailable"], 304)
        self.assertEqual(data["baseline"]["first_5m"]["cpu_percent"], 10)
        self.assertEqual(data["candidate"]["last_5m"]["rss_MiB"], 2)

    def test_mismatch(self):
        self.records[0]["patch"] = "changed"
        self.save(self.b)
        with self.assertRaisesRegex(ValueError, "patch"):
            study.compare(self.a, self.b)

    def test_gap(self):
        self.records[10]["elapsed_s"] = 95
        self.records[11]["elapsed_s"] = 116
        self.save(self.b)
        with self.assertRaisesRegex(ValueError, "coverage"):
            study.compare(self.a, self.b)

    def test_partial(self):
        self.records.pop()
        self.save(self.b)
        with self.assertRaisesRegex(ValueError, "complete"):
            study.compare(self.a, self.b)
