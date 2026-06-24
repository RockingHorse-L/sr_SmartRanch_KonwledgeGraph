# 牧场 AI 知识图谱本体草案

## 目标

这个 demo 的目标是把“养殖对象、栏舍、AI 摄像头任务、设备运维、健康事件、饲喂、粮仓传感器”连成一张可查询、可问答、可扩展的知识图谱。

## 节点类型

| Label | 含义 | 主键 |
| --- | --- | --- |
| Cow | 牛只 | cow_id |
| Barn | 栏舍 | barn_id |
| Camera | 摄像头 | camera_id |
| Task | AI 识别任务 | task_id |
| AIModel | AI 模型 | model_id |
| Server | 推理/训练服务器 | server_id |
| Employee | 员工 | employee_id |
| GrainBin | 粮仓 | bin_id |
| Sensor | 传感器 | sensor_id |
| WeightRecord | 体重记录 | record_id |
| FeedBatch | 饲料批次 | batch_id |
| FeedingRecord | 投喂记录 | feeding_id |
| HealthEvent | 健康事件 | event_id |
| Alert | 告警 | alert_id |
| MaintenanceRecord | 维修记录 | maintenance_id |

## 关系类型

| 关系 | 方向 | 含义 |
| --- | --- | --- |
| BELONG_TO | Cow -> Barn | 牛只所在栏舍 |
| MONITORS | Camera -> Barn | 摄像头监控栏舍 |
| READS_CAMERA | Task -> Camera | 任务读取摄像头 |
| USES_MODEL | Task -> AIModel | 任务使用模型 |
| RUNS_ON | Task -> Server | 任务运行在服务器上 |
| INSTALLED_IN | Sensor -> Barn/GrainBin | 传感器安装位置 |
| RECORDED_FOR | WeightRecord -> Cow | 体重记录对应牛只 |
| RESPONSIBLE_FOR | Employee -> Barn | 员工负责栏舍 |
| CHECKS | Employee -> Barn | 兽医巡查栏舍 |
| MAINTAINS | Employee/MaintenanceRecord -> Equipment | 维护设备或模型 |
| FEEDS_BARN | FeedingRecord -> Barn | 投喂记录对应栏舍 |
| USES_FEED | FeedingRecord -> FeedBatch | 投喂使用饲料批次 |
| EXECUTED_BY | FeedingRecord -> Employee | 投喂执行人 |
| OCCURRED_ON | HealthEvent -> Cow | 健康事件发生在牛只上 |
| HANDLED_BY | HealthEvent -> Employee | 健康事件处理人 |
| RAISED_BY | Alert -> Source | 告警来源 |
| AFFECTS | Alert -> Target | 告警影响对象 |

## 可回答的问题

- COW0033 当前在哪个栏舍？最近有哪些健康事件？
- 哪些离线摄像头影响了盘点任务？
- B07 的告警、维修和责任人是谁？
- COW0031 最近体重变化如何？是否有采食异常告警？
- 哪些任务运行在 SRV03 上，使用了哪些模型？
