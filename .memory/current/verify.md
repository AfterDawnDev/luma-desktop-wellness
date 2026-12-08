# 当前验证

- 测试：111 项无窗口测试通过（命令 `python -B -m unittest discover`，`QT_QPA_PLATFORM=offscreen`）。
  - 90 项为 v1.1 基线。
  - 14 项 `tests/test_updater.py`：版本解析与比较、发布信息解析、缺少安装包、网络失败文案、下载与校验、校验失败删除、等待退出脚本、版本号与 pyproject 一致。
  - 6 项 `tests/test_update_runtime.py`：无新版本、发现新版本显示按钮、检查失败提示、开发模式无安装目录、拒绝确认后不安装、初始版本文案。
- 构建：`dist\v1.2.0` 产出 `Luma-1.2.0-Setup-x64.exe`、`Luma-1.2.0-Portable-x64.zip`、`SHA256SUMS.txt`、`verify-and-run.cmd`；`Luma.exe` 与 setup 的版本资源均为 1.2.0。
- 校验脚本：用 setup 实测 `verify-and-run.cmd` 的取哈希与比对逻辑，`expected == actual`，`match=True`（未实际启动安装器，避免再次触发 SmartScreen）。
- 更新兜底：静默安装失败时脚本会以向导方式重新打开安装器，测试覆盖了生成内容。
- NSIS：脚本以 `/INPUTCHARSET UTF8` 编译通过；中文路径页与提示可正常编译。
- 真实网络：`Updater(current=(1,2,0)).check()` 返回 `None`（GitHub 最新为 v1.1），说明 API 可访问且版本比较正确。
- 未验证：安装器目录页的交互行为、静默安装覆盖旧目录、从 1.1 升到 1.2 的完整更新链路。首次自动化试装被 SmartScreen 弹窗阻塞，需人工点一次「仍要运行」。本机目前没有任何 Luma 安装（注册表无 `com.luma.desktop`），所以升级沿用旧目录这条路径要装过 v1.1 才能验证。
