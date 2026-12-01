from unittest import TestCase

from PySide6.QtWidgets import QApplication

from luma_desktop.ui.overview_page import ROWS, OverviewPage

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
            self.assertEqual({page.value(key) for key, _ in ROWS}, {"—"})
            page.present("色温 4500 K", "12 分钟", "30 分钟", "已停用", "休息 2 次")
            self.assertEqual(page.value("display"), "色温 4500 K")
            self.assertEqual(page.value("rest"), "12 分钟")
            self.assertEqual(page.value("water"), "30 分钟")
            self.assertEqual(page.value("activity"), "已停用")
            self.assertEqual(page.value("today"), "休息 2 次")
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
        finally:
            page.deleteLater()
