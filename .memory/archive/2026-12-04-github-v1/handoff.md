# 交接入口

Luma v1.0 已发布至[私有 GitHub 仓库](https://github.com/AfterDawnDev/luma-desktop-wellness)。`main` 和 `v1.0` 发布时指向提交 `0191745`。[Release](https://github.com/AfterDawnDev/luma-desktop-wellness/releases/tag/v1.0) 提供安装包、便携 ZIP 和 SHA-256 清单。应用文件版本为 1.0.0，与 `dist/v1.0.0` 产物一致。开发仓库及发布副本的 `origin` 均使用 AfterDawnDev 地址，现有凭证可复用。

后续使用 `build/github-release/source` 这个已跟踪 `origin/main` 的发布副本承载远端历史。从工作树拷贝核验过的发布文件，再提交、打版本标签并上传 Release 附件。主项目历史包含内部 `.memory/`，保留在本地。Windows Git Credential Manager 登录已验证。

构建与测试细节见[上一任务归档](../archive/2026-12-03-windows-v1-release/handoff.md)。
