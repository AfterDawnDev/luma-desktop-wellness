# Luma Desktop Wellness

Desktop Wellness Companion

A calmer rhythm for your everyday work.

Luma 是面向 Windows 10/11 的轻量桌面健康助手。当前基础版可以打开窗口、驻留托盘并记住启动偏好。休息、喝水、活动和色温控制属于后续开发阶段。

## 在 Windows 上运行基础版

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

配置位于 `%APPDATA%\Luma\config.json`，运行日志位于 `%LOCALAPPDATA%\Luma\logs\luma.log`。日后记录将使用 `%LOCALAPPDATA%\Luma\data\luma.db`。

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
