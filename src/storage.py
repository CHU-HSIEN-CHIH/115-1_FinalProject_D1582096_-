"""溫濕度資料解析、CSV 儲存及歷史平均值計算。"""

import csv
import json
import math
from datetime import datetime
from pathlib import Path


def parse_payload(payload):
    """解析 MQTT JSON；格式或數值無效時回傳 None。"""
    try:
        data = json.loads(payload)
        if not isinstance(data, dict):
            return None

        temperature = data["temp"]
        humidity = data["hum"]
        if type(temperature) not in (int, float) or type(humidity) not in (int, float):
            return None

        if not math.isfinite(temperature) or not math.isfinite(humidity):
            return None
        if not 0 <= humidity <= 100:
            return None

        return {"temp": float(temperature), "hum": float(humidity)}
    except (ValueError, TypeError, KeyError, OverflowError):
        return None


def append_csv(file_path, reading):
    """以 CSV 追加一筆有時間戳記的溫濕度紀錄。"""
    path = Path(file_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    # 新檔案才寫入表頭，之後每次追加一列。
    write_header = not path.exists() or path.stat().st_size == 0
    with path.open("a", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        if write_header:
            writer.writerow(["timestamp", "temperature", "humidity"])
        writer.writerow([
            datetime.now().isoformat(sep=" ", timespec="seconds"),
            reading["temp"],
            reading["hum"]
        ])


def read_csv(file_path):
    """讀取歷史 CSV，回傳有效紀錄的列表；新檔案不存在時回傳空列表。"""
    records = []
    path = Path(file_path)
    if not path.exists():
        return records

    with path.open("r", newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            try:
                temperature = float(row["temperature"])
                humidity = float(row["humidity"])
                if (math.isfinite(temperature) and math.isfinite(humidity)
                        and 0 <= humidity <= 100):
                    records.append({"temp": temperature, "hum": humidity})
            except (ValueError, TypeError, KeyError, OverflowError):
                # 跳過損壞的資料列。
                continue
    return records


def calculate_average(records):
    """以迴圈計算歷史平均溫度與濕度；無資料時回傳 None。"""
    if not records:
        return None

    temperature_sum = 0
    humidity_sum = 0
    for reading in records:
        temperature_sum += reading["temp"]
        humidity_sum += reading["hum"]

    return {
        "count": len(records),
        "avg_temp": temperature_sum / len(records),
        "avg_hum": humidity_sum / len(records)
    }
