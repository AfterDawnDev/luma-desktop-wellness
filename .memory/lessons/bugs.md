# Bug Lessons

Reusable lessons from confirmed bugs.

## Entries

## 2026-12-03 - 托盘菜单继承透明背景

- Status: active
- Symptom: Windows 托盘右键菜单显示黑底。
- Cause: 全局透明背景规则覆盖了 QMenu，修复前菜单内部采样为全透明。
- Fix: 为 QMenu 定义暖白填充和圆角，并在弹出前启用无边框透明窗口，使内部不透明，外角透明。
- Prevention: 改动全局 Qt 样式后同时核对单独弹出的菜单。像素检查应同时覆盖内部背景和外侧四角。
- Source: `ui/theme.py`、`system/tray.py`、`test_tray_menu_has_a_rounded_light_card_and_only_opens_or_exits`。

<!--
## YYYY-MM-DD - Short Title

- Status: active
- Symptom: What failed.
- Cause: Verified root cause.
- Fix: What fixed it.
- Prevention: How future agents should avoid it.
- Reflection: What design, test, or review signal should have caught this earlier.
- Source: File, test, issue, or command that verifies the lesson.
-->
