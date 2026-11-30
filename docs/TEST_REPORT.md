# Luma 测试报告

## 2026-11-30 · 第三阶段

在 Windows 上使用 Python 3.12 和 PySide6 Essentials 6.10.2 运行。38 项自动化测试全部通过。依赖检查通过，项目文本均为 UTF-8 无 BOM。

| 范围 | 已验证 |
| --- | --- |
| 休息与喝水 | 默认参数、跨夜时段、计时、长休息优先、合并、按项延期、空闲及全屏抑制、睡眠和时钟跳变 |
| 配置与历史 | 旧配置默认值、写入失败保留文件、损坏文件保护、完成次数与重开数据库、数据库版本保护 |
| Qt 集成 | 单个提醒窗口处理休息和喝水、休息倒计时完成后入库、窗口缩到托盘、第二次启动唤回、退出释放实例锁 |
| 色温模拟 | 多显示器分别写入和恢复、HDR 和镜像保护、驱动假成功识别、外部调色保护、设备断开恢复、崩溃留存与恢复入口、只读能力查询 |
| 日出日落 | 北京日期换算、极夜回退 |

测试用模拟时间、模拟显示器和临时数据目录。Qt 以无窗口模式启动。在受限环境中，跨进程测试需要允许使用 Windows 本地命名管道。

```powershell
$env:PYTHONPATH = Join-Path (Get-Location) 'src'
$env:QT_QPA_PLATFORM = 'offscreen'
.\.venv\Scripts\python.exe -B -m unittest discover -v
Remove-Item Env:QT_QPA_PLATFORM
```

真实 Windows 通知场景、不同显卡驱动的可用色温范围、HDR 切换、显示器热插拔、异常退出的实际恢复及长时间运行，留待隔离 Windows 环境验收。
