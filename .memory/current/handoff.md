# 交接入口（v1.2）

## 一句话现状

v1.2 的安装器与应用内更新已实现并构建，109 项无窗口测试通过。分支 `feat/v1.2-installer-updater` 基于 `1bcaaca`，尚未提交本批改动。剩交互式试装与发布。

## 本批改动

| 文件 | 作用 |
| --- | --- |
| `packaging/Luma.nsi` | 目录页：选父目录后自动补 `luma-desktop-wellness` 并显示最终路径；已有安装沿用原目录；写 `InstallLocation`；静默 `/D=`；完成页可启动程序 |
| `packaging/build-windows.ps1` | 给 makensis 加 `/INPUTCHARSET UTF8`（脚本含中文） |
| `core/updater.py` | 版本解析与比较、GitHub 最新发布、SHA256 校验、等待退出后静默安装的批处理 |
| `core/update_runtime.py` | 工作线程执行检查与下载，结果回到窗口，安装启动后发 `installing` |
| `ui/window.py` | 设置页「更新」卡片：当前版本、状态、检查更新、安装 x.y.z |
| `core/application.py` | 接线：`Updater(paths.local / "updates")`、`UpdateRuntime`、`installing → app.quit` |
| `__init__.py` / `pyproject.toml` | 版本 1.2.0（测试保证两处一致） |
| `CHANGELOG.md`、`docs/INSTALL.md`、`README.md`、`docs/ARCHITECTURE.md` | v1.2 说明 |

## 关键设计

- 更新只覆盖安装版：`install_directory()` 在未打包时返回 `None`，界面提示「开发运行没有安装目录」；便携版请手动替换。
- 校验强制：没有 `SHA256SUMS.txt` 或摘要不符就中止并删除下载文件。
- 安装时机：先下载并校验，再写一个等待 `Luma.exe` 退出的 `.cmd`，由它以 `/S /D=<原目录>` 启动安装器，最后应用退出。
- 安装器对已有安装不做后缀追加，避免 v1.1（装在 `...\Programs\Luma`）被升级成嵌套目录。

## 环境注意

- 未签名安装包会触发 SmartScreen；自动化 `/S` 安装会卡在弹窗直到有人点击。试装要人工点一次「更多信息 → 仍要运行」，脚本里若再次挂住先查 `smartscreen` 进程。
- 构建脚本是 `.ps1`，本机执行策略会拦，需 `-ExecutionPolicy Bypass -File`。
- `makensis` 必须带 `/INPUTCHARSET UTF8`。
- 打包需要 `build\tools`（PyInstaller 6.22.3、NSIS 3.13、licenses），已就绪。

## 下一步

1. 交互式试装 `dist\v1.2.0\Luma-1.2.0-Setup-x64.exe`，确认路径页与最终目录。
2. 提交本批改动，打 `v1.2` 标签，发布三个附件。
3. 装机版点「检查更新」，未发新版时应显示「已是最新版本」。
4. 可选：代码签名消除 SmartScreen；更新进度提示。
