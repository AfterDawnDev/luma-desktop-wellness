from dataclasses import replace
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from luma_desktop.display.schedule import GUANGDONG_SCHEDULE
from luma_desktop.platform.windows import application_paths
from luma_desktop.storage.settings import SCHEMA_VERSION, Settings, SettingsError, SettingsStore


class SettingsTests(TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "Luma" / "config.json"
        self.store = SettingsStore(self.path)

    def test_initialize_and_read_updated_preference(self):
        initial = self.store.initialize()
        self.assertEqual(initial, Settings())
        self.assertTrue(initial.display.work_time)
        self.assertEqual(initial.display.schedule, GUANGDONG_SCHEDULE)
        self.store.save(Settings(start_in_tray=True))
        self.assertEqual(SettingsStore(self.path).initialize(), Settings(start_in_tray=True))
        raw_settings = self.path.read_bytes()
        self.assertFalse(raw_settings.startswith(b"\xef\xbb\xbf"))
        self.assertEqual(json.loads(raw_settings)["schema_version"], SCHEMA_VERSION)

    def test_save_keeps_unrelated_settings(self):
        self.store.initialize()
        self.path.write_text(
            json.dumps({"schema_version": SCHEMA_VERSION, "other": "保留"}),
            encoding="utf-8",
        )
        self.store.save(Settings(start_in_tray=True))
        self.assertEqual(json.loads(self.path.read_text(encoding="utf-8"))["other"], "保留")

    def test_start_on_login_defaults_to_off_and_round_trips(self):
        self.assertFalse(self.store.initialize().start_on_login)
        self.store.save(Settings(start_on_login=True))
        self.assertTrue(SettingsStore(self.path).load().start_on_login)
        self.store.save(Settings(start_on_login=False))
        self.assertFalse(SettingsStore(self.path).load().start_on_login)

    def test_v1_activity_options_remain_readable_with_an_edited_color_schedule(self):
        self.store.initialize()
        self.path.write_text(json.dumps({
            "schema_version": 1,
            "reminders": {"activity_enabled": True, "activity_minutes": 35, "water_minutes": 25},
        }), encoding="utf-8")
        original = self.store.load()
        self.assertEqual(original.reminders.water_minutes, 25)
        self.assertTrue(original.display.work_time)
        self.assertEqual(original.display.schedule, GUANGDONG_SCHEDULE)
        revised_schedule = ((420, 510, 5400), *GUANGDONG_SCHEDULE[1:])
        display = replace(original.display, work_time=True, schedule=revised_schedule)
        self.store.save(replace(original, display=display))
        self.assertEqual(self.store.load().display, display)
        raw = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual(raw["reminders"]["activity_minutes"], 35)

    def test_loading_a_saved_display_mode_retains_it(self):
        self.store.initialize()
        for display, mode in (
            ({"automatic": False}, (False, False)),
            ({"automatic": True, "latitude": 23.1, "longitude": 113.3}, (True, False)),
            ({"work_time": False}, (False, False)),
        ):
            with self.subTest(display=display):
                self.path.write_text(json.dumps({"schema_version": 1, "display": display}),
                                     encoding="utf-8")
                preferences = self.store.load().display
                self.assertEqual((preferences.automatic, preferences.work_time), mode)

    def test_legacy_manual_temperature_loads_without_rewriting_the_saved_value(self):
        self.store.initialize()
        original = {"schema_version": 1, "display": {"work_time": False, "manual_kelvin": 3000}}
        self.path.write_text(json.dumps(original), encoding="utf-8")
        display = self.store.load().display
        self.assertEqual(display.manual_kelvin, 3000)
        self.assertEqual(display.effective_kelvin(display.manual_kelvin), 3500)
        self.assertEqual(json.loads(self.path.read_text(encoding="utf-8")), original)

    def test_migrates_four_color_temperatures_and_adds_afternoon(self):
        self.store.initialize()
        previous = {
            "schema_version": 1,
            "display": {
                "work_time": True,
                "schedule": [
                    [420, 510, 5400], [630, 690, 4300], [1050, 1140, 3250], [1230, 1320, 4050],
                ],
            },
        }
        self.path.write_text(json.dumps(previous), encoding="utf-8")
        settings = self.store.load()
        self.assertEqual(json.loads(self.path.read_text(encoding="utf-8")), previous)
        self.assertEqual(tuple(stage[2] for stage in settings.display.schedule),
                         (5400, 4300, 3775, 3250, 4050))
        self.assertEqual(tuple(stage[:2] for stage in settings.display.schedule),
                         tuple(stage[:2] for stage in GUANGDONG_SCHEDULE))
        self.store.save(settings)
        self.assertEqual(self.store.load(), settings)

    def test_invalid_files_are_preserved(self):
        self.path.parent.mkdir()
        for content in (
            b"{bad JSON",
            b"\xff",
            b'{"schema_version":99,"start_in_tray":true}',
            b'{"schema_version":1,"start_in_tray":"yes"}',
            b'{"schema_version":1,"start_on_login":"yes"}',
            b'{"schema_version":1,"display":{"schedule":[true]}}',
            b'{"schema_version":1,"display":{"schedule":[[1],[],[],[]]}}',
            b'{"schema_version":true}',
            b'{"schema_version":1,"extra":1e400}',
            b'{"schema_version":1,"extra":' + b"1" * 4500 + b"}",
        ):
            with self.subTest(content=content):
                self.path.write_bytes(content)
                with self.assertRaises(SettingsError):
                    self.store.initialize()
                with self.assertRaises(SettingsError):
                    self.store.save(Settings(start_in_tray=True))
                self.assertEqual(self.path.read_bytes(), content)

    def test_failed_atomic_replace_keeps_old_file_and_cleans_up(self):
        self.store.initialize()
        before = self.path.read_bytes()
        with patch("luma_desktop.storage.atomic.os.replace", side_effect=PermissionError):
            with self.assertRaises(PermissionError):
                self.store.save(Settings(start_in_tray=True))
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])


class WindowsPathsTests(TestCase):
    def test_roaming_settings_and_local_data_use_separate_directories(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            roaming = root / "Roaming"
            local = root / "Local"
            with patch.dict(os.environ, {"APPDATA": str(roaming), "LOCALAPPDATA": str(local)}):
                paths = application_paths()

            self.assertEqual(paths.settings, roaming / "Luma" / "config.json")
            self.assertEqual(paths.database, local / "Luma" / "data" / "luma.db")
            self.assertEqual(paths.log, local / "Luma" / "logs" / "luma.log")
            self.assertEqual(paths.instance_lock, local / "Luma" / "luma.lock")

    def test_relative_appdata_path_is_rejected(self):
        with patch.dict(os.environ, {"APPDATA": "somewhere-relative"}):
            with self.assertRaises(OSError):
                application_paths()
