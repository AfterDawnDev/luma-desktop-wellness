from unittest import TestCase

from PySide6.QtWidgets import QApplication

from luma_desktop.reminders.scheduler import Kind, Snapshot
from luma_desktop.storage.preferences import DisplayPreferences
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
            page.set_color(True)
            page.present(
                "色温 4500 K", Snapshot((), 718, 1800, None, 0, .4, .33),
                rests=2, drinks=3, goal=8, responded_rests=5, history_issue="记录暂不可读",
            )
            self.assertEqual(page.value("display"), "色温 4500 K")
            self.assertFalse(page._temperature.isHidden())
            self.assertEqual(page._temperature.accessibleName(), "4500 K")
            self.assertEqual(page.value("rest"), "11:58")
            self.assertEqual(page.value("water"), "30 分钟")
            self.assertEqual(page.value("today"), "休息 2 次  ·  喝水 3/8 次")
            self.assertEqual(page._records["Hydration"].accessibleName(), "3/8 次")
            self.assertEqual(page._water_progress.value(), 3)
            self.assertEqual(page._water_progress.maximum(), 8)
            self.assertEqual(page._rest_progress.value(), 2)
            self.assertEqual(page._rest_progress.maximum(), 5)
            self.assertEqual(page._water_timer_progress.value(), 33)
            self.assertEqual(page._ring._progress, .4)
            self.assertEqual(page.history_status.text(), "记录暂不可读")
            page.set_color(False)
            self.assertTrue(page._temperature.isHidden())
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
            page._hero_pause.click()
            self.assertEqual(page.pause.text(), "暂停提醒")
            self.assertEqual(page._hero_pause.accessibleName(), "暂停提醒")
            self.assertEqual(seen, [False])
        finally:
            page.deleteLater()

    def test_active_break_shows_its_remaining_seconds_and_disabled_timers_show_no_time(self):
        qt_app()
        page = OverviewPage()
        self.addCleanup(page.deleteLater)
        page.present(
            "色温关闭", Snapshot((), 0, 36, Kind.SHORT_BREAK, 17, .15, .8),
            rests=0, drinks=0, goal=8,
        )
        self.assertEqual(page._rest_title.text(), "本次休息剩余")
        self.assertEqual(page.value("rest"), "00:17")
        self.assertEqual(page.value("water"), "36 秒")
        page.present("色温关闭", Snapshot((), None, None, None, 0), rests=0, drinks=0, goal=8)
        self.assertEqual(page.value("rest"), "—")
        self.assertEqual(page._focus.text(), "休息提醒已停用")
        self.assertEqual(page.value("water"), "时段外或停用")
        page.present("色温关闭", Snapshot((), 0, 1, None, 0), rests=0, drinks=0, goal=8)
        self.assertEqual(page._focus.text(), "该休息了")

    def test_temperature_preview_reads_the_saved_schedule_or_manual_target(self):
        qt_app()
        page = OverviewPage()
        self.addCleanup(page.deleteLater)
        scheduled = DisplayPreferences(work_time=True)
        page.set_display_preferences(scheduled)
        self.assertEqual(page._temperature_preview._temperatures, tuple(stage[2] for stage in scheduled.schedule))
        page.set_display_preferences(DisplayPreferences(manual_kelvin=3900))
        self.assertEqual(page._temperature_preview._temperatures, (3900, 3900))
