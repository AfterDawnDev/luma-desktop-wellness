# 当前验证

- 本地安装包和便携 ZIP 与 `dist/v1.0.0/SHA256SUMS.txt` 中的 SHA-256 一致。81 项离屏回归、托盘与两包独立启动的原始验证记录在[上一任务归档](../archive/2026-12-03-windows-v1-release/verify.md)。
- Git Credential Manager 2.8.0 已在本机启用。浏览器授权后，目标账号出现在凭证列表中，关闭交互提示后 `git ls-remote --symref origin HEAD` 成功。
- 远端仓库经 API 确认为私有。发布副本的 81 项文件名单与允许范围一致，暂存区检查通过。远端 `main` 与 `v1.0` 均收到提交 `0191745`。
- GitHub Release 读取验证为已发布，安装包、便携 ZIP、SHA-256 清单三件附件均存在且远端 SHA-256 与本地一致。
- 更名后核对了私有仓库归属和同一个 Release，三件附件均存在。开发仓库和发布副本使用新 `origin`，无交互读取 `refs/tags/v1.0` 得到 `0191745`。
