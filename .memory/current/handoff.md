# 交接入口

首页标题已改成「小主，该休息一下了~」。`docs/design/sounds/` 有三段原创短音，另用 Qwen3-TTS 生成了同一句的语音试听。[提醒台词与作息色温](../../docs/design/reminder-voice-and-color.md)保留三类台词、Activity 并入 Break 的范围，以及跟随 Windows 本地时间的广东预设。实施超过 100 行，等待确认范围、旧记录展示和默认参数。

提醒由 `core/reminder_runtime.py` 根据 `reminders/scheduler.py` 的快照驱动，可复用现有合并、优先级和免打扰。色温可复用 `display/sun.py` 的平滑插值，`core/display_runtime.py` 和 `display/gamma.py` 继续负责硬件应用、冲突与恢复。配置通过 `storage/settings.py` 原子写入。UI 改版和第五阶段入口见[归档](../archive/2026-12-02-scheme-a-ui/handoff.md)。
