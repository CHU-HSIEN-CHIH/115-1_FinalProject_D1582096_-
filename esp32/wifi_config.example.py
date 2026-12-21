"""ESP32 Wi-Fi 與 MQTT 設定範本。
複製本檔案為 wifi_config.py，填入本機的連線資訊。
"""

# MQTT Broker：填入運行 Mosquitto 的電腦 IPv4 位址
broker_addr = "192.168.x.x"
broker_port = 1883
mqtt_user = b"YOUR_MQTT_USERNAME"
mqtt_pw = b"YOUR_MQTT_PASSWORD"

# Wi-Fi：填入實際可用的 Wi-Fi 名稱及密碼
wifi_stations = [
    {"SSID": "YOUR_WIFI_NAME_1", "PASSWD": "YOUR_WIFI_PASSWORD_1"},
    {"SSID": "YOUR_WIFI_NAME_2", "PASSWD": "YOUR_WIFI_PASSWORD_2"}
]

# 0 代表第一組 Wi-Fi，1 代表第二組 Wi-Fi
select_station = 0
