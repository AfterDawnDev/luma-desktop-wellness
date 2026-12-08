from dataclasses import replace
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from luma_desktop.core.display_runtime import DisplayRuntime
from luma_desktop.display.gamma import GammaService, Monitor, warmer
from luma_desktop.display.schedule import GUANGDONG_SCHEDULE, scheduled_kelvin
from luma_desktop.storage.paths import AppPaths
from luma_desktop.storage.preferences import DisplayPreferences
from luma_desktop.ui.controls import ToggleSwitch
from luma_desktop.ui.display_page import DisplayPage

_APP = None
BASE_RAMP = tuple(32767 for _ in range(768))


def qt_app() -> QApplication:
    global _APP
    _APP = QApplication.instance() or QApplication(["luma-test", "-platform", "offscreen"])
    return _APP


class FakeBackend:
    def __init__(self) -> None:
        self.ramp = BASE_RAMP
        self.writes = 0
        self.reject = False

    def monitors(self) -> list:
        return [Monitor("display-1", "source-1", "Test Display")]

    def read(self, monitor: Monitor):
        return self.ramp

    def write(self, monitor: Monitor, ramp) -> None:
        if self.reject:
            raise OSError("simulated driver rejection")
        self.ramp = tuple(ramp)
        self.writes += 1


def settle(runtime: DisplayRuntime) -> None:
    runtime.timer.stop()
    for _ in range(20):
        future = runtime._future
        if future is None:
            return
        future.result(timeout=5)
        runtime._advance()


class DisplayPageTests(TestCase):
    def setUp(self):
        qt_app()
        self.preferences = DisplayPreferences()
        self.page = DisplayPage(self.preferences)
        self.addCleanup(self.page.deleteLater)

    def test_readout_hides_on_mouse_toggle_and_keyboard_focus_still_works(self):
        self.page.show()
        self.addCleanup(self.page.hide)
        self.page.activateWindow()
        qt_app().processEvents()
        switch = self.page.enabled
        switch.setFocus(Qt.FocusReason.TabFocusReason)
        self.assertTrue(switch.hasFocus())
        QTest.keyClick(switch, Qt.Key.Key_Space)
        self.assertTrue(switch.isChecked())
        self.page.set_summary("色温目标 4500 K（1 台）")
        self.assertEqual(self.page._current.text(), "4500 K")
        self.assertFalse(self.page._current.isHidden())
        QTest.mouseClick(switch, Qt.MouseButton.LeftButton)
        self.assertTrue(self.page._current.isHidden())
        self.assertFalse(switch.hasFocus())

    def test_load_displays_the_saved_manual_value(self):
        self.assertEqual(self.page._kelvin.value(), 4500)
        self.assertEqual(self.page.values(), self.preferences)
        self.assertEqual(self.page._kelvin_value.text(), "4500 K")

    def test_moving_a_slider_updates_the_value_and_emits_changed(self):
        seen = []
        self.page.changed.connect(lambda: seen.append(True))
        self.page._kelvin.setValue(3400)
        self.assertEqual(self.page._kelvin.value(), 3500)
        self.assertEqual(self.page.values().manual_kelvin, 3500)
        self.assertEqual(self.page._kelvin_value.text(), "3500 K")
        self.assertEqual(seen, [True])

    def test_legacy_limits_become_visible_targets_without_limiting_new_edits(self):
        self.page.load(replace(self.preferences, work_time=True, min_kelvin=4100, max_kelvin=6000))
        self.assertEqual(self.page.values().schedule[-1][2], 4100)
        self.assertEqual(self.page.values().schedule[1][2], 6000)
        QTest.keyClick(self.page._curve, Qt.Key.Key_Right)
        QTest.keyClick(self.page._curve, Qt.Key.Key_Down)
        saved = self.page.values()
        self.assertEqual(saved.schedule[1][2], 6050)
        self.assertEqual((saved.min_kelvin, saved.max_kelvin), (3500, 6500))

    def test_legacy_solar_preferences_are_kept_until_the_user_switches(self):
        automatic = DisplayPreferences(4500, 2500, 6500, True, 31.2, 121.5, 0)
        self.page.load(automatic)
        self.assertEqual(self.page.values(), automatic)
        self.assertEqual(self.page._mode.text(), "沿用旧版日出日落设置")
        seen = []
        self.page.changed.connect(lambda: seen.append(self.page.values()))
        self.page._manual.click()
        self.assertTrue(self.page._manual.isChecked())
        self.assertFalse(self.page._kelvin.parentWidget().isHidden())
        self.page._manual.click()
        self.assertEqual(self.page._mode.text(), "随系统时间")
        self.assertEqual(seen, [replace(automatic, automatic=False, min_kelvin=3500),
                                replace(automatic, automatic=False, min_kelvin=3500, work_time=True)])
        self.page.load(automatic)
        self.assertFalse(self.page._manual.isChecked())
        self.assertEqual(self.page.values(), automatic)

    def test_reset_restores_system_time_and_default_curve_from_manual_mode(self):
        self.page.load(replace(self.preferences, work_time=True))
        self.assertTrue(self.page._kelvin.parentWidget().isHidden())
        self.assertEqual(self.page.values().schedule, GUANGDONG_SCHEDULE)
        reset = self.page._reset
        QTest.keyClick(self.page._curve, Qt.Key.Key_Down)
        self.assertEqual(self.page.values().schedule[0][2], 5250)
        self.page._manual.click()
        self.assertFalse(self.page.values().work_time)
        self.assertEqual(self.page.values().schedule[0][2], 5250)
        seen = []
        self.page.changed.connect(lambda: seen.append(self.page.values()))
        reset.click()
        self.assertTrue(self.page._kelvin.parentWidget().isHidden())
        self.assertFalse(self.page._curve.isHidden())
        self.assertEqual(seen, [replace(self.preferences, work_time=True)])
        reset.click()
        self.assertEqual(len(seen), 1)

    def test_curve_drag_warms_the_target_without_moving_time_and_saves_once(self):
        self.page.load(replace(self.preferences, work_time=True))
        self.page.resize(620, 580)
        self.page.show()
        qt_app().processEvents()
        curve = self.page._curve
        center = curve._handle(0, curve._area()).toPoint()
        positions = [curve._handle(i, curve._area()).x() for i in range(5)]
        for left, right in zip(positions, positions[1:]):
            self.assertAlmostEqual(right - left, curve._area().width() / 5)
        seen = []
        self.page.changed.connect(lambda: seen.append(self.page.values().schedule))
        QTest.mousePress(curve, Qt.MouseButton.LeftButton, pos=center)
        QTest.mouseMove(curve, center + QPoint(42, -32))
        self.assertEqual(seen, [])
        QTest.mouseRelease(curve, Qt.MouseButton.LeftButton, pos=center + QPoint(42, -32))
        self.assertEqual(len(seen), 1)
        start, end, kelvin = seen[0][0]
        self.assertEqual((start, end), GUANGDONG_SCHEDULE[0][:2])
        self.assertLess(kelvin, GUANGDONG_SCHEDULE[0][2])
        self.assertEqual(seen[0][1:], GUANGDONG_SCHEDULE[1:])
        self.assertEqual(curve._handle(0, curve._area()).toPoint().x(), center.x())

    def test_curve_keyboard_tunes_the_selected_point(self):
        self.page.load(replace(self.preferences, work_time=True))
        curve = self.page._curve
        QTest.keyClick(curve, Qt.Key.Key_Right)
        QTest.keyClick(curve, Qt.Key.Key_Up)
        schedule = self.page.values().schedule
        self.assertEqual(schedule[0], GUANGDONG_SCHEDULE[0])
        self.assertEqual(schedule[1], (*GUANGDONG_SCHEDULE[1][:2], 6450))

    def test_a_read_only_page_keeps_the_actions_disabled(self):
        self.page.set_editable(False)
        self.assertFalse(self.page.enabled.isEnabled())
        self.assertFalse(self.page._manual.isEnabled())
        self.assertFalse(self.page._reset.isEnabled())
        self.assertFalse(self.page._curve.isEnabled())


class DisplayRuntimeTests(TestCase):
    def setUp(self):
        qt_app()
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        root = Path(self.directory.name)
        self.paths = AppPaths(root / "config", root / "local")
        self.saved = DisplayPreferences(4500, 2500, 6500, False, None, None, 0)
        self.page = DisplayPage(self.saved)
        self.addCleanup(self.page.deleteLater)
        self.dim = ToggleSwitch("软件调暗")
        self.addCleanup(self.dim.deleteLater)
        self.backend = FakeBackend()
        self.summaries = []

    def start_runtime(self):
        self.runtime = DisplayRuntime(
            qt_app(), self.page, self.dim, self.paths, self.saved, self.summaries.append,
            backend=self.backend,
        )
        self.addCleanup(self.runtime.close)

    def test_adjustments_while_off_remain_inactive_until_enabled(self):
        self.start_runtime()
        self.runtime.configure(replace(self.saved, manual_kelvin=3400, dim_percent=30))
        settle(self.runtime)
        self.assertFalse(self.page.enabled.isChecked())
        self.assertFalse(self.dim.isChecked())
        self.assertEqual(self.backend.writes, 0)
        self.assertEqual(self.runtime.dimmer._percent, 0)
        self.page.enabled.setChecked(True)
        settle(self.runtime)
        self.assertLess(self.runtime._kelvin, 6500)

    def test_saving_a_new_manual_temperature_updates_an_enabled_display(self):
        self.start_runtime()
        self.page.enabled.setChecked(True)
        settle(self.runtime)
        self.runtime.configure(replace(self.saved, manual_kelvin=3400))
        settle(self.runtime)
        self.assertTrue(self.page.enabled.isChecked())
        self.assertEqual(self.backend.ramp, warmer(BASE_RAMP, 3500))
        self.assertTrue(self.page._warning.isHidden())
        writes = self.backend.writes
        self.runtime.configure(replace(self.runtime.preferences, dim_percent=25))
        self.assertEqual(self.backend.writes, writes)
        self.assertIsNone(self.runtime._future)

    def test_pending_recovery_shows_the_action_until_the_color_is_restored(self):
        GammaService(self.backend, self.paths.display_recovery).apply(4500)
        self.start_runtime()
        self.assertFalse(self.page._restore.isHidden())
        self.page._restore.click()
        settle(self.runtime)
        self.assertTrue(self.page._restore.isHidden())
        self.assertEqual(self.backend.ramp, BASE_RAMP)

    def test_driver_rejection_reports_the_verified_temperature_without_turning_off(self):
        self.start_runtime()
        self.page.enabled.setChecked(True)
        settle(self.runtime)
        self.runtime.configure(replace(self.saved, manual_kelvin=4000))
        settle(self.runtime)
        self.backend.reject = True
        self.runtime.configure(replace(self.saved, manual_kelvin=4500))
        settle(self.runtime)
        self.assertTrue(self.page.enabled.isChecked())
        self.assertIn("继续使用 4000 K", self.page._warning.text())
        self.assertIn("4000 K", self.summaries[-1])
        self.assertEqual(self.backend.ramp, warmer(BASE_RAMP, 4000))
        self.backend.reject = False

    def test_work_time_and_clock_change_move_in_small_steps(self):
        self.start_runtime()
        self.runtime.calendar = lambda: datetime(2026, 12, 2, 12)
        self.runtime.configure(replace(self.saved, work_time=True))
        self.page.enabled.setChecked(True)
        settle(self.runtime)
        self.assertEqual(self.runtime._kelvin, 6500)

        self.runtime.calendar = lambda: datetime(2026, 12, 2, 23)
        with patch("luma_desktop.core.display_runtime.monotonic", return_value=100):
            self.runtime.system_event("clock")
            settle(self.runtime)
        self.assertEqual(self.runtime._kelvin, 6450)
        with patch("luma_desktop.core.display_runtime.monotonic", return_value=101):
            self.runtime._advance()
            settle(self.runtime)
        self.assertEqual(self.runtime._kelvin, 6400)

    def test_work_time_checks_again_at_the_next_wall_clock_minute(self):
        self.start_runtime()
        clock = datetime(2026, 12, 3, 13, 59, 42)
        self.runtime.calendar = lambda: clock
        self.runtime.configure(replace(self.saved, work_time=True))
        self.runtime._kelvin = scheduled_kelvin(clock, GUANGDONG_SCHEDULE)
        with patch("luma_desktop.core.display_runtime.monotonic", return_value=100):
            self.page.enabled.setChecked(True)
            settle(self.runtime)
        self.assertEqual(self.runtime._next_tick, 118)

        clock = datetime(2026, 12, 3, 14)
        with patch("luma_desktop.core.display_runtime.monotonic", return_value=118):
            self.runtime._advance()
            settle(self.runtime)
        self.assertEqual(self.runtime._kelvin, scheduled_kelvin(clock, GUANGDONG_SCHEDULE))
        self.assertEqual(self.runtime._next_tick, 178)
