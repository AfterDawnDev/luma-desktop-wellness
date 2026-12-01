# Luma 技术架构

## 应用结构

入口 `luma_desktop.__main__` 创建 Qt 应用与 Windows 应用标识。`core/application.py` 管理单实例、托盘、配置和服务的启停。`ui/` 展示状态和接受操作，平台调用留在 `platform/`。

开机启动由 `platform/windows_startup.py` 处理，读写当前用户的 `Run` 项，不需要管理员权限。配置里的开关是用户意图，启动时按它校正一次：源码运行时写 `pythonw` 加模块参数，打包后写可执行文件路径；路径变化会重写，关闭则删除条目。注册表访问可注入，测试用内存实现而不是真实启动项。

界面样式集中在 `ui/theme.py`，启动时应用一次，颜色取自产品需求里的品牌色。勾选框的对勾来自 `ui/assets/check.svg`，通过 `package-data` 随包分发。

`ui/page.py` 提供统一的页面外壳：标题、一句说明和内容区，以及白底圆角卡片容器。窗口默认 900×640，最小 780×560；顶部是图标与产品名，左侧侧栏不显示滚动条，页面顺序为 Overview、Display、Break、Hydration、Activity、Insights、Settings，底部左侧显示状态、右侧是退出按钮。内容较短的页面用卡片左对齐并留白，需要铺满的页面（Display、Insights）显式传 `fill=True`。

首页 `ui/overview_page.py` 用五行标签展示当前色温、下次休息、下次喝水、下次活动和今日完成，下面放色温快捷开关与暂停开关。运行时每次刷新只更新变化的文字；色温开关与 Display 页、托盘菜单三处状态互相同步，回写时屏蔽信号，避免来回触发。

提醒周期由 `reminders/scheduler.py` 计算。运行时使用一个 Qt 定时器采样键鼠空闲、免打扰和本地时间。调度器比较稳定的经过时间和本地时间，避免休眠、手动改时钟或定时器长期卡顿后补弹一堆提醒。还会监听 Windows 的休眠、唤醒和系统时钟通知。[Windows 电源通知](https://learn.microsoft.com/en-us/windows/win32/power/wm-powerbroadcast)

活动提醒（久坐、起身、拉伸）与休息、喝水共用同一个调度器和同一个提醒窗口，默认间隔 50 分钟，可独立启停，提示文案在起身走动和拉伸之间轮换。它不设工作时段，与休息一样按空闲、免打扰和睡眠暂停，不为它单开循环计时器。

提醒在八秒内合并。长休息与短休息同批到期时，优先显示长休息。每个动作写入 SQLite，只有「完成」计入完成次数。配置采用版本化 JSON 和原子写入，已有第一版配置缺少新增字段时会使用默认值。

Insights 从同一张 `reminder_events` 表按 `local_day` 聚合出完成与已响应次数，页面展示今天和最近七天。完成率的分母是已响应次数（完成、跳过、稍后），没有响应过的日子显示「暂无记录」，不做健康评分。

## 显示边界和恢复流程

原生 Gamma 控制仅在用户为本次运行开启后工作。Luma 先辨认显示器与色彩状态，把原始曲线及即将写入的曲线保存到 `%LOCALAPPDATA%\Luma\recovery\display-session.json`，再写入并读回核对。设置通过工作线程串行执行。

HDR、高级色彩、身份无法核验和镜像显示路径都可能导致 Luma 停用色温。显示温度是调节目标，实际白点受显示器本身影响。Windows 允许系统或其他应用覆盖 Gamma，有些驱动也可能拒绝请求，甚至在没有改变画面时报告成功。[Microsoft Gamma API 说明](https://learn.microsoft.com/en-us/windows/win32/api/wingdi/nf-wingdi-setdevicegammaramp)

退出或关闭色温时，Luma 尝试恢复仍归它控制的曲线。异常退出后，打开 **Display**，点击「尝试恢复 Luma 的色温改动」。如果显示器已拔掉、切换到 HDR，或当前曲线与记录不符，应用会保留记录并说明原因。软件调暗用可穿透输入的画面遮罩，对显示器背光无改动。

自动色温用手动填写的坐标离线估算日出日落。极昼或极夜下无可计算的日出日落时，使用保存的手动色温。[NOAA 日出日落计算](https://gml.noaa.gov/grad/solcalc/solareqns.PDF)

## 验证范围

单元测试使用模拟时间和模拟显示器。Qt 应用集成测试使用 `offscreen` 后端与临时配置。真实显示器的 HDR、热插拔、驱动限幅与异常退出恢复仍需在隔离设备上验收。
