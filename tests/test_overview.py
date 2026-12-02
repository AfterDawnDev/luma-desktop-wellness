from unittest import TestCase

from PySide6.QtWidgets import QApplication

from luma_desktop.ui.overview_page import OverviewPage

_APP = None


def qt_app() -> QApplication:
    global _APP
    _APP = QApplication.instance() or QApplication(["luma-test", "-platform", "offscreen"])
    return _APP


class OverviewPageTests(TestCase):
    def test_rows_start_blank_and_follow_present(self):
        qt_app()
        page = OverviewPage()
        try:
            keys = ("display", "rest", "water", "today")
            self.assertEqual({page.value(key) for key in keys}, {"—"})
            page.present(
                "色温 4500 K", "12 分钟", "30 分钟",
                rests=2, drinks=3, goal=8, history_issue="记录暂不可读",
            )
            self.assertEqual(page.value("display"), "色温 4500 K")
            self.assertEqual(page.value("rest"), "12 分钟")
            self.assertEqual(page.value("water"), "30 分钟")
            self.assertEqual(page.value("today"), "休息 2 次  ·  喝水 3/8 次")
            self.assertEqual(page._records["Hydration"].accessibleName(), "3/8 次")
            self.assertEqual(page._water_progress.value(), 3)
            self.assertEqual(page._water_progress.maximum(), 8)
            self.assertEqual(page.history_status.text(), "记录暂不可读")
        finally:
            page.deleteLater()

    def test_setting_the_colour_toggle_does_not_echo_its_signal(self):
        qt_app()
        page = OverviewPage()
        seen = []
        page.color.toggled.connect(seen.append)
        try:
            page.set_color(True)
            self.assertTrue(page.color.isChecked())
            self.assertEqual(seen, [])
            page.color.setChecked(False)
            self.assertEqual(seen, [False])
        finally:
            page.deleteLater()

    def test_pause_is_exposed_for_the_runtime(self):
        qt_app()
        page = OverviewPage()
        try:
            self.assertFalse(page.pause.isChecked())
            seen = []
            page.pause.toggled.connect(seen.append)
            page.set_paused(True)
            self.assertTrue(page.pause.isChecked())
            self.assertEqual(page.pause.text(), "恢复提醒")
            self.assertEqual(seen, [])
            page.pause.click()
            self.assertEqual(page.pause.text(), "暂停提醒")
            self.assertEqual(seen, [False])
        finally:
            page.deleteLater()
