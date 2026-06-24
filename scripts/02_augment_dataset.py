from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd


RAW_TABLES = [
    "barns",
    "cows",
    "cameras",
    "tasks",
    "models",
    "servers",
    "employees",
    "grain_bins",
    "sensors",
    "weight_records",
    "relations",
]


def read_table(raw_dir: Path, name: str) -> pd.DataFrame:
    path = raw_dir / f"{name}.csv"
    if not path.exists():
        raise FileNotFoundError(f"Missing raw table: {path}. Run scripts/01_export_excel_to_csv.py first.")
    return pd.read_csv(path)


def concat(base: pd.DataFrame, rows: list[dict]) -> pd.DataFrame:
    if not rows:
        return base
    return pd.concat([base, pd.DataFrame(rows)], ignore_index=True)


def augment(raw_dir: Path, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    tables = {name: read_table(raw_dir, name) for name in RAW_TABLES}

    tables["barns"] = concat(
        tables["barns"],
        [
            {"barn_id": "B06", "name": "6号犊牛舍", "zone": "犊牛区", "capacity": 60, "status": "正常"},
            {"barn_id": "B07", "name": "7号育肥舍", "zone": "育肥区", "capacity": 90, "status": "维修中"},
        ],
    )

    tables["employees"] = concat(
        tables["employees"],
        [
            {"employee_id": "E05", "name": "钱七", "role": "饲养员", "phone": "13800000005"},
            {"employee_id": "E06", "name": "孙八", "role": "算法工程师", "phone": "13800000006"},
        ],
    )

    tables["servers"] = concat(
        tables["servers"],
        [
            {"server_id": "SRV03", "name": "Edge-AI-02", "gpu": "Jetson 16GB", "ip": "192.168.1.152", "status": "运行中"}
        ],
    )

    tables["models"] = concat(
        tables["models"],
        [
            {"model_id": "M04", "name": "Cow-health-anomaly", "type": "异常识别", "version": "v1.1", "framework": "PyTorch", "status": "生产"},
            {"model_id": "M05", "name": "Feed-intake-forecast", "type": "预测", "version": "v0.5", "framework": "LightGBM", "status": "测试"},
        ],
    )

    new_cows = [
        {"cow_id": "COW0031", "ear_tag": "ET0031", "breed": "西门塔尔", "gender": "母", "birth_date": "2024-11-15", "barn_id": "B06", "status": "在栏"},
        {"cow_id": "COW0032", "ear_tag": "ET0032", "breed": "安格斯", "gender": "公", "birth_date": "2024-10-21", "barn_id": "B06", "status": "在栏"},
        {"cow_id": "COW0033", "ear_tag": "ET0033", "breed": "本地黄牛", "gender": "母", "birth_date": "2023-09-11", "barn_id": "B07", "status": "观察"},
        {"cow_id": "COW0034", "ear_tag": "ET0034", "breed": "西门塔尔", "gender": "公", "birth_date": "2023-07-09", "barn_id": "B07", "status": "待出栏"},
        {"cow_id": "COW0035", "ear_tag": "ET0035", "breed": "安格斯", "gender": "母", "birth_date": "2024-02-18", "barn_id": "B04", "status": "在栏"},
        {"cow_id": "COW0036", "ear_tag": "ET0036", "breed": "本地黄牛", "gender": "公", "birth_date": "2024-03-02", "barn_id": "B02", "status": "在栏"},
        {"cow_id": "COW0037", "ear_tag": "ET0037", "breed": "西门塔尔", "gender": "母", "birth_date": "2024-01-29", "barn_id": "B03", "status": "观察"},
        {"cow_id": "COW0038", "ear_tag": "ET0038", "breed": "安格斯", "gender": "公", "birth_date": "2023-12-05", "barn_id": "B01", "status": "在栏"},
    ]
    tables["cows"] = concat(tables["cows"], new_cows)

    tables["cameras"] = concat(
        tables["cameras"],
        [
            {"camera_id": "CAM011", "ip": "192.168.1.111", "rtsp": "rtsp://admin:***@192.168.1.111:554/stream1", "location": "B06-顶部-1", "barn_id": "B06", "status": "在线"},
            {"camera_id": "CAM012", "ip": "192.168.1.112", "rtsp": "rtsp://admin:***@192.168.1.112:554/stream1", "location": "B07-顶部-1", "barn_id": "B07", "status": "离线"},
        ],
    )

    tables["tasks"] = concat(
        tables["tasks"],
        [
            {"task_id": "TASK011", "name": "CAM011犊牛行为异常识别", "op_type": "health_anomaly", "camera_id": "CAM011", "model_id": "M04", "server_id": "SRV03", "schedule": "每5分钟", "status": "运行中"},
            {"task_id": "TASK012", "name": "CAM012牛只盘点", "op_type": "inventory", "camera_id": "CAM012", "model_id": "M01", "server_id": "SRV03", "schedule": "每10分钟", "status": "暂停"},
        ],
    )

    tables["sensors"] = concat(
        tables["sensors"],
        [
            {"sensor_id": "SEN03", "type": "温湿度传感器", "location": "B06-中部", "bin_id": "B06", "status": "在线"},
            {"sensor_id": "SEN04", "type": "氨气传感器", "location": "B07-中部", "bin_id": "B07", "status": "告警"},
        ],
    )

    weight_rows = []
    for cow in new_cows:
        base_weight = {
            "COW0031": 218.5,
            "COW0032": 236.2,
            "COW0033": 511.4,
            "COW0034": 618.8,
            "COW0035": 452.7,
            "COW0036": 389.6,
            "COW0037": 410.2,
            "COW0038": 566.9,
        }[cow["cow_id"]]
        for day_offset, gain in [(0, 0.0), (7, 5.1), (14, 10.4), (21, 13.9)]:
            weight_rows.append(
                {
                    "record_id": f"WR_{cow['cow_id']}_{day_offset}",
                    "cow_id": cow["cow_id"],
                    "date": f"2026-06-{1 + day_offset:02d}",
                    "weight_kg": round(base_weight + gain, 1),
                    "source": "AI体尺估重",
                }
            )
    tables["weight_records"] = concat(tables["weight_records"], weight_rows)

    feed_batches = pd.DataFrame(
        [
            {"batch_id": "FB001", "feed_type": "育肥精料", "supplier": "丰牧饲料", "production_date": "2026-05-20", "protein_pct": 16.5, "status": "使用中"},
            {"batch_id": "FB002", "feed_type": "犊牛开口料", "supplier": "犊康饲料", "production_date": "2026-05-28", "protein_pct": 19.0, "status": "使用中"},
            {"batch_id": "FB003", "feed_type": "青贮玉米", "supplier": "自有青贮池", "production_date": "2025-09-10", "protein_pct": 8.2, "status": "使用中"},
        ]
    )

    feeding_records = pd.DataFrame(
        [
            {"feeding_id": "FR001", "barn_id": "B01", "feed_batch_id": "FB001", "date": "2026-06-20", "amount_kg": 620, "employee_id": "E01"},
            {"feeding_id": "FR002", "barn_id": "B06", "feed_batch_id": "FB002", "date": "2026-06-20", "amount_kg": 180, "employee_id": "E05"},
            {"feeding_id": "FR003", "barn_id": "B07", "feed_batch_id": "FB001", "date": "2026-06-20", "amount_kg": 410, "employee_id": "E05"},
            {"feeding_id": "FR004", "barn_id": "B03", "feed_batch_id": "FB003", "date": "2026-06-21", "amount_kg": 350, "employee_id": "E01"},
        ]
    )

    health_events = pd.DataFrame(
        [
            {"event_id": "HE001", "cow_id": "COW0033", "date": "2026-06-18", "event_type": "发热", "symptom": "体温39.8摄氏度，采食下降", "diagnosis": "疑似呼吸道感染", "treatment": "隔离观察并给药", "vet_id": "E02", "status": "处理中"},
            {"event_id": "HE002", "cow_id": "COW0037", "date": "2026-06-19", "event_type": "跛行", "symptom": "左后肢支撑异常", "diagnosis": "蹄部轻微损伤", "treatment": "清创消毒", "vet_id": "E02", "status": "已处理"},
            {"event_id": "HE003", "cow_id": "COW0031", "date": "2026-06-21", "event_type": "食欲异常", "symptom": "连续两餐采食低于栏舍均值30%", "diagnosis": "待复查", "treatment": "调整饲喂并复测体温", "vet_id": "E02", "status": "观察中"},
        ]
    )

    alerts = pd.DataFrame(
        [
            {"alert_id": "AL001", "source_id": "CAM012", "target_id": "TASK012", "date": "2026-06-20", "severity": "高", "alert_type": "摄像头离线", "detail": "B07顶部摄像头离线导致盘点任务暂停", "status": "未恢复"},
            {"alert_id": "AL002", "source_id": "SEN04", "target_id": "B07", "date": "2026-06-20", "severity": "中", "alert_type": "氨气偏高", "detail": "B07氨气浓度超过阈值，需要加强通风", "status": "处理中"},
            {"alert_id": "AL003", "source_id": "M04", "target_id": "COW0031", "date": "2026-06-21", "severity": "中", "alert_type": "采食异常", "detail": "模型识别COW0031采食时长下降", "status": "观察中"},
        ]
    )

    maintenance_records = pd.DataFrame(
        [
            {"maintenance_id": "MR001", "equipment_id": "CAM012", "date": "2026-06-20", "issue": "网络不通", "action": "更换交换机端口", "employee_id": "E03", "status": "待验证"},
            {"maintenance_id": "MR002", "equipment_id": "SEN04", "date": "2026-06-21", "issue": "氨气告警", "action": "校准探头并检查通风", "employee_id": "E03", "status": "处理中"},
            {"maintenance_id": "MR003", "equipment_id": "SRV03", "date": "2026-06-22", "issue": "推理延迟升高", "action": "清理缓存并重启服务", "employee_id": "E06", "status": "已完成"},
        ]
    )

    added_relations = []
    for row in tables["weight_records"].to_dict("records"):
        added_relations.append(
            {
                "source_id": row["record_id"],
                "relation": "RECORDED_FOR",
                "target_id": row["cow_id"],
                "properties": "",
            }
        )

    for cow in new_cows:
        added_relations.append({"source_id": cow["cow_id"], "relation": "BELONG_TO", "target_id": cow["barn_id"], "properties": ""})

    for camera in ["CAM011", "CAM012"]:
        barn_id = "B06" if camera == "CAM011" else "B07"
        added_relations.append({"source_id": camera, "relation": "MONITORS", "target_id": barn_id, "properties": ""})

    for task_id, camera_id, model_id in [("TASK011", "CAM011", "M04"), ("TASK012", "CAM012", "M01")]:
        added_relations.extend(
            [
                {"source_id": task_id, "relation": "READS_CAMERA", "target_id": camera_id, "properties": ""},
                {"source_id": task_id, "relation": "USES_MODEL", "target_id": model_id, "properties": ""},
                {"source_id": task_id, "relation": "RUNS_ON", "target_id": "SRV03", "properties": ""},
            ]
        )

    added_relations.extend(
        [
            {"source_id": "E05", "relation": "RESPONSIBLE_FOR", "target_id": "B06", "properties": ""},
            {"source_id": "E05", "relation": "RESPONSIBLE_FOR", "target_id": "B07", "properties": ""},
            {"source_id": "E06", "relation": "MAINTAINS", "target_id": "M04", "properties": ""},
            {"source_id": "SEN03", "relation": "INSTALLED_IN", "target_id": "B06", "properties": ""},
            {"source_id": "SEN04", "relation": "INSTALLED_IN", "target_id": "B07", "properties": ""},
        ]
    )

    for row in feeding_records.to_dict("records"):
        added_relations.extend(
            [
                {"source_id": row["feeding_id"], "relation": "FEEDS_BARN", "target_id": row["barn_id"], "properties": ""},
                {"source_id": row["feeding_id"], "relation": "USES_FEED", "target_id": row["feed_batch_id"], "properties": ""},
                {"source_id": row["feeding_id"], "relation": "EXECUTED_BY", "target_id": row["employee_id"], "properties": ""},
            ]
        )

    for row in health_events.to_dict("records"):
        added_relations.extend(
            [
                {"source_id": row["event_id"], "relation": "OCCURRED_ON", "target_id": row["cow_id"], "properties": ""},
                {"source_id": row["event_id"], "relation": "HANDLED_BY", "target_id": row["vet_id"], "properties": ""},
            ]
        )

    for row in alerts.to_dict("records"):
        added_relations.extend(
            [
                {"source_id": row["alert_id"], "relation": "RAISED_BY", "target_id": row["source_id"], "properties": ""},
                {"source_id": row["alert_id"], "relation": "AFFECTS", "target_id": row["target_id"], "properties": ""},
            ]
        )

    for row in maintenance_records.to_dict("records"):
        added_relations.extend(
            [
                {"source_id": row["maintenance_id"], "relation": "MAINTAINS", "target_id": row["equipment_id"], "properties": ""},
                {"source_id": row["maintenance_id"], "relation": "PERFORMED_BY", "target_id": row["employee_id"], "properties": ""},
            ]
        )

    tables["relations"] = concat(tables["relations"], added_relations)

    extra_tables = {
        "feed_batches": feed_batches,
        "feeding_records": feeding_records,
        "health_events": health_events,
        "alerts": alerts,
        "maintenance_records": maintenance_records,
    }

    for name, df in {**tables, **extra_tables}.items():
        df.to_csv(output_dir / f"{name}.csv", index=False, encoding="utf-8-sig")
        print(f"wrote {name}: {len(df)} rows")


def main() -> None:
    parser = argparse.ArgumentParser(description="Add virtual demo data and generate graph-ready CSV files.")
    parser.add_argument("--raw-dir", default="data/raw", type=Path)
    parser.add_argument("--output-dir", default="data/processed", type=Path)
    args = parser.parse_args()

    augment(args.raw_dir, args.output_dir)


if __name__ == "__main__":
    main()
