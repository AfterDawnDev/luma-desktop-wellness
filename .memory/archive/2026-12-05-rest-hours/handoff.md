# 交接入口

休息页复用 `WorkHoursField`，配置 `break_start`、`break_end`、`break_all_day` 独立于喝水。新旧配置缺省时段均为 09:00–22:00。调度器在时段边界重置休息轮次和工作间隔，取消待弹提醒，已开始的休息可以完成。跨午夜保持同一时段。首页在时段外显示「休息提醒时段外」。原生预览在 `build/luma-ui-previews/rest-hours`，新版下次启动生效。
