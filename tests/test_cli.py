import json
import os
import plistlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from warptrim import benchmark, detect, settings

DATA = (b"\xff opaque\r\r\n\tPrefentry GfxSettings.Maxfps 60\r\r\n"
        b"Prefentry GfxSettings.Maxinactivefps 5\r\n"
        b"Prefentry GfxSettings.Worlddetaillevel 0.25\n"
        b"Prefentry GfxSettings.Texanisotropy 1  \r\n")


class Cases(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.path = self.root / "Gameprefs.Pref"
        self.path.write_bytes(DATA)
        self.store = self.root / "private"
        for mock in [patch.object(settings, "STORE", self.store),
                     patch.object(detect.platform, "system", return_value="Darwin"),
                     patch.object(detect, "command", return_value="1 0 0 launchd")]:
            mock.start()
            self.addCleanup(mock.stop)

    def change(self, **kwargs):
        return settings.change(self.path, settings.PROFILES["balanced"], **kwargs)

    def test_discovery(self):
        bottle = self.root / "Test"
        common = bottle / "drive_c/Program Files/Steam/steamapps/common"
        common.mkdir(parents=True)
        (bottle / "cxbottle.conf").write_text('"CX_GRAPHICS_BACKEND" = "auto"\n"OTHER" = "private"')
        (common / "Star Trek Online").symlink_to(self.root / "game")
        live = self.root / "game/Live/Localdata"
        live.mkdir(parents=True)
        (live / self.path.name).write_bytes(DATA)
        bottles, prefs = detect.discover(self.root)
        self.assertEqual(len(prefs), 1)
        self.assertEqual(bottles[0]["configured"], {"CX_GRAPHICS_BACKEND": "auto"})
        self.assertEqual(detect.discover(self.root, "Other"), ([], set()))

    def test_version(self):
        (self.root / "Contents").mkdir()
        (self.root / "Contents/Info.plist").write_bytes(
            plistlib.dumps({"CFBundleShortVersionString": "26.0"}))
        self.assertEqual(detect.crossover(self.root)["version"], "26.0")

    def test_preview(self):
        self.assertEqual(self.change()["graphics"], {"Texanisotropy": ["1", "4"]})
        self.assertFalse(self.store.exists())
        self.assertEqual(self.path.read_bytes(), DATA)

    def test_roundtrip(self):
        self.path.chmod(0o640)
        result = self.change(write=True)
        folder = settings.archive(self.path)
        self.assertEqual((folder/result["backup"]).stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o640)
        self.assertEqual(self.path.read_bytes(), DATA.replace(b"1  ", b"4  "))
        self.change(write=True)
        self.assertEqual(len(settings.history(folder)), 1)
        self.change(restore="vanilla", write=True)
        self.assertEqual(self.path.read_bytes(), DATA)
        self.assertEqual(len(settings.history(folder)), 2)

    def test_invalid_options(self):
        for options in [{}, [], {"Maxfps": 0}, {"Texanisotropy": True},
                        {"Worlddetaillevel": "1"}, {"other": 5}]:
            with self.assertRaises(ValueError):
                settings.overlay(DATA, options)

    def test_invalid_inputs(self):
        for raw in [DATA+DATA, DATA.replace(b"60", b"xx"), b"", DATA.split(b"\n")[1]]:
            with self.assertRaises(ValueError):
                settings.overlay(raw, settings.PROFILES["balanced"])

    def test_all_profiles(self):
        for options in settings.PROFILES.values():
            new = settings.overlay(DATA, options)
            self.assertEqual(new, settings.overlay(new, options))

    def test_bad_backup(self):
        name = self.change(write=True)["backup"]
        (settings.archive(self.path)/name).write_bytes(b"corrupt")
        for key in ("../bad", name):
            with self.assertRaises(ValueError):
                self.change(write=True, restore=key)

    def test_unsupported(self):
        with patch.object(detect.platform, "system", return_value="Linux"):
            with self.assertRaises(ValueError):
                self.change(write=True)
        self.assertFalse(self.store.exists())

    def test_busy_or_unknown(self):
        for data in [None, '42 95.2 340 wine "C:\\Games\\GameClient.exe"']:
            with patch.object(detect, "command", return_value=data):
                with self.assertRaises(ValueError):
                    self.change(write=True)
        self.assertFalse(self.store.exists())

    def test_concurrent_edit(self):
        save = settings.save

        def conflict(*args):
            self.path.write_bytes(b"external edit")
            return save(*args)

        with patch.object(settings, "save", side_effect=conflict):
            with self.assertRaises(ValueError):
                self.change(write=True)
        self.assertEqual(self.path.read_bytes(), b"external edit")

    def test_link(self):
        link = self.root / "sub/Gameprefs.Pref"
        link.parent.mkdir()
        link.symlink_to(self.path)
        with self.assertRaises(ValueError):
            settings.change(link, settings.CAP, write=True)

    def test_frames(self):
        self.path.write_text("10\n30\n")
        report = benchmark.frames(self.path)
        self.assertEqual(report["average_fps"], 50)
        self.assertEqual(report["p99_ms"], 30)
        for invalid in ("nan", "0", "-1", ""):
            self.path.write_text(invalid)
            with self.assertRaises(ValueError):
                benchmark.frames(self.path)

    def test_sampler(self):
        args = SimpleNamespace(seconds=1, interval=10, scenario="mock", pid=None,
                               output=self.root / "run.jsonl")
        with patch.object(detect, "processes", return_value={5: (20, 500)}), \
                patch.object(benchmark.time, "sleep"), \
                patch.object(benchmark.time, "monotonic", side_effect=[0,0,0,0,1,1]):
            benchmark.record(args, {})
        head, sample, end = map(json.loads, args.output.read_text().splitlines())
        self.assertIsNone(head["fps"])
        self.assertIsNone(sample["thermal"])
        self.assertEqual(sample["rss_KiB"], 500)
        self.assertEqual(end["samples"], 1)

    def test_portable_checkout(self):
        import shutil
        package = self.root / "warptrim"
        shutil.copytree("warptrim", package)
        cmd = [sys.executable, "-m", "warptrim", "--root", str(self.root),
               "--prefs", str(self.path), "apply", "custom", "--file", "custom.json"]
        custom = self.root / "custom.json"
        custom.write_text('{"Maxfps":30}')
        env = dict(os.environ, PYTHONPATH="", HOME=str(self.root))
        output = subprocess.check_output(cmd, cwd=self.root, env=env)
        self.assertEqual(json.loads(output)["action"], "preview")
        custom.write_text('{"Maxfps":30,"Maxfps":60}')
        self.assertNotEqual(subprocess.run(cmd, cwd=self.root, env=env,
                                           capture_output=True).returncode, 0)
        shutil.rmtree(package)
        self.assertEqual(self.path.read_bytes(), DATA)
        self.assertFalse((self.root/"Library/Application Support/WarpTrim").exists())
