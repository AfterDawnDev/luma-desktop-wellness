# Luma Desktop Wellness

Desktop Wellness Companion

A calmer rhythm for your everyday work.

Luma 是面向 Windows 10/11 的轻量桌面健康助手。这一版提供休息、喝水提醒、每日完成记录，以及可选择启用的色温与软件调暗。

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

窗口标题显示「Luma」。关闭或最小化窗口后，在任务栏右下角的托盘点击蓝色光环图标，即可重新打开窗口。再次启动也会打开同一个窗口。要完全结束程序，可以在托盘菜单或窗口中选择「退出 Luma」。

## 提醒与显示

- **Break**。默认每工作 20 分钟提醒休息 20 秒，累计工作 60 分钟时安排 5 分钟长休息。可以开始、稍后或跳过。
- **Hydration**。默认在 09:00–22:00 内每 45 分钟提醒，点击「完成」后重新计时。每天八次是应用内的记录目标。开始与结束时间相同时，表示全天提醒。
- **Overview**。查看下次提醒和当日完成次数。离开键盘或鼠标超过两分钟会暂停计时。全屏或演示期间暂缓弹出。临近到期的提醒共用一个窗口。
- **Display**。先设置色温范围，再勾选「本次运行启用色温」。自动模式需要手动填写经纬度，日出日落在本机计算。软件调暗有独立开关。发现冲突、HDR 或设备异常时，页面会提示原因。查看 [显示边界和恢复流程](docs/ARCHITECTURE.md)。

配置位于 `%APPDATA%\Luma\config.json`，提醒记录位于 `%LOCALAPPDATA%\Luma\data\luma.db`，运行日志位于 `%LOCALAPPDATA%\Luma\logs\luma.log`。

## 运行自动化测试

在项目目录打开 PowerShell。测试用临时目录验证配置和进程通信，Qt 界面在后台运行。

```powershell
$env:PYTHONPATH = Join-Path (Get-Location) 'src'
.\.venv\Scripts\python.exe -B -m unittest discover -v
```

## 版本记录

在项目目录运行 `git log --oneline -5` 可以查看最近五个版本记录。当前仓库在本机使用 `main` 主分支。

## 许可

Luma 源码采用 Apache-2.0。依赖与参考项目见 [第三方说明](THIRD_PARTY_NOTICES.md)。
