# Luma Desktop Wellness

Desktop Wellness Companion

A calmer rhythm for your everyday work.

Luma 是面向 Windows 10/11 的轻量桌面健康助手，提供休息与喝水提醒、今日与最近七天的完成记录、色温与软件调暗、可选的开机启动，以及应用内更新。

使用发布包请看[安装与使用](docs/INSTALL.md)。从源码运行和开发请参照下面的步骤。

## 在 Windows 上运行

需要 64 位 Python 3.11 或更新版本。Qt 6.10 对 x64 Windows 10 的最低要求为 1809。[Qt 支持的 Windows 版本](https://doc.qt.io/qt-6.10/windows.html)

如果本机的 `.venv` 已由 Codex 安装好，可以直接运行下面第二段。其他开发环境请先在项目根目录打开 PowerShell，建立并安装项目专用环境。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
```

从项目根目录运行源码。

```powershell
$env:PYTHONPATH = Join-Path (Get-Location) 'src'
.\.venv\Scripts\python.exe -B -m luma_desktop
```

窗口标题显示「Luma」。关闭或最小化窗口后，左键点击任务栏右下角的橘白猫图标即可重新打开窗口。右键菜单提供「打开 Luma」和「退出 Luma」。「设置」也可以退出程序。再次启动会打开同一个窗口。

## 提醒与显示

休息和喝水设置修改后自动保存。

- **休息**。新配置默认每工作 30 分钟休息 1 分钟，默认提醒时段为 09:00–22:00，可单独调整或设为全天。开启「长休息」可以把每轮第几次提醒设为长休息，和普通休息共用同一个间隔。例如间隔 20 分钟、每轮第 3 次为长休息，前两次普通休息，第 3 次长休息。提醒可以开始、稍后或跳过。
- **喝水**。默认在 09:00–22:00 内每 45 分钟提醒，点击「喝完了」后重新计时。每天八次是记录目标。点击时间即可调整提醒时段。开启「全天」会记住原时段，下次关闭即可恢复。跨午夜的结束时间标为「次日」。
- **首页**。圆环按秒显示下次休息时间和本次休息剩余时间。旁边可查看下次喝水与今日记录。底部可以预览色温曲线、切换色温、暂停或恢复提醒。离开键盘或鼠标超过两分钟会暂停计时。全屏或演示期间暂缓弹出。临近到期的提醒共用一个窗口。
- **统计**。查看今天和最近七天的完成次数，历史活动完成次数计入休息。完成率的分母是已响应的提醒次数（完成、跳过、稍后），没有响应过的日子显示「暂无记录」。
- **设置**。可以选择启动时收起托盘，以及登录 Windows 后自动启动。开机启动写入当前用户的启动项，不需要管理员权限，随时可以关闭。页面底部显示当前版本，可以检查 GitHub 上的新版本并一键安装更新。
- **显示**。色温默认开启，随 Windows 本地时间平滑调节。手动关闭后会记住选择，首页和显示页隐藏读数。五段曲线可在 3500–6500 K 内拖动，向上更暖，向下接近屏幕原色，松手自动保存。「手动调节」可选固定色温，「恢复默认」回到系统作息，夜间为 4000 K。驱动拒绝目标时，显示页会提示当前确认的档位。「设置」里可以独立启用软件调暗。查看 [显示边界和恢复流程](docs/ARCHITECTURE.md)。

配置位于 `%APPDATA%\Luma\config.json`，提醒记录位于 `%LOCALAPPDATA%\Luma\data\luma.db`，运行日志位于 `%LOCALAPPDATA%\Luma\logs\luma.log`。

## 运行自动化测试

在项目目录打开 PowerShell。测试用临时目录验证配置和进程通信，Qt 界面在后台运行。

```powershell
$env:PYTHONPATH = Join-Path (Get-Location) 'src'
$env:QT_QPA_PLATFORM = 'offscreen'
.\.venv\Scripts\python.exe -B -m unittest discover -v
Remove-Item Env:QT_QPA_PLATFORM
```

## 版本记录

在项目目录运行 `git log --oneline -5` 可以查看最近五个版本记录。当前仓库在本机使用 `main` 主分支。

## 许可

Luma 源码采用 Apache-2.0。依赖与参考项目见 [第三方说明](THIRD_PARTY_NOTICES.md)。
