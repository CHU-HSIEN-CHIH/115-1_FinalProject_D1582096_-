"""宿舍衣物潮濕預警系統：電腦端 MQTT 訂閱與歷史資料分析。"""

import getpass
import json
from pathlib import Path

from storage import parse_payload, append_csv, read_csv, calculate_average

TOPIC = "D1582096/aita/esp32/dht11"
PROJECT_ROOT = Path(__file__).resolve().parent.parent
READINGS_FILE = PROJECT_ROOT / "data" / "readings.csv"
SIMULATION_FILE = PROJECT_ROOT / "data" / "simulated_readings.csv"


def input_threshold():
    """輸入高濕警示門檻，直接按 Enter 使用 70%。"""
    while True:
        value = input("高濕警示門檻（0–100，Enter 預設 70）：").strip()
        if value == "":
            return 70.0
        try:
            threshold = float(value)
            if 0 <= threshold <= 100:
                return threshold
        except ValueError:
            pass
        print("請輸入 0–100 之間的數字。")


def record_payload(payload, file_path, threshold, label):
    """驗證資料、寫入指定 CSV，並顯示量測結果及高濕警示。"""
    reading = parse_payload(payload)
    if reading is None:
        print("無效資料，已跳過。")
        return False

    try:
        append_csv(file_path, reading)
    except OSError as error:
        print("CSV 寫入失敗：", error)
        return False

    humidity = reading["hum"]
    status = "高濕警示" if humidity >= threshold else "低於高濕門檻"
    print(f"[{label}] 溫度 {reading['temp']:.2f} °C | "
          f"濕度 {humidity:.2f}% RH | {status}")
    return True


def show_statistics(file_path, label):
    """讀取 CSV 並顯示資料筆數、平均溫度及平均濕度。"""
    try:
        result = calculate_average(read_csv(file_path))
        if result is None:
            print(f"[{label}] 目前沒有有效歷史資料。")
            return
        print(f"[{label}] 共 {result['count']} 筆")
        print(f"平均溫度：{result['avg_temp']:.2f} °C")
        print(f"平均濕度：{result['avg_hum']:.2f}% RH")
    except OSError as error:
        print("無法讀取 CSV：", error)


def on_connect(client, userdata, flags, reason_code, properties):
    """Broker 連線成功後訂閱 ESP32 溫濕度 Topic。"""
    if reason_code.is_failure:
        print("MQTT 連線遭拒：", reason_code)
        client.disconnect()
        return

    result, _ = client.subscribe(TOPIC, qos=1)
    if result == 0:
        print("MQTT connected，訂閱請求已送出：", TOPIC)
        print("等待 ESP32 傳送真實資料，按 Ctrl+C 結束監測。")
    else:
        print("MQTT 訂閱請求失敗：", result)
        client.disconnect()


def on_message(client, userdata, message):
    """收到 MQTT 訊息時，解析、儲存並顯示即時感測資料。"""
    record_payload(message.payload, READINGS_FILE, userdata["threshold"], "實際 MQTT 接收")


def monitor_mqtt():
    """連線本機 Mosquitto Broker，持續接收真實 MQTT 資料。"""
    try:
        import paho.mqtt.client as mqtt
    except ImportError:
        print("請先在專案根目錄執行 uv sync 安裝 MQTT 套件。")
        return

    threshold = input_threshold()
    broker = input("MQTT Broker 位址（Enter 預設 127.0.0.1）：").strip()
    if not broker:
        broker = "127.0.0.1"

    # 帳密由使用者執行時輸入，不儲存至公開程式或 CSV。
    username = input("MQTT 帳號（沒有帳號則按 Enter）：").strip()
    password = getpass.getpass("MQTT 密碼：") if username else ""

    client = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2,
        userdata={"threshold": threshold}
    )
    if username:
        client.username_pw_set(username, password)
    client.on_connect = on_connect
    client.on_message = on_message
    client.reconnect_delay_set(min_delay=1, max_delay=10)

    try:
        client.connect(broker, 1883, 60)
        client.loop_forever()
    except (OSError, ValueError) as error:
        print("MQTT 無法連線：", error)
        print("請確認 Mosquitto 已啟動、Broker 位址及帳密正確。")
    except KeyboardInterrupt:
        print("\n已停止即時監測。")
    finally:
        client.disconnect()
        show_statistics(READINGS_FILE, "實際資料歷史統計")


def simulate_data():
    """無硬體時，以獨立的模擬 CSV 驗證資料處理及統計。"""
    threshold = input_threshold()
    samples = [
        {"temp": 24, "hum": 55},
        {"temp": 25, "hum": 65},
        {"temp": 26, "hum": 75}
    ]
    for reading in samples:
        record_payload(json.dumps(reading), SIMULATION_FILE, threshold, "模擬資料")
    show_statistics(SIMULATION_FILE, "模擬資料歷史統計")


def main():
    """提供即時監測、歷史統計及無硬體模擬三種功能。"""
    while True:
        print("\n=== 宿舍衣物潮濕預警系統 ===")
        print("1. MQTT 即時監測及 CSV 紀錄")
        print("2. 查詢實際歷史資料統計")
        print("3. 無硬體模擬測試")
        print("0. 結束程式")
        choice = input("請輸入選項：").strip()

        if choice == "1":
            monitor_mqtt()
        elif choice == "2":
            show_statistics(READINGS_FILE, "實際資料歷史統計")
        elif choice == "3":
            simulate_data()
        elif choice == "0":
            print("程式結束。")
            break
        else:
            print("請輸入 0、1、2 或 3。")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\n程式結束。")
