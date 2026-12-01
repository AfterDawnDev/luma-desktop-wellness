# 交接入口（下一手从这里读）

## 一句话现状

第一到第四阶段全部完成，界面做过一轮重做，Display 页改成「滑块实时预览 + 保存/取消」。66 项无窗口测试通过，本地 `main` 分支干净，`HEAD = 3b9aeba`。下一步是第五阶段（实机验收与打包）。

## 接手先读

1. [产品需求](../project/requirements.md)：交付范围、默认值、品牌与路径约定。
2. [协作规则](../project/rules.md)：100 行改动先确认、桌面安全、依赖与安装位置、UTF-8 无 BOM。
3. [架构文档](../../docs/ARCHITECTURE.md)：模块边界、显示恢复流程、验证范围。
4. [测试报告](../../docs/TEST_REPORT.md)：覆盖了什么、没覆盖什么。
5. [坑与教训](../lessons/pitfalls.md)：环境与 Qt 布局的坑，接手前必读。

## 运行与测试

```powershell
cd D:\AgentDevRoot\Luma
$env:PYTHONPATH = Join-Path (Get-Location) 'src'
.\.venv\Scripts\python.exe -B -m luma_desktop           # 带控制台，方便看报错
.\.venv\Scripts\pythonw.exe -B -m luma_desktop         # 无黑窗
```

```powershell
$env:PYTHONPATH = Join-Path (Get-Location) 'src'
$env:QT_QPA_PLATFORM = 'offscreen'
.\.venv\Scripts\python.exe -B -m unittest discover     # 66 项
```

配置在 `%APPDATA%\Luma\config.json`，记录在 `%LOCALAPPDATA%\Luma\data\luma.db`，日志在 `%LOCALAPPDATA%\Luma\logs\luma.log`，显示恢复记录在 `%LOCALAPPDATA%\Luma\recovery\`。

## 代码地图

| 位置 | 职责 |
| --- | --- |
| `core/application.py` | 串起单实例、托盘、配置、提醒、显示、Insights、开机启动；所有 save/preview/cancel 回调都在这里 |
| `core/reminder_runtime.py` | 一个 Qt 定时器驱动四类提醒，掌管合并弹窗、今日计数、首页五行与托盘摘要 |
| `core/display_runtime.py` | 显示任务的串行执行、`preview()` / `commit()` / `cancel_preview()`、恢复 |
| `reminders/policy.py` | `BreakPolicy`、`HydrationPolicy`、`ActivityPolicy` 的默认值与校验 |
| `reminders/scheduler.py` | 单一状态机；`Kind` 顺序即合并优先级；活动无休息倒计时 |
| `storage/history.py` | `reminder_events` 表、`DailyTotals` 聚合、完成率属性 |
| `storage/preferences.py` | `config.json` 各段的解析与范围校验 |
| `storage/settings.py` | 版本化配置、原子写入、`start_in_tray` / `start_on_login` |
| `platform/windows_startup.py` | 当前用户 Run 项，注册表可注入，测试用假实现 |
| `ui/theme.py` | 品牌色与整份 QSS；勾选对勾来自 `ui/assets/check.svg` |
| `ui/page.py` | 页面外壳（标题 + 说明）与 `card()` 卡片容器 |
| `ui/window.py` | 头部、侧栏、页面栈、底栏；`add_section(..., fill=)` |
| `ui/display_page.py` | 四个滑块、脏状态、保存/取消按钮 |
| `ui/insights_page.py` | 今日汇总 + 七天表格 + 分母说明 |

## 本轮完成的内容（按提交）

- `b6b9f50` 活动提醒：默认 50 分钟，共用调度器与弹窗，文案轮换。
- `b8aac3e` Insights：今日与近七天，完成率分母为「已响应次数」。
- `5dbf8ca` 开机启动：当前用户 Run 项，配置是意图，启动时校正，失败回滚。
- `ad0d6c8`、`6d9f2b2`、`4927862` 界面：品牌主题、页面壳、卡片、自绘勾选、900×640 窗口、首页五行、七行表格。
- `3b9aeba` Display 页滑块 + 实时预览 + 保存/取消。

## 关键设计决策（不要无意改掉）

1. **完成率** = 完成 ÷ 已响应（完成 + 跳过 + 稍后），分母为 0 显示「暂无记录」，不做健康评分。
2. **活动提醒**是单一 `Kind.ACTIVITY`，50 分钟，文案在起身/拉伸间轮换，不设工作时段，不启动休息倒计时。
3. **开机启动**：`config.json` 存意图，注册表存结果；启动时按配置校正一次；写失败要同时回滚注册表与勾选。
4. **显示预览**：`display_runtime.saved` 是基线，`preferences` 是当前应用值；预览只改后者，取消回滚基线，且预览前色温是关的就自动关回去。
5. **界面布局**：`Page` 标题块单独成一个 `Maximum` 策略的 widget，内容用 `AlignTop` 加尾部 `addStretch`；只有 Display 和 Insights 传 `fill=True`。给卡片设 `Maximum` 垂直策略会把父布局最大高度也压小，导致间隙被摊开（详见 pitfalls）。

## 环境注意事项

- 受限模式下 shell 只能读仓库，写子目录与 Git 索引需要完全权限；不要再去改系统权限，相关修复记录在 `D:\AgentDevRoot\luma-acl-recovery`。
- 测试套件要建临时目录，需要在完全权限下运行；受限运行会出现 `WinError 5`，不是代码问题。
- 编辑中文文件请用文件工具，别用 PowerShell 5.1 的 `Get-Content`/`Set-Content`（会按 ANSI 读写导致乱码）。
- 离屏渲染截图要先 `QFontDatabase.addApplicationFont(r"C:\Windows\Fonts\msyh.ttc")`，否则全是方块。预览图在 `D:\AgentDevRoot\luma-ui-previews\`。

## 当前机器状态

- 用户已在 `2026-12-02 00:10:24` 正常退出，日志有 `Luma stopped`。
- 无 `display-session.json`，说明没有残留色温改动。
- `config.json` 是默认值（手动色温 4500 K、色温关闭）；`luma.db` 已有约 12 KB 记录。

## 下一步：第五阶段

1. 与用户确认隔离的 Windows 验收环境（本机还是虚拟机），以及是否允许真实修改显示设置。
2. 验收范围：Win10/11、多显示器、热插拔、HDR、睡眠唤醒、免打扰、Gamma 恢复、提醒冲突、长时间驻留。
3. 打包：需要新增工具（如 PyInstaller），按规则先说明用途与安装位置（建议 `D:\AgentDevRoot\luma-build\`）再动手；目标 `Luma.exe` 与安装包。
4. 交付清单：源码、README、依赖声明、架构文档、安装教程、打包脚本、测试报告、第三方许可清单、图标与品牌资源。

## 可选打磨（用户提过但未定）

- 滑块步进 50 K 是否合适；是否加「一键回到 6500 K」。
- 弹窗出现位置（现在固定右下角）。
- 深色主题（需求里预留了按用途命名的颜色，尚未实现）。
