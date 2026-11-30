# Luma Desktop Wellness 技术调研

## 1. 调研结论

调研日期：2026-11-30。

本报告实际检查了三个上游仓库 `main` 分支的最新源码，而不是只依据项目介绍：

| 项目 | 已检查提交 | 提交时间 | 许可证 | 主要技术栈 |
| --- | --- | --- | --- | --- |
| [OpenCareEyes](https://github.com/Odyphus/OpenCareEyes/tree/5a6f0e5645d6f9dd7805fb4b42ce784cc0ee8474) | `5a6f0e5` | 2026-10-14 | Apache-2.0 | Python 3.10+、PySide6/Qt Widgets、Astral、QSettings、PyInstaller、Inno Setup |
| [WarmDimmer](https://github.com/islambnahmed/WarmDimmer/tree/9827fde49196ab47a7028a5afec958886f8d9bf3) | `9827fde` | 2026-09-13 | MIT | Python、Tkinter、ctypes/Win32、pystray、Pillow、PyInstaller |
| [Pausetta](https://github.com/MasihTak/Pausetta/tree/57568a1a3f4244dd70a9efa1e7dce3097bb7ed65) | `57568a1` | 2026-10-28 | GPL-3.0-only | Tauri v2、Rust/tokio、Vue 3/Pinia、SQLite/rusqlite |

建议路线是：

1. Luma 使用 Python + PySide6，与产品指定的 `luma_desktop` Python 包名一致。
2. 建立干净的 Luma 分层工程，选择性移植 OpenCareEyes 中成熟且适用的生命周期、托盘、Win32 事件、设置事务和界面模式，不整体搬入宠物、天气、便签等无关模块。
3. Windows 色温采用独立的 Gamma Ramp 后端，参考 WarmDimmer 的 MIT 实现，但重做原始曲线保存、恢复日志、异常恢复和冲突检测。
4. 统一提醒调度器在 Luma 内独立实现；只参考 Pausetta 的绝对时间戳、睡眠处理、空闲接口和测试思路，不复制 GPL 源码。
5. 软件调暗使用透明、鼠标穿透的多屏遮罩；硬件亮度是另一类能力，不与 Gamma Ramp 或软件调暗混为一谈。

这条路线能满足当前 Windows 10/11 目标，也能用平台接口为未来 macOS/Linux 保留边界。进入第二阶段前，仍需用户确认技术路线和 Luma 自身的开源许可证。

## 2. 关键概念

### 2.1 Gamma Ramp

Gamma Ramp 是显卡输出前的一组 RGB 查找表。修改它可以让整个画面偏暖或变暗，但它不改变显示器背光，也不是硬件亮度控制。

需要注意：

- 它可能与 Windows 夜间模式、HDR、ICC 校色、显卡驱动和其他调色软件互相覆盖。
- 过度压低曲线会损失可用色阶。
- 部分驱动拒绝较激进的曲线。
- 每块显示器需要单独检测、应用和恢复。

### 2.2 软件调暗与硬件亮度

- 软件调暗：使用 Gamma Ramp 或透明遮罩减少画面视觉亮度，不改变屏幕背光功耗。
- 硬件亮度：通过 DDC/CI、WMI 或厂商接口调节显示器背光，设备支持情况不统一。

Luma 第一版应清楚标注“软件调暗”，不把它描述成硬件亮度。

### 2.3 统一提醒调度器

统一调度器负责计算“何时触发”，UI 只负责“如何展示”。Break、Hydration、Activity 不应各自启动无限循环定时器。

调度器应使用可测试的时钟接口和绝对截止时间，并处理：

- 电脑睡眠与唤醒；
- 系统时间向前或向后变化；
- 空闲暂停；
- 工作时间段；
- 多提醒同时到期；
- 延期、跳过、完成；
- 退出与重启后的状态恢复。

## 3. OpenCareEyes 调研

### 3.1 已核对的源码与依赖

上游版本为 `0.10.0b14`。其 [`pyproject.toml`](https://github.com/Odyphus/OpenCareEyes/blob/5a6f0e5645d6f9dd7805fb4b42ce784cc0ee8474/pyproject.toml) 声明：

- Python `>=3.10`；
- PySide6 固定为 `6.10.2`；
- Astral `>=3.2`；
- darkdetect `>=0.8`；
- 开发测试使用 pytest、pytest-qt、ruff；
- 打包使用 PyInstaller，安装器使用 Inno Setup。

项目采用 `src/opencareyes` 布局，源码大体分为：

- `application`：应用协调器和服务；
- `config`：默认值、预设和 QSettings 配置；
- `core`：休息、日程、显示、专注等核心模块；
- `domain`：上下文、策略和运行时模型；
- `platform`：Win32、开机启动、系统事件和窗口几何；
- `ui`：主面板、托盘、提醒界面、主题和控件。

### 3.2 可复用部分

可以在保留 Apache-2.0 归属和修改说明的前提下，选择性复用或改造：

- PySide6 应用生命周期、关闭窗口后驻留托盘和单实例思路；
- Windows 原生事件中心：锁屏、睡眠、显示器变化、系统时间变化；
- 空闲、全屏和系统通知状态检测；
- `QTimer` 只作为唤醒源、业务时间使用单调时钟的休息状态机模式；
- 日出日落计算和固定时间段计算；
- 设置写入失败后的回滚和只读保护思路；
- 后台显示操作与 UI 线程分离、合并连续滑块请求的模式；
- Light/Dark/高对比度/减少动画等可访问性处理；
- PyInstaller + Inno Setup + 第三方许可证清单的发布流程。

### 3.3 不应原样继承的部分

- 当前项目包含桌面宠物、服装、天气、便签、专注模式和大量素材，均不属于 Luma 核心范围。
- `AppController` 已超过两千行并承担较多兼容逻辑，直接改名后继续堆功能会让长期维护困难。
- 最新版本已经停止自有 Gamma 色温控制，改为打开 Windows 夜间模式设置；这不能满足 Luma 的精确 Kelvin、平滑过渡和应用内自动调节要求。
- QSettings 适合偏好配置，但 Luma 的提醒历史、统计和迁移应由 SQLite 承担。
- 上游界面信息架构与 Luma 指定的七项侧边导航不同，不能只换品牌名。

### 3.4 重要风险信号

OpenCareEyes 最新 README 和代码明确把色温交还给 Windows 夜间模式，说明 Win32 Gamma 在现代 Windows、HDR 和驱动环境下存在真实兼容风险。Luma 若坚持应用内精确色温，必须把它做成用户明确启用、能随时恢复、设备不支持时有提示的独立能力，不能静默接管显示设置。

### 3.5 许可证影响

OpenCareEyes 使用 [Apache License 2.0](https://github.com/Odyphus/OpenCareEyes/blob/5a6f0e5645d6f9dd7805fb4b42ce784cc0ee8474/LICENSE)。允许修改和再发布，但发布时至少需要：

- 附带 Apache-2.0 许可证；
- 保留适用的版权、专利、商标和归属说明；
- 对修改过的上游文件作出明显说明；
- 保留第三方依赖许可证。

其二进制依赖还涉及 PySide6/Qt 的 LGPL-3.0 或相应商业/GPL 选项、Python PSF、PyInstaller 启动器例外、Astral Apache-2.0 和 darkdetect BSD-3-Clause。Luma 发布包必须继续携带相应许可证文本和替换/调试 Qt 动态库所需的合规信息。

## 4. WarmDimmer 调研

### 4.1 架构

WarmDimmer 是较小的 Windows Python 应用：

- Tkinter 主界面；
- pystray 系统托盘；
- `ctypes` 调用 Win32/GDI；
- `gamma.py` 负责多屏 Gamma Ramp；
- `overlay.py` 在驱动拒绝较暗曲线时补充透明遮罩；
- `breaks.py` 负责 20-20-20、空闲和全屏延后；
- `config.py` 使用 `%APPDATA%\WarmDimmer\config.json`；
- PyInstaller 生成单文件 EXE。

### 4.2 Gamma 实现中值得采用的做法

[`warmdimmer/gamma.py`](https://github.com/islambnahmed/WarmDimmer/blob/9827fde49196ab47a7028a5afec958886f8d9bf3/warmdimmer/gamma.py) 中值得借鉴：

- 用 `EnumDisplayMonitors` 获取活动显示器，并保存设备名与物理矩形；
- 用 `CreateDCW`、`GetDeviceGammaRamp`、`SetDeviceGammaRamp` 对每个显示器操作；
- 通过显式 64 位函数签名避免句柄截断；
- 使用 3×256 个 16 位值构建 RGB 曲线；
- Gamma 操作放到独立工作线程，滑块连续变化时只保留最新请求；
- 跳过未变化的设备，减少驱动调用；
- 设备变化时重新枚举；
- 驱动拒绝目标曲线时二分查找可接受范围，再由遮罩补足调暗；
- 正常退出时恢复并定期重新应用，抵抗驱动或其他应用重置曲线。

### 4.3 不能原样采用的做法

WarmDimmer 在读取到非接近标准曲线时，会把它视为上次崩溃残留并使用标准曲线作为恢复目标。这可能覆盖：

- 用户已有的 ICC/校色曲线；
- Windows 夜间模式或其他调色软件正在使用的曲线；
- 特定显示器的非标准原始状态。

Luma 应改为：

1. 首次修改前完整读取每块目标显示器的原始曲线。
2. 使用稳定设备指纹、时间戳和应用会话 ID 写入恢复日志。
3. 正常退出时恢复原始曲线并清除日志。
4. 异常退出后下次启动检测恢复日志，向用户说明后提供“一键恢复”，不静默猜测。
5. 如果发现曲线已被其他应用再次修改，暂停自动重写并提示冲突。
6. HDR 或高级色彩活动时默认停用 Gamma 后端，并给出原因。

WarmDimmer 还提供修改 `GdiIcmGammaRange` 注册表的解锁选项。Luma 不应默认或静默修改该系统项；若未来提供，必须是独立的高级操作，明确说明需要管理员权限、注销以及潜在风险。

### 4.4 提醒实现的参考价值

WarmDimmer 使用 `time.monotonic()` 避免墙上时钟变化造成倒计时跳变，并通过 `GetLastInputInfo`、`SHQueryUserNotificationState` 和前台窗口覆盖检测实现空闲与全屏延后。逻辑可测试，但只服务单一休息提醒，不足以直接承担 Luma 的多模块调度、历史统计和冲突合并。

### 4.5 许可证影响

WarmDimmer 使用 [MIT License](https://github.com/islambnahmed/WarmDimmer/blob/9827fde49196ab47a7028a5afec958886f8d9bf3/LICENSE)。允许复制和修改，但使用到其代码时必须在源码和发布物中保留版权与 MIT 许可证文本。

## 5. Pausetta 调研

### 5.1 架构

Pausetta 把前端和可靠计时分开：

- Vue 3 + Pinia 负责设置和提醒窗口；
- Rust + tokio 负责调度；
- `SettingsService` 负责内存状态与保存；
- `SettingsRepository` trait 隔离存储；
- `rusqlite` 使用内置 SQLite；
- `IdleDetector` trait 隔离平台空闲检测；
- Tauri 负责托盘、窗口、单实例、开机启动和打包。

### 5.2 调度器中值得参考的做法

[`scheduler/service.rs`](https://github.com/MasihTak/Pausetta/blob/57568a1a3f4244dd70a9efa1e7dce3097bb7ed65/src-tauri/src/scheduler/service.rs) 的关键思路：

- 保存每个分类的 UTC 绝对触发时间，而不是只保存递减计数；
- 一次循环管理全部分类；
- 睡眠期间错过的提醒不堆积，唤醒后从新周期开始；
- 空闲、暂停和安静时段会重置下一周期，避免用户回来立即被提醒；
- 系统时间向后跳时修正触发时间；
- 更改间隔后从修改时刻重新计算；
- 提醒窗口创建失败时短时间后重试；
- 调度逻辑依赖可替换的空闲检测器，易于单元测试；
- 测试覆盖睡眠、时钟回拨、计时器节流、空闲、跨午夜、延期和冲突。

SQLite 层使用事务和 `PRAGMA user_version` 做顺序迁移，迁移与版本号一起提交，适合 Luma 参考。

### 5.3 与 Luma 要求的差异

- Pausetta 同一时刻只返回一个分类，其他分类延后一分钟；Luma 要求把同时到期的提醒合并展示。
- 分类优先顺序依赖集合迭代，不适合 Luma 的明确优先级要求。
- 当前提醒配置较简单，没有短休/长休双节奏、每日喝水目标、完成记录和七天统计。
- 当前 FAQ 明确表示尚未实现全屏或免打扰检测。
- 触发状态主要保存在内存，Luma 还需要明确的重启恢复策略和历史事件模型。

### 5.4 许可证边界

Pausetta 使用 [GPL-3.0-only](https://github.com/MasihTak/Pausetta/blob/57568a1a3f4244dd70a9efa1e7dce3097bb7ed65/LICENSE)。如果把其源码复制或改写进 Luma 并发布，通常会要求整个衍生作品按 GPL-3.0 提供对应源码。

在用户没有明确决定 Luma 整体采用 GPL-3.0 前，实施规则应为：

- 可以参考公开的产品行为、通用架构思想和测试场景；
- 不复制 Rust、Vue、样式、图标或文案源码；
- 在 Luma 中用自己的模型、命名和算法独立实现；
- 在研究文档和第三方说明中保留来源链接，但不把 Pausetta 列为代码依赖。

## 6. Luma 整合方案

### 6.1 推荐技术栈

| 层 | 推荐实现 |
| --- | --- |
| 语言与运行时 | Python 3.11+ |
| 桌面 UI | PySide6 / Qt Widgets |
| 业务计时 | 独立 Python 服务 + Qt 单次定时器作为唤醒源 |
| 数据库 | Python 标准库 `sqlite3` |
| 用户配置 | 版本化 JSON；敏感系统状态与业务历史不放入配置文件 |
| 日出日落 | Astral |
| Windows API | `ctypes`，集中在 `platform/windows` 与 `display/windows` |
| 测试 | pytest + pytest-qt |
| EXE | PyInstaller |
| 安装器 | Inno Setup 6 |

选择 Python/PySide6 的依据：

- 与指定 Python 包名和主工程一致；
- 可选择性复用 OpenCareEyes 的成熟经验；
- Qt 的托盘、多屏、无边框窗口、线程和主题能力足够；
- `sqlite3` 随 Python 提供，不需要新增数据库依赖；
- 未来 macOS/Linux 可保留相同业务层和大部分 UI。

### 6.2 推荐目录

```text
src/luma_desktop/
├── core/          # 应用生命周期、状态协调、时钟接口
├── platform/      # 平台能力接口和 windows/macos/linux 实现
├── display/       # 色温、软件调暗、设备状态、恢复日志
├── reminders/     # 统一调度、Break、Hydration、Activity
├── storage/       # 路径、JSON 配置、SQLite、迁移、仓储
├── ui/            # 页面、提醒面板、主题、控件
└── system/        # 托盘、单实例、开机启动、空闲/全屏检测
```

平台相关 API 不应从 UI 或提醒模块直接调用。建议定义：

- `DisplayBackend`：枚举设备、读取/设置/恢复 Gamma；
- `DimmerBackend`：创建和更新软件调暗表面；
- `IdleDetector`：返回空闲时长和可用状态；
- `AttentionStateProvider`：返回全屏、演示、锁屏、睡眠状态；
- `NotificationPresenter`：展示合并提醒；
- `AutostartProvider`：读取和更改开机启动；
- `SystemEventSource`：发布显示、时钟、锁屏、睡眠和唤醒事件。

### 6.3 统一提醒调度建议

调度核心应当是纯业务逻辑，输入“当前时间、配置、系统状态”，输出一个或多个到期提醒，不直接创建窗口。

推荐行为：

1. 每项任务保存 `next_due_at`、状态和周期配置。
2. 最近截止时间由一个单次定时器唤醒，不维持多个页面计时循环。
3. 唤醒或长时间未运行后，把逾期任务按策略跳到新周期，不连续补弹。
4. 时钟回拨、时区变化或夏令时变化时重新计算工作时间段和日出日落。
5. 空闲、锁屏、睡眠、全屏免打扰时只更新调度状态，不展示提醒。
6. 同一合并窗口收纳同批到期提醒；每项仍可单独完成、延期或跳过。
7. 使用固定优先级和稳定排序，建议先处理休息，再活动，再喝水。
8. 成功展示后才记录“已提醒”；窗口创建失败不得丢失整个周期。
9. 完成、跳过、延期和自动抑制分别记录，统计只把“完成”计入完成次数。

优先级和合并时间窗口属于产品决定，第二阶段应写成可配置策略并由测试固定。

### 6.4 数据与路径

建议统一路径：

```text
%APPDATA%\Luma\config.json
%LOCALAPPDATA%\Luma\data\luma.db
%LOCALAPPDATA%\Luma\logs\luma.log
%LOCALAPPDATA%\Luma\cache\
%LOCALAPPDATA%\Luma\recovery\display-session.json
```

SQLite 至少需要：

- `schema_migrations`：数据库版本；
- `reminder_events`：提醒类型、计划时间、展示时间、结果、完成时间；
- `daily_goals`：每日目标快照，避免以后改目标影响历史解释；
- `display_sessions`：仅保存必要的恢复元数据，不把大段原始二进制写入日志；
- 必要索引：按日期和提醒类型查询最近七天。

配置 JSON 必须包含 `schema_version`，升级时先验证再原子替换，失败则保留旧文件并使用安全默认值。

### 6.5 显示恢复策略

建议把显示修改设计成明确事务：

```text
读取设备与原始曲线
  → 写入恢复日志并落盘
  → 应用目标曲线
  → 读取并验证实际结果
  → 正常退出时恢复原始曲线
  → 验证恢复成功后清除恢复日志
```

异常启动时：

- 如果存在未完成恢复日志，先检查设备指纹和日志时间；
- 不自动套用可能过期的曲线；
- 明确提示“上次显示设置可能未恢复”；
- 提供恢复、保持当前设置、查看详情三个按钮；
- 任何失败都要显示具体设备和可操作建议。

### 6.6 UI 继承与重做边界

可以借鉴 OpenCareEyes 的 Qt 控件、主题管理、托盘生命周期和减少动画处理，但 Luma 应按指定信息架构重新组合：

1. Overview
2. Display
3. Break
4. Hydration
5. Activity
6. Insights
7. Settings

UI 先采用 Light Theme，并用语义色 token 同时定义 Dark Theme。不要简单反色，不使用纯黑、霓虹、装饰渐变或过度毛玻璃。显示设置、提醒开关和恢复操作必须向用户说明真实系统影响。

## 7. 技术路线选择

### 方案 A：直接 Fork OpenCareEyes 后大规模删改

优点：最快得到可运行的托盘、窗口、打包和测试基础。

缺点：宠物、天气、便签、专注和兼容代码很多；品牌清理范围大；控制器耦合较重；容易留下原项目命名和无关行为。

适合：目标是尽快做出近似 OpenCareEyes 的派生产品。

### 方案 B：新建 Luma 分层工程，选择性移植（推荐）

优点：边界干净；容易满足统一调度和未来跨平台；只引入需要的 Apache/MIT 代码；品牌和数据路径从第一天统一。

缺点：基础工程搭建时间略长；需要逐项验证移植代码与原项目行为。

适合：要长期维护、功能边界与上游明显不同的独立品牌产品。

### 方案 C：Tauri + Rust + Web 前端

优点：后台调度可靠、跨平台路径清晰，发布体积通常小于 Electron。

缺点：与指定 Python 包名和主工程不一致；开发工具链更复杂；不能直接使用 GPL Pausetta 源码而保持非 GPL；复用 OpenCareEyes UI 的价值大幅降低。

适合：愿意接受技术路线重设，并以跨平台为第一优先级。

## 8. 主要风险与验证方式

| 风险 | 影响 | 第一批验证 |
| --- | --- | --- |
| Gamma 与 HDR/夜间模式/ICC 冲突 | 色彩异常或无法恢复 | 至少两类显卡、HDR 开关、夜间模式、校色曲线组合测试 |
| 显示器设备标识变化 | 恢复到错误设备 | 插拔、休眠唤醒、分辨率变化、主屏切换测试 |
| 异常退出 | Gamma 未恢复 | 强制结束进程后重启恢复流程测试 |
| Qt 后台定时器延迟 | 提醒漂移或漏触发 | 隐藏窗口、锁屏、睡眠、时钟修改、长时间运行测试 |
| 提醒碰撞 | 连续弹窗或某类提醒饥饿 | 相同周期、整倍数周期、三项同时到期测试 |
| SQLite 或磁盘写入失败 | 设置与运行状态不一致 | 锁库、只读目录、磁盘错误模拟与事务回滚测试 |
| PyInstaller/Qt 许可证遗漏 | 发布合规风险 | 自动检查安装包内许可证和第三方清单 |
| Windows SmartScreen | 用户安装受阻 | 记录未签名限制；正式发布前决定是否购买代码签名证书 |

## 9. 第一阶段结论与待确认事项

第一阶段调研已得到可实施路径：

- OpenCareEyes 适合作为 Apache-2.0 的架构和组件来源，但不适合整仓库直接改名。
- WarmDimmer 的 MIT Gamma 技术可以参考和改造，但恢复策略必须重做。
- Pausetta 的调度思想和测试场景有价值，但 GPL 源码不能进入默认非 GPL 路线。
- 推荐 Python + PySide6 + 标准库 SQLite + 分层平台接口。
- 推荐 Luma 自身采用 Apache-2.0，便于与主工程的归属和专利条款保持一致；最终许可证必须由用户决定。
- 推荐采用方案 B，并将 Gamma 控制设计为明确启用、可恢复、有冲突提示的 Windows 后端。

进入第二阶段前需要确认：

1. 是否采用方案 B：新建分层 Luma 工程并选择性移植 Apache/MIT 组件？
2. Luma 是否采用 Apache-2.0 开源许可证？
3. 是否接受“应用内 Gamma 色温为可明确启用的高级能力，HDR/冲突场景自动停用并提示”的安全策略？
