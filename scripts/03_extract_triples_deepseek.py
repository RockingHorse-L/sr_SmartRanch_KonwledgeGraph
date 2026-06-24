from __future__ import annotations

import argparse
import csv
import json
import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI


SYSTEM_PROMPT = """
你是农业牧场知识图谱信息抽取器。请只输出 json。
从用户给出的巡检文本中抽取实体和关系。

允许的实体类型：
Cow, Barn, Camera, Task, AIModel, Server, Employee, GrainBin, Sensor,
WeightRecord, FeedBatch, FeedingRecord, HealthEvent, Alert, MaintenanceRecord

允许的关系类型：
BELONG_TO, MONITORS, READS_CAMERA, USES_MODEL, RUNS_ON, INSTALLED_IN,
MANAGED_BY, RESPONSIBLE_FOR, CHECKS, MAINTAINS, FEEDS_BARN, USES_FEED,
EXECUTED_BY, OCCURRED_ON, HANDLED_BY, RAISED_BY, AFFECTS, RECORDED_FOR, MENTIONS

输出格式示例：
{
  "entities": [
    {"id": "COW0033", "type": "Cow", "name": "COW0033", "properties": {"evidence": "文本证据"}}
  ],
  "relations": [
    {"source_id": "HE001", "relation": "OCCURRED_ON", "target_id": "COW0033", "properties": {"evidence": "文本证据"}}
  ]
}
"""


def call_deepseek(client: OpenAI, model: str, text: str) -> dict:
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"请从下面文本抽取知识图谱三元组，输出 json：\n{text}"},
        ],
        response_format={"type": "json_object"},
        temperature=0,
        max_tokens=2000,
    )
    content = response.choices[0].message.content or "{}"
    return json.loads(content)


def main() -> None:
    parser = argparse.ArgumentParser(description="Use DeepSeek API to extract entities and relations from inspection notes.")
    parser.add_argument("--input", default="data/raw/inspection_notes.csv", type=Path)
    parser.add_argument("--output-dir", default="data/processed", type=Path)
    args = parser.parse_args()

    load_dotenv()
    api_key = os.getenv("DEEPSEEK_API_KEY")
    model = os.getenv("DEEPSEEK_MODEL", "deepseek-v4-flash")
    if not api_key:
        raise SystemExit("DEEPSEEK_API_KEY is missing. Copy .env.example to .env and fill your key.")

    client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")
    args.output_dir.mkdir(parents=True, exist_ok=True)

    all_entities: list[dict] = []
    all_relations: list[dict] = []
    raw_outputs: list[dict] = []

    with args.input.open("r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            extracted = call_deepseek(client, model, row["text"])
            raw_outputs.append({"note_id": row["note_id"], "extracted": extracted})
            for entity in extracted.get("entities", []):
                props = entity.get("properties", {})
                props["source_note_id"] = row["note_id"]
                all_entities.append(
                    {
                        "entity_id": entity.get("id", ""),
                        "type": entity.get("type", ""),
                        "name": entity.get("name", entity.get("id", "")),
                        "properties": json.dumps(props, ensure_ascii=False),
                    }
                )
            for relation in extracted.get("relations", []):
                props = relation.get("properties", {})
                props["source_note_id"] = row["note_id"]
                all_relations.append(
                    {
                        "source_id": relation.get("source_id", ""),
                        "relation": relation.get("relation", ""),
                        "target_id": relation.get("target_id", ""),
                        "properties": json.dumps(props, ensure_ascii=False),
                    }
                )

    (args.output_dir / "deepseek_triples.json").write_text(
        json.dumps(raw_outputs, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    with (args.output_dir / "llm_entities.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["entity_id", "type", "name", "properties"])
        writer.writeheader()
        writer.writerows(all_entities)

    with (args.output_dir / "llm_relations.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["source_id", "relation", "target_id", "properties"])
        writer.writeheader()
        writer.writerows(all_relations)

    print(f"extracted {len(all_entities)} entities and {len(all_relations)} relations")


if __name__ == "__main__":
    main()
