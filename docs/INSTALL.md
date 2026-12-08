# Luma 安装与使用

适用于 Windows 10 1809 或更新版本和 Windows 11 的 x64 电脑。发布包自带所需的运行库。

## 安装版

1. 如已运行 Luma，先在任务栏右下角托盘菜单选择「退出 Luma」。双击 `Luma-1.1.0-Setup-x64.exe`，安装器会把 Luma 放到你的 Windows 用户目录。
2. 在开始菜单搜索 **Luma** 并打开。
3. 退出程序时，右键任务栏右下方的橘白猫图标，选择「退出 Luma」。卸载时先退出，再到 Windows 设置的「已安装的应用」中选择 Luma。

## 便携版

解压整个 `Luma-1.1.0-Portable-x64.zip`，打开解压出的 `Luma\Luma.exe`。`_internal` 文件夹需和程序放在一起。

## 第一次使用

- 色温默认开启，随 Windows 本地时间渐变。需要原色时可以关闭，Luma 会记住选择。
- 「休息」和「喝水」可分别调整提醒频率和时段，设置会自动保存。「设置」里可以开启随 Windows 登录启动。
- 配置保存在 `%APPDATA%\Luma`，历史和日志保存在 `%LOCALAPPDATA%\Luma`。安装版和便携版使用同一个用户的设置。卸载会保留设置和记录。

## 从源码构建

双击项目根目录的 `Package Luma.cmd`，填写版本号、选择打包格式，再点「开始打包」。结束后可直接打开输出目录。重打同一个版本时，新包写入 `dist` 下带短后缀的目录。打包日志保存在 `build`。

在已创建项目 `.venv` 的 Windows x64 环境运行 `packaging/build-windows.ps1`。打包工具默认放在项目内的 `build/tools`，也可用 `-BuildTools` 指定。该目录需要通过 PyPI 安装到 `pyinstaller-tools` 的 PyInstaller 6.22.3、解压到 `nsis` 的 NSIS 3.13，以及 `licenses` 中随包分发的许可文本。构建成果输出到 `dist/v<版本号>`。第三方组件版本和来源见项目根目录的 `THIRD_PARTY_NOTICES.md`。
