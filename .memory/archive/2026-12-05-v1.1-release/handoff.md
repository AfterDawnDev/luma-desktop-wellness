# 交接入口

`dist/v1.1.0` 存放 Windows x64 安装包、便携 ZIP、更新说明与 SHA-256 清单。PyInstaller 构建成功后，沙箱阻止了 NSIS 启动，复用已构建目录在允许环境下完成安装包，未重复编译。解压后便携版通过独立数据目录启动和数据库检查。

本地 Git 发布副本 `build/github-release/source` 包含提交 `97a50f4` 和标签 `v1.1`，相对于 origin/main 领先一笔。项目根仓库和内存继续留在本地。更新说明在 `CHANGELOG.md`。

GitHub 更新方案评估：手动检查稳定 Release，比对版本，确认后下载校验并运行安装器。私有 Release 需要访问凭证，可用独立公开发行仓库分发包，保持源码私有。
