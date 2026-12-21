# MQTT Topic 規劃表

**專題：** 宿舍衣物潮濕預警系統  
**學號/姓名：** D1582096/朱先智

## 1. Topic 規劃

| Topic | 方向 | Payload 範例 | QoS | Retain | 說明 |
| --- | --- | --- | ---: | --- | --- |
| D1582096/aita/esp32/dht11 | ESP32 → Broker | `{"temp":24,"hum":47}` | 1 | 否 | 定期發布溫濕度 |
| D1582096/aita/esp32/dht11 | Broker → ESP32 | `{"temp":24,"hum":47}` | 1 | 否 | 驗證訂閱及接收功能 |
| D1582096/aita/esp32/dht11 | Broker → Node-RED | `{"temp":24,"hum":47}` | 1 | 否 | 更新即時儀表及趨勢圖 |
| D1582096/aita/esp32/dht11 | Broker → Python | `{"temp":24,"hum":47}` | 1 | 否 | CSV 儲存及歷史統計 |

四個資料傳輸方向共用同一感測 Topic；Retain 為發布端設定。

## 2. Topic 命名方式

```text
D1582096 / aita / esp32 / dht11
```

| 層級 | 意義 |
| --- | --- |
| D1582096 | 學號，用於識別專題裝置 |
| aita | 課程使用的命名層級 |
| esp32 | 資料來源裝置 |
| dht11 | 感測器類型 |

## 3. Payload 格式

```json
{"temp":24,"hum":47}
```

| 欄位 | 資料型別 | 單位 | 說明 |
| --- | --- | --- | --- |
| temp | 數值 | °C | 環境溫度 |
| hum | 數值 | % RH | 環境相對濕度 |

Python 驗證 JSON 格式、欄位及數值，拒絕 None、錯誤格式及超出 0–100% RH 的濕度資料。

## 4. 通訊設定與選擇理由

| 項目 | 設定 |
| --- | --- |
| Broker | Eclipse Mosquitto（電腦端） |
| MQTT 協定版本 | 3.1.1 |
| TCP Port | 1883 |
| ESP32 連線位址 | Broker 所在電腦的區域網路 IPv4 |
| Node-RED 與 Python 連線位址 | 127.0.0.1（Broker 與訂閱端位於同一電腦） |
| QoS | 1 |
| Retain | false |
| TLS | 本地可信區域網路不使用 TLS |
| 量測間隔 | INTERVAL = 2 秒，另包含感測與通訊時間 |

- **QoS 1：** 使用至少一次交付機制，透過 PUBACK 確認 Broker 收到發布訊息；允許重複投遞。
- **Retain：** 不保留感測訊息，避免新訂閱端將舊資料當作即時讀值。
- **Publish / Subscribe：** ESP32 發布量測資料，Node-RED、Python 及 ESP32 訂閱同一主題，Broker 負責轉送訊息。
- **連線失敗：** Wi-Fi 斷線時重新連線；Broker 無法連線時以有限次數遞迴重試，主迴圈持續處理後續連線。
- **感測異常：** DHT11 讀取逾時或回傳 None 時，跳過該筆資料，不發布無效訊息。

Node-RED Flow 的 MQTT Broker 設定另包含 Birth Topic `D1582096/esp32/data/dht11`（QoS 0、Retain 否、空白 Payload）；溫濕度監測與 CSV 紀錄統一使用第 1 節的感測 Topic。

參考：[OASIS MQTT Version 3.1.1](https://docs.oasis-open.org/mqtt/mqtt/v3.1.1/os/mqtt-v3.1.1-os.html)

[返回專題 README](../README.md)
