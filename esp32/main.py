import network, time, machine, ubinascii, dht, json
from machine import Pin
from umqtt.simple import MQTTClient, MQTTException

# 從獨立設定檔讀取連線資訊（wifi_config.py 不上傳至版本控制）
from wifi_config import (
    broker_addr, broker_port, mqtt_user, mqtt_pw,
    wifi_stations, select_station
)

# ---------- MQTT 設定 ----------
STUDENT_ID = "D1582096"

client_id = ubinascii.hexlify(machine.unique_id())
topic = (STUDENT_ID + "/aita/esp32/dht11").encode()
INTERVAL = 2

# 不先關閉 WLAN，沿用已成功的初始化方式
print("Program start")
station = network.WLAN(network.STA_IF)
print("WLAN created")
station.active(True)
print("Wi-Fi initialized")

# ---------- RGB LED ----------
# 共陰極：高電位亮燈
r = Pin(23, Pin.OUT)
g = Pin(22, Pin.OUT)
b = Pin(21, Pin.OUT)

def led_off():
    """關閉 RGB LED。"""
    r.value(0)
    g.value(0)
    b.value(0)

def classify_humidity(hum):
    """依相對溼度回傳警示等級。"""
    if hum < 60:
        return "normal"
    elif hum < 70:
        return "caution"
    else:
        return "warning"

def set_led(status):
    """依狀態亮起相應的 RGB LED 顏色。"""
    led_off()
    if status == "normal":
        g.value(1)
    elif status == "caution":
        r.value(1)
        g.value(1)
    elif status == "warning":
        r.value(1)
    elif status == "error":
        b.value(1)

led_off()

# ---------- Wi-Fi 連線 ----------
def wifi_connect():
    """嘗試連線，等待最多約 30 秒後回傳結果。"""
    if station.isconnected():
        return True

    config = wifi_stations[select_station]
    ssid = config["SSID"]
    password = config["PASSWD"]

    print("Connecting Wi-Fi:", ssid)
    try:
        station.connect(ssid, password)
        for _ in range(30):
            if station.isconnected():
                print("Wi-Fi connected:", station.ifconfig()[0])
                return True
            print(".", end="")
            time.sleep(1)
        print("\nWi-Fi connection failed")
    except OSError as e:
        print("Wi-Fi error:", e)

    # 結束本輪連線嘗試，交由主迴圈再次連線
    try:
        station.disconnect()
    except OSError:
        pass
    return False

# ---------- DHT11 ----------
def read_dht11(sensor):
    """回傳有效的溫溼度字典；感測失敗時回傳 None。"""
    try:
        sensor.measure()
        temp = sensor.temperature()
        hum = sensor.humidity()

        if temp is None or hum is None:
            print("DHT11 read invalid: None")
            return None
        if hum < 0 or hum > 100:
            print("DHT11 humidity out of range:", hum)
            return None

        return {"temp": temp, "hum": hum}

    except OSError as e:
        print("DHT11 read error:", e)
        return None

# ---------- MQTT ----------
def on_message(topic, msg):
    """顯示訂閱收到的訊息。"""
    print("Received from:", topic.decode(), msg)

def close_client(client, graceful=True):
    """關閉 MQTT 連線；異常時直接關閉 socket。"""
    if client is None:
        return
    try:
        if graceful:
            client.disconnect()
        elif client.sock is not None:
            client.sock.close()
    except Exception:
        try:
            if client.sock is not None:
                client.sock.close()
        except Exception:
            pass

def mqtt_connect():
    """建立 MQTT 連線並重新訂閱原 Topic。"""
    client = MQTTClient(
        client_id, broker_addr,
        port=broker_port,
        user=mqtt_user,
        password=mqtt_pw,
        keepalive=60,
        ssl=False
    )
    client.set_callback(on_message)

    try:
        print("Connecting MQTT:", broker_addr, broker_port)
        client.connect()
        client.subscribe(topic, qos=1)
        print("MQTT connected")
        print("Subscribed:", topic.decode())
        return client
    except Exception:
        close_client(client, graceful=False)
        raise

def retry_connect(remaining):
    """有限次數遞迴：成功回傳 client，重試耗盡回傳 None。"""
    if remaining <= 0:
        print("MQTT retry limit reached")
        return None

    if not station.isconnected():
        print("Wi-Fi disconnected; stop MQTT retry")
        return None

    try:
        print("MQTT attempts remaining:", remaining)
        return mqtt_connect()
    except (OSError, MQTTException, IndexError, AssertionError) as e:
        print("MQTT connection error:", repr(e))
        if remaining == 1:
            print("MQTT retry limit reached")
            return None

        time.sleep(5)
        return retry_connect(remaining - 1)

# ---------- 主程式 ----------
def main():
    """持續監測，處理斷線、重連及異常感測資料。"""
    client = None
    sensor11 = dht.DHT11(Pin(18))
    time.sleep(2)

    try:
        while True:
            # 確認 Wi-Fi
            if not station.isconnected():
                set_led("error")
                close_client(client, graceful=False)
                client = None
                if not wifi_connect():
                    time.sleep(5)
                    continue

            # 確認 MQTT
            if client is None:
                set_led("error")
                client = retry_connect(3)
                if client is None:
                    
                    time.sleep(5)
                    continue

            # 讀取感測器與判斷燈號
            data = read_dht11(sensor11)
            if data is None:
                set_led("error")
                time.sleep(INTERVAL)
                continue

            status = classify_humidity(data["hum"])
            set_led(status)
            print("Temperature:", data["temp"], "C")
            print("Humidity:", data["hum"], "%")
            print("Status:", status)

            
            try:
                payload = json.dumps(data)
                print("Publishing topic:", topic.decode())
                client.publish(topic, payload.encode(), qos=1)
                print("PUBACK received:", payload)

                # 接收自己訂閱的訊息
                for _ in range(10):
                    client.check_msg()
                    time.sleep_ms(100)

            except (OSError, MQTTException, IndexError, AssertionError) as e:
                set_led("error")
                print("MQTT error, reconnecting:", repr(e))
                close_client(client, graceful=False)
                client = None
                time.sleep(5)
                continue

            time.sleep(INTERVAL)

    finally:
        close_client(client, graceful=False)
        led_off()
        print("DHT monitor stopped")

if __name__ == "__main__":
    main()
