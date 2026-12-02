from dataclasses import replace
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QPushButton, QTimeEdit

from luma_desktop.core.display_runtime import DisplayRuntime
from luma_desktop.display.gamma import Monitor, warmer
from luma_desktop.display.schedule import GUANGDONG_SCHEDULE
from luma_desktop.storage.paths import AppPaths
from luma_desktop.storage.preferences import DisplayPreferences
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

    def monitors(self) -> list:
        return [Monitor("display-1", "source-1", "Test Display")]

    def read(self, monitor: Monitor):
        return self.ramp

    def write(self, monitor: Monitor, ramp) -> None:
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
        self.preferences = DisplayPreferences(4500, 2500, 6500, False, None, None, 0)
        self.page = DisplayPage(self.preferences)
        self.addCleanup(self.page.deleteLater)

    def test_load_fills_the_sliders_and_leaves_them_saved(self):
        self.assertEqual(self.page._kelvin.value(), 4500)
        self.assertEqual(self.page._minimum.value(), 2500)
        self.assertEqual(self.page._maximum.value(), 6500)
        self.assertEqual(self.page.values(), self.preferences)
        self.assertFalse(self.page.save_button.isEnabled())
        self.assertFalse(self.page.cancel_button.isEnabled())

    def test_moving_a_slider_marks_the_page_dirty_and_emits_changed(self):
        seen = []
        self.page.changed.connect(lambda: seen.append(True))
        self.page._kelvin.setValue(3400)
        self.assertEqual(self.page._kelvin.value(), 3400)
        self.assertEqual(self.page.values().manual_kelvin, 3400)
        self.assertEqual(seen, [True])
        self.assertTrue(self.page.save_button.isEnabled())
        self.assertTrue(self.page.cancel_button.isEnabled())

    def test_labels_follow_the_sliders(self):
        self.page._dim.setValue(35)
        self.assertEqual(self.page._labels[self.page._dim][0].text(), "35%")
        self.page._kelvin.setValue(2900)
        self.assertEqual(self.page._labels[self.page._kelvin][0].text(), "2900 K")

    def test_load_resets_dirtiness_after_an_edit(self):
        self.page._kelvin.setValue(3400)
        self.page.load(self.preferences)
        self.assertEqual(self.page._kelvin.value(), 4500)
        self.assertFalse(self.page.save_button.isEnabled())

    def test_legacy_solar_preferences_are_kept_until_the_user_switches(self):
        automatic = DisplayPreferences(4500, 2500, 6500, True, 31.2, 121.5, 0)
        self.page.load(automatic)
        self.assertEqual(self.page.values(), automatic)
        self.assertFalse(self.page._legacy_note.isHidden())
        seen = []
        self.page.changed.connect(lambda: seen.append(self.page.values()))
        self.page._manual.click()
        self.assertTrue(self.page._manual.isChecked())
        self.assertFalse(self.page._kelvin.parentWidget().isHidden())
        self.page._manual.click()
        self.assertTrue(self.page._legacy_note.isHidden())
        self.assertEqual(seen, [replace(automatic, automatic=False),
                                replace(automatic, automatic=False, work_time=True)])
        self.assertTrue(self.page.save_button.isEnabled())
        self.page.load(automatic)
        self.assertFalse(self.page._manual.isChecked())
        self.assertEqual(self.page.values(), automatic)
        self.assertFalse(self.page.save_button.isEnabled())

    def test_reset_restores_system_time_and_default_curve_from_manual_mode(self):
        self.page.load(replace(self.preferences, work_time=True))
        self.assertTrue(self.page._kelvin.parentWidget().isHidden())
        self.assertEqual(self.page.values().schedule, GUANGDONG_SCHEDULE)
        self.assertEqual(self.page.findChildren(QTimeEdit), [])
        reset = next(button for button in self.page.findChildren(QPushButton)
                     if button.text() == "恢复默认")
        QTest.keyClick(self.page._curve, Qt.Key.Key_Down)
        self.assertEqual(self.page.values().schedule[0][2], 5250)
        self.page._manual.click()
        self.assertFalse(self.page.values().work_time)
        self.assertEqual(self.page.values().schedule[0][2], 5250)
        seen = []
        self.page.changed.connect(lambda: seen.append(self.page.values()))
        reset.click()
        self.assertTrue(self.page._kelvin.parentWidget().isHidden())
        self.assertFalse(self.page._schedule_card.isHidden())
        self.assertEqual(seen, [replace(self.preferences, work_time=True)])
        reset.click()
        self.assertEqual(len(seen), 1)

    def test_curve_drag_warms_the_target_without_moving_time_and_previews_once(self):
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
        self.page._kelvin.setValue(3400)
        self.assertFalse(self.page.save_button.isEnabled())
        self.assertFalse(self.page.cancel_button.isEnabled())


class DisplayPreviewTests(TestCase):
    def setUp(self):
        qt_app()
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        root = Path(self.directory.name)
        self.paths = AppPaths(root / "config", root / "local")
        self.saved = DisplayPreferences(4500, 2500, 6500, False, None, None, 0)
        self.page = DisplayPage(self.saved)
        self.addCleanup(self.page.deleteLater)
        self.backend = FakeBackend()
        self.summaries = []
        self.runtime = DisplayRuntime(
            qt_app(), self.page, self.paths, self.saved, self.summaries.append,
            backend=self.backend,
        )
        self.addCleanup(self.runtime.close)

    def test_preview_applies_immediately_and_checks_the_toggle(self):
        self.runtime.preview(DisplayPreferences(3400, 2500, 6500, False, None, None, 0))
        settle(self.runtime)
        self.assertTrue(self.page.enabled.isChecked())
        self.assertEqual(self.backend.ramp, warmer(BASE_RAMP, 3400))

    def test_cancel_returns_to_the_saved_values_and_restores_the_ramp(self):
        self.runtime.preview(DisplayPreferences(3400, 2500, 6500, False, None, None, 0))
        settle(self.runtime)
        self.runtime.cancel_preview()
        settle(self.runtime)
        self.assertFalse(self.page.enabled.isChecked())
        self.assertEqual(self.backend.ramp, BASE_RAMP)

    def test_commit_keeps_the_preview_and_moves_the_baseline(self):
        previewed = DisplayPreferences(3400, 2500, 6500, False, None, None, 0)
        self.runtime.preview(previewed)
        settle(self.runtime)
        self.runtime.commit(previewed)
        settle(self.runtime)
        self.assertTrue(self.page.enabled.isChecked())
        self.assertEqual(self.runtime.saved, previewed)
        self.assertEqual(self.backend.ramp, warmer(BASE_RAMP, 3400))

    def test_work_time_preview_and_clock_change_move_in_small_steps(self):
        self.runtime.calendar = lambda: datetime(2026, 12, 2, 12)
        self.runtime.preview(replace(self.saved, work_time=True))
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
