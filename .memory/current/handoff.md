# 交接入口

首页标题已改成「小主，该休息一下了~」。`docs/design/sounds/` 有三段原创短音，另用 Qwen3-TTS 生成了同一句的语音试听。[提醒台词与作息色温](../../docs/design/reminder-voice-and-color.md)记录三类台词和广东作息。Activity 已并入 Break，历史活动归入休息统计。色温支持第三种模式「随系统时间」，切换后可编辑四段并恢复广东预设。68 项离屏测试通过。

提醒由 `core/reminder_runtime.py` 根据 `reminders/scheduler.py` 的快照驱动，旧版 Activity 类型仅保留给历史数据。色温计算在 `display/schedule.py`，`core/display_runtime.py` 负责时间变化、渐变与应用。配置通过 `storage/settings.py` 原子写入。用户要求不申请额外重启权限，后台启动预检显示命名管道被拒绝。下一步是真实桌面验收，语音接入和默认间隔另待实施确认。UI 改版和第五阶段入口见[归档](../archive/2026-12-02-scheme-a-ui/handoff.md)。

没有保存模式的新配置默认选择「随系统时间」，旧配置的已保存模式优先。已实现[四张橘白猫设计参考](../../docs/design/cat-companion/README.md)对应的视觉更新。`ui/color_curve.py` 有四个可编辑温度点，时间位置固定，向上变暖、向下变冷。曲线使用真实作息计算，松手触发一次预览，「编辑时段」保留时间和数值编辑。71 项离屏测试通过，单实例测试仍需 Windows 本地命名管道权限。

其后按用户反馈简化为[五段等距控件](../../docs/design/cat-companion/README.md)。图中隐藏时钟刻度和时段编辑，后台使用本地时间渐变。旧方案的四段温度按名字迁移，并补入中午与傍晚的中间值作为下午。默认已在 20 点进入夜间 3500 K。72 项离屏测试通过。

最新显示页已按[五段参考](../../docs/design/cat-companion/display-five-stages.png)绘制横向色阶、细彩线、白心圆点与淡色方向提示，保留五段等距和上暖下冷。`ui/display_page.py` 提供「手动调节」与「恢复默认」两个调节入口。手动按钮可再次点击回到自定义系统作息，恢复默认会重新载入五段预设，生效预览后可保存或取消。旧日出日落设置保留到用户主动切换。`ui/color_curve.py` 管理绘制和拖拽，后台计算保持原方案。71 项离屏测试通过，真实桌面未重启。
