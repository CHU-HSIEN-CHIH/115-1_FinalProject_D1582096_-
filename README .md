# 宿舍衣物潮濕預警系統

115-1 基礎程式設計（一）期末專題  
學號：D1582096｜姓名：朱先智  


## 1. 專題名稱與一句話說明

宿舍衣物潮濕預警系統：結合 ESP32、DHT11、RGB LED、MQTT、Node-RED 與 Python，即時監測衣物收納環境的溫濕度、提供分級燈號警示，並儲存歷史資料供查詢及分析。

## 2. 解決的情境（使用者故事）

宿舍晾衣空間有限，部分衣物經烘乾後仍帶有濕氣，放入通風不佳的衣櫃容易累積水氣，造成衣物異味及發霉風險。平時難以掌握衣櫃內的濕度變化，往往發現異味或霉斑後才進行處理，因此需要事前預警機制。

> 身為住宿生，我希望能即時掌握衣櫃的溫濕度，在相對濕度達到 70% 時透過紅燈收到提醒，以便及時晾乾衣物、更換除濕劑或改善通風。

### 系統功能

- DHT11 持續量測環境溫度與相對濕度。
- ESP32 依據濕度區間控制 RGB LED，提供分級警示。
- MQTT 傳輸感測資料，Node-RED Dashboard 顯示即時數值與變化趨勢。
- 電腦端 Python 接收資料並寫入 CSV，提供歷史筆數及平均溫濕度統計。
- Wi-Fi、MQTT 斷線時自動重試，感測失敗時跳過無效資料；ESP32 重新供電後自動啟動程式。

| 濕度或系統狀態 | RGB LED | 說明 |
| --- | --- | --- |
| 低於 60% RH | 綠燈 | 一般狀態 |
| 60% 至未滿 70% RH | 黃燈 | 注意濕度變化 |
| 70% RH 以上 | 紅燈 | 高濕警示 |
| 通訊或感測異常 | 藍燈 | 系統異常 |

以上數值為本專題設定的環境濕度警示門檻。



## 3. 硬體清單（Bill of Materials）與接線表

### 硬體清單

| 元件 | 數量 | 用途 |
| --- | ---: | --- |
| ESP32-WROOM-32 系列開發板 | 1 | 資料處理、Wi-Fi 通訊及燈號控制 |
| DHT11 溫濕度感測模組 | 1 | 量測溫度與相對濕度 |
| 共陰極 RGB LED | 1 | 濕度分級警示及異常指示 |
| 220 Ω 電阻 | 3 | 限制 LED 各色光電流 |
| 麵包板 | 1 | 組裝電路 |
| 公對公杜邦線 | 若干 | 連接元件與開發板 |
| USB 資料線 | 1 | 上傳程式與供電 |
| 行動電源 | 1 | 獨立供電 |

### 接線表

| 元件 | 元件腳位 | ESP32 腳位 | 電壓／訊號 | 備註 |
| --- | --- | --- | --- | --- |
| DHT11 | VCC（+） | 3V3 | 3.3 V | 電源正極 |
| DHT11 | OUT | GPIO18 | 3.3 V 邏輯 | 溫濕度資料輸入 |
| DHT11 | GND（−） | GND | 0 V | 共地 |
| RGB LED | R | GPIO23 | 3.3 V 邏輯 | 串接 220 Ω 電阻 |
| RGB LED | G | GPIO22 | 3.3 V 邏輯 | 串接 220 Ω 電阻 |
| RGB LED | B | GPIO21 | 3.3 V 邏輯 | 串接 220 Ω 電阻 |
| RGB LED | 共陰極 | GND | 0 V | 共地 |

## 4. 系統架構圖與裝置爆炸圖

### 系統架構圖

![圖 1 系統架構圖](docs/architecture.webp)

圖 1　DHT11、ESP32、RGB LED、MQTT Broker、Node-RED 與 Python 的系統架構。



### 裝置爆炸圖

![圖 2 裝置爆炸圖](docs/exploded_view.webp)

圖 2　ESP32、DHT11、RGB LED、電阻、杜邦線、麵包板與 USB 供電線的組裝關係。

## 5. MQTT Topic 規劃表

| Topic | 方向 | Payload 範例 | QoS | Retain | 說明 |
| --- | --- | --- | ---: | --- | --- |
| D1582096/aita/esp32/dht11 | ESP32 → Broker | `{"temp":24,"hum":47}` | 1 | 否 | 定期發布溫濕度 |
| D1582096/aita/esp32/dht11 | Broker → ESP32 | `{"temp":24,"hum":47}` | 1 | 否 | 驗證訂閱及接收功能 |
| D1582096/aita/esp32/dht11 | Broker → Node-RED | `{"temp":24,"hum":47}` | 1 | 否 | 即時儀表與趨勢圖更新 |
| D1582096/aita/esp32/dht11 | Broker → Python | `{"temp":24,"hum":47}` | 1 | 否 | CSV 資料儲存與歷史統計 |

- Broker：Eclipse Mosquitto，TCP Port 1883，採用 MQTT 3.1.1。
- `temp` 為溫度（°C），`hum` 為相對濕度（% RH）。
- ESP32 設定每輪等待 2 秒；完整上報週期包含感測及通訊處理時間。
- QoS 1 採用至少一次交付機制，發布端透過 PUBACK 確認 Broker 收到訊息；此機制允許重複投遞。
- 不使用 Retain，避免新訂閱端把 Broker 保留的舊讀值當成即時量測資料。
- 本系統於可信任的區域網路內以帳密驗證連線，不使用 TLS。

完整通訊設定與 Topic 命名說明見 [MQTT Topic 規劃表](docs/topics.md)。




## 6. 安裝與執行步驟

**需要：** Git、Python（3.10 以上，由 uv 管理）、[uv](https://docs.astral.sh/uv/)、Thonny、ESP32 MicroPython（含 `umqtt.simple`）、Eclipse Mosquitto、Node-RED（`node-red-dashboard` 3.6.6）。

### 電腦端 Python

在 PowerShell 執行：

```powershell
# 1. 下載專案並建立環境
git clone https://github.com/CHU-HSIEN-CHIH/115-1_FinalProject_D1582096_-.git
cd 115-1_FinalProject_D1582096_-
uv sync

# 2. 執行自動化測試
uv run src/test_analysis.py

# 3. 執行電腦端監測程式
uv run src/main.py
```

- 選項 1：MQTT 即時監測及 CSV 紀錄。輸入高濕門檻（Enter 預設 70%）、Broker 位址（本機預設 127.0.0.1）及 MQTT 帳密；按 Ctrl+C 停止監測。
- 選項 2：查詢實際歷史資料統計。
- 選項 3：無硬體模擬測試。
- 選項 0：結束程式。

實際資料儲存於 `data/readings.csv`，模擬資料獨立儲存於 `data/simulated_readings.csv`。執行程式後自動建立資料檔案。電腦端輸入的高濕門檻只用於電腦端警示判斷。

### Mosquitto Broker

1. 安裝並啟動 Mosquitto，設定 TCP 1883 與帳號密碼驗證。
2. 電腦與 ESP32 連上同一 Wi-Fi 或手機熱點，允許同一可信區域網路的必要連線。
3. 在 PowerShell 執行 `ipconfig`，取得電腦 Wi-Fi 的 IPv4 位址，供 ESP32 連線使用。

### ESP32

1. 使用 `esp32/wifi_config.example.py` 填入 Wi-Fi 名稱、密碼、Broker 電腦的 IPv4 位址、Port 1883 及 MQTT 帳密，設定使用的 Wi-Fi。
2. 使用 Thonny 選擇 MicroPython (ESP32)，將 `esp32/main.py` 及 `esp32/wifi_config.py` 儲存至 ESP32 根目錄。
3. 按 ESP32 的 EN 鍵重新開機，裝置自動連線並開始溫濕度監測，RGB LED 依濕度顯示對應燈號。

### Node-RED

1. 開啟 [http://localhost:1880](http://localhost:1880)，於「管理節點」安裝 `node-red-dashboard` 3.6.6。
2. 匯入 `node-red/flow.json`，按 Deploy（部署）。
3. 打開 [http://localhost:1880/ui](http://localhost:1880/ui)，查看即時溫濕度儀表及趨勢圖。

## 7. 已知問題與未來工作

### 已知問題與處理方式

| 問題 | 解決方式 |
| --- | --- |
| USB 傳輸線異常，Thonny 執行停滯或出現 EOF | 更換 USB 資料線，恢復 ESP32 程式執行與序列通訊。 |
| ESP32 MQTT 連線失敗 | 建置本機 Mosquitto，設定連線埠、帳密與正確的 Broker IP。 |
| 切換 Wi-Fi 或手機熱點後，電腦 IPv4 位址變動 | 重新查詢 IPv4 並更新 ESP32 的 `wifi_config.py`。 |
| DHT11 讀取逾時 | 使用例外處理略過異常讀值，維持持續監測。 |
| QoS 1 重複投遞 | CSV 依接收訊息逐筆記錄；同一訊息的重複投遞也會形成紀錄。 |

### 未來工作

- 更換精度較高的溫濕度感測器，提升量測準確度。
- 擴充長期歷史資料庫及每日統計、趨勢分析。
- 整合手機推播，讓住宿生離開宿舍時也能收到高濕提醒。
- 結合風扇或除濕設備，從被動警示延伸至主動控制。
- 以長期資料建置潮濕趨勢預測模型。
- 擴充加密通訊及安全的遠端存取機制。

## 8. 參考資料與 AI 使用聲明

### 參考資料

1. 周永振老師，115-1 基礎程式設計（一）課堂教材及示範程式。
2. [MicroPython — Quick reference for the ESP32](https://docs.micropython.org/en/latest/esp32/quickref.html)
3. [OASIS — MQTT Version 3.1.1](https://docs.oasis-open.org/mqtt/mqtt/v3.1.1/os/mqtt-v3.1.1-os.html)
4. [Eclipse Mosquitto — Documentation](https://mosquitto.org/documentation/)
5. [MQTT Explorer](https://mqtt-explorer.com/)
6. [Node-RED — MQTT Recipes](https://cookbook.nodered.org/mqtt/)
7. [Node-RED Dashboard — node-red-dashboard](https://flows.nodered.org/node/node-red-dashboard)
8. [Astral uv — Locking and syncing](https://docs.astral.sh/uv/concepts/projects/sync/)
9. [Eclipse Paho MQTT Python Client](https://eclipse.dev/paho/files/paho.mqtt.python/html/)

### AI 使用聲明

本專題使用工具為OpenAI-ChatGPT，協助程式碼及Nodered除錯、查詢建立mosquitto及MQTT連線問題資料、製作簡報框架草稿及圖像輔助(示意圖呈現)

本人負責硬體組裝、GPIO 腳位調整、依實際網路環境修改連線參數、Mosquitto Broker 建置、Node-RED Flow 與 Dashboard 設定、USB 線材及 MQTT 連線故障排除、ESP32 斷電重連測試、uv 執行環境建立、Python 程式執行、無硬體模擬測試、真實 MQTT 資料接收與結果截圖紀錄。根據實際執行結果驗證 AI 提出的修改及建議。
