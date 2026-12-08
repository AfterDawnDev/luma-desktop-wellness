# 当前待办

- [x] 切分支 `feat/v1.2-installer-updater` 并提交 v1.1 基线（`1bcaaca`）。
- [x] B1 安装器：自定义目录页、自动补 `luma-desktop-wellness`、`InstallLocation`、静默 `/D=`、升级沿用旧目录。
- [x] B2 更新核心：`core/updater.py`（版本比较、GitHub 发布、SHA256 校验、等待退出后静默安装）。
- [x] B3 界面：设置页「更新」卡片、检查与安装按钮、工作线程。
- [x] B4 版本与文档：1.2.0、CHANGELOG、INSTALL、README、ARCHITECTURE。
- [x] 109 项无窗口测试通过；构建 `dist\v1.2.0`。
- [ ] 交互式试装并确认路径行为。
- [ ] 提交改动、打 `v1.2` 标签、发布 Release。
- [ ] 装机后验证「检查更新」显示「已是最新版本」。
