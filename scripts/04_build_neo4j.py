from __future__ import annotations

import argparse
import csv
import json
import os
import re
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from neo4j import GraphDatabase


NODE_TABLES = {
    "barns": ("Barn", "barn_id"),
    "cows": ("Cow", "cow_id"),
    "cameras": ("Camera", "camera_id"),
    "tasks": ("Task", "task_id"),
    "models": ("AIModel", "model_id"),
    "servers": ("Server", "server_id"),
    "employees": ("Employee", "employee_id"),
    "grain_bins": ("GrainBin", "bin_id"),
    "sensors": ("Sensor", "sensor_id"),
    "weight_records": ("WeightRecord", "record_id"),
    "feed_batches": ("FeedBatch", "batch_id"),
    "feeding_records": ("FeedingRecord", "feeding_id"),
    "health_events": ("HealthEvent", "event_id"),
    "alerts": ("Alert", "alert_id"),
    "maintenance_records": ("MaintenanceRecord", "maintenance_id"),
}

NAME_PATTERN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def parse_value(value: str) -> Any:
    value = value.strip()
    if value == "":
        return None
    try:
        if "." in value:
            return float(value)
        return int(value)
    except ValueError:
        return value


def read_csv(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def safe_name(name: str) -> str:
    if not NAME_PATTERN.match(name):
        raise ValueError(f"Unsafe Neo4j label or relation name: {name}")
    return name


def create_constraints(tx) -> None:
    for label, _ in NODE_TABLES.values():
        tx.run(f"CREATE CONSTRAINT {label.lower()}_kg_id IF NOT EXISTS FOR (n:{label}) REQUIRE n.kg_id IS UNIQUE")


def merge_nodes(tx, label: str, id_field: str, rows: list[dict]) -> int:
    label = safe_name(label)
    count = 0
    for row in rows:
        kg_id = str(row.get(id_field, "")).strip()
        if not kg_id:
            continue
        props = {k: parse_value(str(v)) for k, v in row.items() if v is not None and str(v).strip() != ""}
        props["kg_id"] = kg_id
        tx.run(f"MERGE (n:{label} {{kg_id: $kg_id}}) SET n += $props", kg_id=kg_id, props=props)
        count += 1
    return count


def merge_llm_entities(tx, rows: list[dict]) -> int:
    count = 0
    for row in rows:
        label = row.get("type", "").strip()
        kg_id = row.get("entity_id", "").strip()
        if not label or not kg_id:
            continue
        label = safe_name(label)
        props = {"kg_id": kg_id, "name": row.get("name", kg_id), "source": "deepseek"}
        try:
            props.update(json.loads(row.get("properties", "{}") or "{}"))
        except json.JSONDecodeError:
            props["raw_properties"] = row.get("properties", "")
        tx.run(f"MERGE (n:{label} {{kg_id: $kg_id}}) SET n += $props", kg_id=kg_id, props=props)
        count += 1
    return count


def merge_relations(tx, rows: list[dict]) -> int:
    count = 0
    for row in rows:
        source_id = str(row.get("source_id", "")).strip()
        target_id = str(row.get("target_id", "")).strip()
        relation = str(row.get("relation", "")).strip()
        if not source_id or not target_id or not relation:
            continue
        relation = safe_name(relation)
        props: dict[str, Any] = {}
        raw_props = row.get("properties", "")
        if raw_props and str(raw_props).strip().lower() != "nan":
            try:
                props = json.loads(str(raw_props))
            except json.JSONDecodeError:
                props = {"raw_properties": str(raw_props)}
        tx.run(
            f"""
            MATCH (a {{kg_id: $source_id}})
            MATCH (b {{kg_id: $target_id}})
            MERGE (a)-[r:{relation}]->(b)
            SET r += $props
            """,
            source_id=source_id,
            target_id=target_id,
            props=props,
        )
        count += 1
    return count


def main() -> None:
    parser = argparse.ArgumentParser(description="Load processed CSV files into Neo4j.")
    parser.add_argument("--data-dir", default="data/processed", type=Path)
    parser.add_argument("--clear", action="store_true", help="Delete existing graph data before importing.")
    args = parser.parse_args()

    load_dotenv()
    uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    user = os.getenv("NEO4J_USER", "neo4j")
    password = os.getenv("NEO4J_PASSWORD", "password")

    driver = GraphDatabase.driver(uri, auth=(user, password))
    with driver.session() as session:
        if args.clear:
            session.run("MATCH (n) DETACH DELETE n")
            print("cleared existing graph")

        session.execute_write(create_constraints)

        for table, (label, id_field) in NODE_TABLES.items():
            path = args.data_dir / f"{table}.csv"
            if not path.exists():
                continue
            rows = read_csv(path)
            count = session.execute_write(merge_nodes, label, id_field, rows)
            print(f"merged {count} {label} nodes")

        llm_entity_path = args.data_dir / "llm_entities.csv"
        if llm_entity_path.exists():
            count = session.execute_write(merge_llm_entities, read_csv(llm_entity_path))
            print(f"merged {count} DeepSeek-extracted nodes")

        relation_rows = []
        relation_path = args.data_dir / "relations.csv"
        if relation_path.exists():
            relation_rows.extend(read_csv(relation_path))
        llm_relation_path = args.data_dir / "llm_relations.csv"
        if llm_relation_path.exists():
            relation_rows.extend(read_csv(llm_relation_path))
        count = session.execute_write(merge_relations, relation_rows)
        print(f"merged {count} relationships")

    driver.close()


if __name__ == "__main__":
    main()
