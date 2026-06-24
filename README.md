# 牧场 AI 知识图谱 0-1 建设流程

这个目录已经整理成一个可复跑的知识图谱 demo。原始数据来自 `kg_demo_dataset.xlsx`，新增虚拟数据会生成到 `data/processed`，不覆盖原始 Excel。

## 1. 环境准备

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

编辑 `.env`：

```bash
DEEPSEEK_API_KEY=你的 DeepSeek API Key
DEEPSEEK_MODEL=deepseek-v4-flash
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=password
```

DeepSeek 官方 API 是 OpenAI 兼容格式，`base_url` 使用 `https://api.deepseek.com`。当前推荐模型是 `deepseek-v4-flash` / `deepseek-v4-pro`；旧的 `deepseek-chat` 和 `deepseek-reasoner` 官方标注将在 2026-07-24 15:59 UTC 废弃。

## 2. 定义本体

先确定图谱要表达什么。当前 demo 本体见 `docs/ontology.md`，核心是：

- 节点：牛只、栏舍、摄像头、AI 任务、模型、服务器、员工、粮仓、传感器、体重记录、饲料批次、投喂记录、健康事件、告警、维修记录。
- 关系：牛属于栏舍、摄像头监控栏舍、任务读取摄像头、任务使用模型、任务运行在服务器、体重记录对应牛只、健康事件发生在牛只上、告警影响任务或牛只等。

## 3. 原始 Excel 转 CSV

```bash
python scripts/01_export_excel_to_csv.py
```

输出：`data/raw/*.csv`。

## 4. 增加虚拟数据并生成图谱 CSV

```bash
python scripts/02_augment_dataset.py
```

新增内容包括：

- 2 个栏舍：`B06` 犊牛舍、`B07` 育肥舍。
- 8 头牛：`COW0031` 到 `COW0038`。
- 新摄像头、任务、模型、服务器、员工、传感器。
- 新业务表：饲料批次、投喂记录、健康事件、告警、维修记录。
- 新关系：健康事件到牛只、告警到影响对象、维修记录到设备、投喂到栏舍等。

输出：`data/processed/*.csv`。

## 5. 用 DeepSeek 抽取非结构化巡检文本

`data/raw/inspection_notes.csv` 中放了 4 条虚拟巡检记录。执行：

```bash
python scripts/03_extract_triples_deepseek.py
```

脚本会调用 DeepSeek JSON Output，生成：

- `data/processed/deepseek_triples.json`
- `data/processed/llm_entities.csv`
- `data/processed/llm_relations.csv`

这一步适合处理巡检日志、兽医记录、维修备注、告警描述等非结构化文本。结构化表格本身不必交给大模型，直接按字段映射建图更稳定。

## 6. 启动 Neo4j

如果本机没有 Neo4j，可以用 Docker：

```bash
docker run --name kg-neo4j \
  -p 7474:7474 -p 7687:7687 \
  -e NEO4J_AUTH=neo4j/password \
  -d neo4j:5
```

浏览器打开 `http://localhost:7474`，账号 `neo4j`，密码 `password`。

## 7. 导入图谱

```bash
python scripts/04_build_neo4j.py --clear
```

脚本会：

- 创建唯一约束。
- 导入 `data/processed` 下的节点 CSV。
- 导入 `relations.csv` 和 DeepSeek 抽取的 `llm_relations.csv`。
- 所有节点都会有统一的 `kg_id`，方便跨类型匹配。

## 8. Neo4j 验证查询

查看全图概览：

```cypher
MATCH p=()-[]->()
RETURN p
LIMIT 100;
```

查询 COW0031 所在栏舍和相关告警：

```cypher
MATCH (c:Cow {kg_id:'COW0031'})-[:BELONG_TO]->(b:Barn)
OPTIONAL MATCH (a:Alert)-[:AFFECTS]->(c)
RETURN c.kg_id AS cow, b.name AS barn, collect(a.detail) AS alerts;
```

查询离线摄像头影响了哪些任务：

```cypher
MATCH (cam:Camera {status:'离线'})<-[:READS_CAMERA]-(t:Task)
RETURN cam.kg_id AS camera, cam.location AS location, t.kg_id AS task, t.status AS task_status;
```

查询 B07 的告警和维修：

```cypher
MATCH (b:Barn {kg_id:'B07'})
OPTIONAL MATCH (a:Alert)-[:AFFECTS]->(b)
OPTIONAL MATCH (m:MaintenanceRecord)-[:MAINTAINS]->(:Sensor)-[:INSTALLED_IN]->(b)
RETURN b.name AS barn, collect(DISTINCT a.detail) AS alerts, collect(DISTINCT m.action) AS maintenance_actions;
```

## 9. 用 DeepSeek 做 KGQA

导入 Neo4j 后，可以让 DeepSeek 先生成只读 Cypher，再根据查询结果回答：

```bash
python scripts/05_kgqa_deepseek.py "COW0031在哪个栏舍？有没有告警？"
python scripts/05_kgqa_deepseek.py "离线摄像头影响了哪些任务？"
python scripts/05_kgqa_deepseek.py "B07有哪些告警和维修记录？"
```

脚本内置了只读检查，只允许 `MATCH` 查询，避免大模型误生成写入语句。

## 10. 从 demo 走向真实项目

建议按这个顺序推进：

1. 固定本体：先把节点、关系、主键、字段字典定下来。
2. 数据接入：结构化表格直接映射；非结构化文本用 DeepSeek 抽取。
3. 数据清洗：统一 ID、时间格式、状态枚举、设备名称。
4. 图谱入库：先 Neo4j，后续再考虑 NebulaGraph、JanusGraph 或 RDF。
5. 图谱校验：写 Cypher 检查孤立节点、重复 ID、缺失关系。
6. 问答增强：DeepSeek 负责自然语言到 Cypher 和最终解释，Neo4j 负责事实查询。
7. 上线维护：每天增量导入新体重、告警、巡检、维修、投喂记录。

## 参考

- DeepSeek API Quick Start: https://api-docs.deepseek.com/
- DeepSeek JSON Output: https://api-docs.deepseek.com/guides/json_mode
- DeepSeek Models & Pricing: https://api-docs.deepseek.com/quick_start/pricing
