# 第三方说明

| 组件 | 用途 | 许可证来源 |
| --- | --- | --- |
| Python 3.12.10 | 运行时 | [Python 许可证](https://docs.python.org/release/3.12.10/license.html) |
| PySide6 Essentials、Shiboken6 与 Qt 6.10.2 | 界面、托盘及本地进程通信 | [Qt for Python 许可证](https://doc.qt.io/qtforpython-6/licenses.html) |
| PyInstaller 6.22.3 | Windows 应用引导程序 | [许可证和发行例外](https://pyinstaller.org/en/stable/license.html) |
| NSIS 3.13 | Windows 安装与卸载程序 | [NSIS 许可证](https://nsis.sourceforge.io/License) |

Windows 发布包中的 Qt、PySide6 和 Shiboken6 动态库采用 LGPL 3.0。可使用相同 ABI（即二进制接口）的兼容库替换程序目录 `_internal` 内的相应库。发布包的 `licenses` 目录包含许可证原文。

- Qt 6.10.2 原始码与组件版权声明。 [Qt 6.10.2 源码](https://download.qt.io/archive/qt/6.10/6.10.2/single/) · [Qt 6.10 第三方组件](https://doc.qt.io/qt-6.10/licenses-used-in-qt.html)
- PySide6 和 Shiboken6 6.10.2 原始码。 [Qt for Python 6.10.2 源码](https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.10.2-src/)

基础版参考了 OpenCareEyes 的托盘及生命周期行为。其余项目的来源与许可已记录在 [技术调研](docs/TECHNICAL_RESEARCH.md)。
