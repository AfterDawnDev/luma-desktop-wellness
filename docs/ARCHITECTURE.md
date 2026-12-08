# Luma 技术架构

## 应用结构

入口 `luma_desktop.__main__` 创建 Qt 应用与 Windows 应用标识。`core/application.py` 管理单实例、托盘、配置和服务的启停。`ui/` 展示状态和接受操作，平台调用留在 `platform/`。

开机启动由 `platform/windows_startup.py` 处理，读写当前用户的 `Run` 项，不需要管理员权限。配置里的开关是用户意图，启动时按它校正一次：源码运行时写 `pythonw` 加模块参数，打包后写可执行文件路径；路径变化会重写，关闭则删除条目。注册表访问可注入，测试用内存实现而不是真实启动项。

界面样式集中在 `ui/theme.py`，以[橘白猫设计稿](design/cat-companion/README.md)为参照。`ui/controls.py` 提供带键盘焦点的统一开关，`ui/icons.py` 提供线性图标，`ui/branding.py` 提供猫咪插画及多尺寸窗体和托盘图标。素材随包分发。

`ui/page.py` 提供统一的标题、说明、内容区和圆角卡片容器。窗口默认 900×640，最小 780×560，使用系统标题栏。左侧依次为首页、显示、休息、喝水、统计、设置。退出和托盘说明位于设置，配置错误在主区域底部显示。

首页 `ui/overview_page.py` 展示休息圆环、喝水倒计时、今日记录与快捷操作。圆环和待喝水进度源自调度器快照。记录条分别显示已完成占已处理的休息比例，以及达成喝水目标的比例，休息包含历史活动。色温卡片预览已保存的作息目标或手动值，开关与显示页同步。托盘左键打开主窗口，右键提供打开和退出。

提醒周期由 `reminders/scheduler.py` 计算。运行时使用一个 Qt 定时器采样键鼠空闲、免打扰和本地时间。调度器比较稳定的经过时间和本地时间，避免休眠、手动改时钟或定时器长期卡顿后补弹一堆提醒。还会监听 Windows 的休眠、唤醒和系统时钟通知。[Windows 电源通知](https://learn.microsoft.com/en-us/windows/win32/power/wm-powerbroadcast)

Break 弹窗轮换远眺、起身和拉伸提示。旧版 Activity 的记录保留原始类型，由首页和七日统计归入休息。配置保存时保留旧版活动字段，以便回退兼容。

提醒在八秒内合并。休息共用一个工作倒计时，可选每轮第几次提醒安排长休息。完成或跳过进入下一次，延期保留这次的类型。旧配置的普通间隔和时长继续生效，长休息改为在新界面中按轮次启用，已有休息记录继续计入统计。每个动作写入 SQLite，只有「完成」计入完成次数。配置采用版本化 JSON 和原子写入。

Insights 从同一张 `reminder_events` 表按 `local_day` 聚合出完成与已响应次数，页面展示今天和最近七天。完成率的分母是已响应次数（完成、跳过、稍后），没有响应过的日子显示「暂无记录」，不做健康评分。

## 安装与应用内更新

安装包由 `packaging/build-windows.ps1` 生成：PyInstaller 产出 onedir 程序目录，NSIS 打包成 `Luma-<版本>-Setup-x64.exe`，同时输出便携版 ZIP 与 `SHA256SUMS.txt`。`packaging/Luma.nsi` 的目录页让用户选择父目录，脚本固定补上 `luma-desktop-wellness` 并显示最终路径；安装位置写入卸载项的 `InstallLocation`，升级时由 `InstallDirRegKey` 沿用。源码里有中文，构建时 NSIS 需要 `/INPUTCHARSET UTF8`。

更新由 `core/updater.py` 负责：读取 GitHub 最新发布，比较 `luma_desktop.__version__`，下载安装包和 `SHA256SUMS.txt` 并校验摘要，然后写入一个等待 Luma 退出的批处理，通过它静默安装到原目录。`core/update_runtime.py` 把检查和下载放到工作线程，结果回到窗口；安装启动后发出 `installing`，由应用退出。网络失败、缺少安装包或校验不符都会给出中文提示，不会安装未经验证的文件。

## 显示边界和恢复流程

Windows 启动时按保存的色温开关决定是否启用原生 Gamma 调节，初始偏好为开启。上次的曲线待恢复时，等待用户通过显示页处理。Luma 先辨认显示器与色彩状态，把原始曲线及即将写入的曲线保存到 `%LOCALAPPDATA%\Luma\recovery\display-session.json`，再写入并读回核对。设置通过工作线程串行执行。

显示页在完成拖动、键盘微调或切换模式时自动保存。作息曲线和手动数值在拖动时即时更新，松手后保存。色温关闭时编辑只保存偏好，打开开关后才应用。保存失败时显示原因并恢复到上次保存的值。

HDR、高级色彩、身份无法核验和镜像显示路径都可能导致 Luma 停用色温。显示页标的是经驱动读回确认的档位，实际白点受显示器原色影响。Windows 驱动拒绝新值后，若读回仍匹配先前确认的曲线，Luma 延用并显示先前档位。Windows 或其他应用也可能覆盖曲线，读回与 Luma 的记录冲突时继续执行原有的恢复保护。[Microsoft Gamma API 说明](https://learn.microsoft.com/en-us/windows/win32/api/wingdi/nf-wingdi-setdevicegammaramp)

退出或关闭色温时，Luma 尝试恢复仍归它控制的曲线。有恢复记录待处理时，显示页会出现「恢复屏幕原色」。如果显示器已拔掉、切换到 HDR，或当前曲线与记录不符，应用会保留记录并说明原因。软件调暗在「设置」里独立启用，使用可穿透输入的画面遮罩，对显示器背光无改动。

旧配置仍可沿用已保存坐标的日出日落模式。极昼或极夜下无可计算的日出日落时，使用保存的手动色温。[NOAA 日出日落计算](https://gml.noaa.gov/grad/solcalc/solareqns.PDF)

「随系统时间」按本地时钟计算五段渐变，初始值见[作息预设](design/reminder-voice-and-color.md#按本地作息渐变色温)。`display/schedule.py` 负责钟点、后台渐变和旧配置迁移。`ui/color_curve.py` 用五个等距节点编辑各段目标色温，向上拖降低开尔文值，向下拖提高。追赶时钟变化后的目标时，每秒最多变化 50 K，达到当前目标后按分钟取样。

## 验证范围

单元测试使用模拟时间和模拟显示器。Qt 应用集成测试使用 `offscreen` 后端与临时配置。真实显示器的 HDR、热插拔、驱动限幅与异常退出恢复仍需在隔离设备上验收。
