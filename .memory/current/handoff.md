# 交接入口

首页标题已改成「小主，该休息一下了~」。`docs/design/sounds/` 有三段原创试听样带，`window-chime.wav` 为两声软铃，`water-bubbles.wav` 为两段上扬气泡音，`wood-taps.wav` 为三声木音。各提醒独立选音的应用接入等待超过 100 行的范围确认，见[当前计划](plan.md)。

提醒已由 `core/reminder_runtime.py` 根据 `reminders/scheduler.py` 的快照驱动，现有合并、优先级和免打扰可复用。配置通过 `storage/settings.py` 读取和原子写入，可采用向后兼容的可选音色设置。UI 改版和第五阶段入口见[归档](../archive/2026-12-02-scheme-a-ui/handoff.md)。
