from __future__ import annotations

import argparse
import json
import os
import re

from dotenv import load_dotenv
from neo4j import GraphDatabase
from openai import OpenAI


SCHEMA_SUMMARY = """
节点：
Barn(栏舍), Cow(牛), Camera(摄像头), Task(AI任务), AIModel(模型), Server(服务器),
Employee(员工), GrainBin(粮仓), Sensor(传感器), WeightRecord(体重记录),
FeedBatch(饲料批次), FeedingRecord(投喂记录), HealthEvent(健康事件),
Alert(告警), MaintenanceRecord(维修记录)

常用关系：
(Cow)-[:BELONG_TO]->(Barn)
(Camera)-[:MONITORS]->(Barn)
(Task)-[:READS_CAMERA]->(Camera)
(Task)-[:USES_MODEL]->(AIModel)
(Task)-[:RUNS_ON]->(Server)
(Sensor)-[:INSTALLED_IN]->(Barn/GrainBin)
(WeightRecord)-[:RECORDED_FOR]->(Cow)
(Employee)-[:RESPONSIBLE_FOR]->(Barn)
(HealthEvent)-[:OCCURRED_ON]->(Cow)
(HealthEvent)-[:HANDLED_BY]->(Employee)
(Alert)-[:RAISED_BY]->(...)
(Alert)-[:AFFECTS]->(...)
(MaintenanceRecord)-[:MAINTAINS]->(...)
(MaintenanceRecord)-[:PERFORMED_BY]->(Employee)
所有节点都有 kg_id 属性。
"""


def generate_cypher(client: OpenAI, model: str, question: str) -> str:
    prompt = f"""
你是 Neo4j Cypher 生成器。只输出 json，格式为 {{"cypher": "...", "reason": "..."}}。
只能生成只读 MATCH 查询，不允许 CREATE、MERGE、DELETE、SET、CALL、LOAD CSV。
图谱 schema：
{SCHEMA_SUMMARY}

用户问题：{question}
"""
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": "你只输出 json。"},
            {"role": "user", "content": prompt},
        ],
        response_format={"type": "json_object"},
        temperature=0,
        max_tokens=1200,
    )
    data = json.loads(response.choices[0].message.content or "{}")
    return data.get("cypher", "")


def assert_readonly(cypher: str) -> None:
    compact = re.sub(r"\s+", " ", cypher.strip()).upper()
    if not compact.startswith("MATCH "):
        raise ValueError(f"Only MATCH queries are allowed. Got: {cypher}")
    blocked = [" CREATE ", " MERGE ", " DELETE ", " DETACH ", " SET ", " CALL ", " LOAD ", " DROP ", " REMOVE "]
    if any(token in f" {compact} " for token in blocked):
        raise ValueError(f"Unsafe Cypher blocked: {cypher}")


def answer_question(client: OpenAI, model: str, question: str, rows: list[dict]) -> str:
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": "你是牧场知识图谱问答助手。根据查询结果用中文简洁回答，不编造。"},
            {"role": "user", "content": f"问题：{question}\nNeo4j 查询结果：\n{json.dumps(rows, ensure_ascii=False, indent=2)}"},
        ],
        temperature=0.2,
    )
    return response.choices[0].message.content or ""


def main() -> None:
    parser = argparse.ArgumentParser(description="Ask KG questions with DeepSeek-generated read-only Cypher.")
    parser.add_argument("question")
    args = parser.parse_args()

    load_dotenv()
    api_key = os.getenv("DEEPSEEK_API_KEY")
    model = os.getenv("DEEPSEEK_MODEL", "deepseek-v4-flash")
    if not api_key:
        raise SystemExit("DEEPSEEK_API_KEY is missing. Copy .env.example to .env and fill your key.")

    neo4j_uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    neo4j_user = os.getenv("NEO4J_USER", "neo4j")
    neo4j_password = os.getenv("NEO4J_PASSWORD", "password")

    client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")
    cypher = generate_cypher(client, model, args.question)
    assert_readonly(cypher)

    driver = GraphDatabase.driver(neo4j_uri, auth=(neo4j_user, neo4j_password))
    with driver.session() as session:
        result = session.run(cypher)
        rows = [record.data() for record in result]
    driver.close()

    print("Generated Cypher:")
    print(cypher)
    print("\nAnswer:")
    print(answer_question(client, model, args.question, rows))


if __name__ == "__main__":
    main()
