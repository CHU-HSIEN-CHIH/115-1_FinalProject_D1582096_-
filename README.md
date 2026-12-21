# 宿舍衣物潮濕預警系統

> 結合 ESP32、DHT11、RGB LED、MQTT 與 Node-RED，即時監測衣物收納環境的溫濕度，並提供分級潮濕警示。

課程：115-1 基礎電腦程式設計（一）期末專題  
學號：D1582096  
姓名：朱先智  
班級：人工智慧二  
指導老師：周永振  
簡報日期：2026 年 12 月 22 日（依期末簡報）

## 1. 專題名稱與一句話說明

宿舍衣物潮濕預警系統：使用物聯網感測與通訊技術，讓住宿生即時了解衣櫃環境濕度，於濕度偏高時提供警示。

## 2. 解決的情境（使用者故事）

宿舍晾衣空間有限，部分住宿生在烘乾後可能仍將略濕的衣物放入衣櫃，並使用除濕袋吸收剩餘濕氣。衣櫃是相對密閉的收納空間，平時難以即時掌握其中的溫濕度，往往在衣物出現異味或霉斑後才採取處理措施，因此需要事前提醒。

> 身為住宿生，我希望即時查看衣櫃內溫濕度，並在濕度達到 70% RH 時透過紅燈獲得提醒，以便檢查仍潮濕的衣物、重新晾乾或更換除濕劑。

本系統的最小可行功能（MVP）：

- DHT11 定期讀取溫度與相對濕度。
- RGB LED 依濕度區間顯示分級警示。
- MQTT 將感測資料發佈至 Broker。
- Node-RED Dashboard 顯示即時數值與近期趨勢。
- Wi-Fi、MQTT 與感測器異常時進行例外處理及重新連線。
- 歷史資料紀錄：規劃使用電腦端 Python 將 MQTT 感測數值寫入 CSV，並進行歷史統計；尚未提供完成程式與實測證據。

| 濕度或系統狀態 | LED | 說明 |
| --- | --- | --- |
| 低於 60% RH | 綠色 | 一般狀態 |
| 60% 至未滿 70% RH | 黃色 | 注意濕度變化 |
| 70% RH 以上 | 紅色 | 高濕警示 |
| 通訊或感測異常 | 藍色 | 系統錯誤狀態 |

以上門檻以目前 ESP32 程式中的判斷邏輯為準：60% RH 會亮黃燈，70% RH 會亮紅燈。這是本專題設定的警示規則，並非經長期防霉實驗證實的標準。

## 3. 硬體清單（Bill of Materials）與接線表

### 3.1 硬體清單

| 元件 | 數量 | 用途 |
| --- | ---: | --- |
| ESP32 WROOM-32 系列開發板 | 1 | 讀取感測資料、控制 LED、連接 Wi-Fi |
| DHT11 溫濕度感測模組 | 1 | 量測溫度與相對濕度 |
| 共陰極 RGB LED | 1 | 分級警示及異常指示 |
| 220 Ω 電阻 | 3 | 限制各 LED 色光電流 |
| 麵包板 | 1 | 組裝電路 |
| 公對公杜邦線 | 若干 | 元件連接 |
| USB 資料及供電線 | 1 | 程式上傳與供電 |
| 行動電源 | 1（選用） | 獨立供電測試用，非爆炸圖中已列出的基本元件 |

### 3.2 接線表

| 元件 | 元件腳位 | ESP32 腳位 | 電壓／信號 | 備註 |
| --- | --- | --- | --- | --- |
| DHT11 | VCC | 3V3 | 3.3 V | 供電 |
| DHT11 | GND | GND | 0 V | 共地 |
| DHT11 | DATA | GPIO18 | 3.3 V 邏輯 | 依實際模組腳位標示接線；若無內建上拉電阻，依模組規格補上 |
| RGB LED | R | GPIO23 | 3.3 V 邏輯 | 串接 220 Ω 電阻 |
| RGB LED | G | GPIO22 | 3.3 V 邏輯 | 串接 220 Ω 電阻 |
| RGB LED | B | GPIO21 | 3.3 V 邏輯 | 串接 220 Ω 電阻 |
| RGB LED | 共陰極 | GND | 0 V | 共地 |

實際接線以本專題實體照片與元件腳位標示為準；本表依目前程式的 GPIO 設定整理。

## 4. 系統架構圖與裝置爆炸圖

### 4.1 系統架構圖

```text
DHT11 → ESP32 → Wi-Fi AP／手機熱點 → Mosquitto Broker (TCP 1883)
          │                              ├→ Node-RED MQTT in
          │                              │  → JSON / Function → Gauge / Chart → 瀏覽器
          └→ RGB LED                     └→ 電腦端 Python → CSV 儲存、歷史統計（規劃中）
```

![圖 4-1 系統架構圖](docs/architecture.webp)

圖 4-1　感測層、通訊層與應用層系統架構。圖中 Node-RED 即時監控已實作；電腦端 Python 資料儲存與分析分支為規劃中。

### 4.2 裝置爆炸圖

![圖 4-2 裝置爆炸圖](docs/exploded_view.webp)

圖 4-2　ESP32、DHT11、RGB LED、電阻、麵包板、杜邦線與 USB 供電線。圖中各元件的腳位、電壓與數量請搭配第 3 章接線表及硬體清單閱讀。

## 5. MQTT Topic 規劃表

| Topic | 方向 | Payload 範例 | QoS | Retain | 說明 |
| --- | --- | --- | ---: | --- | --- |
| `D1582096/aita/esp32/dht11` | ESP32 → Broker（Publish） | `{"temp":22,"hum":60}` | 1 | 否 | 定期上報溫濕度 |
| `D1582096/aita/esp32/dht11` | Broker → ESP32（Subscribe） | `{"temp":22,"hum":60}` | 1 | 否（原始發佈） | 驗證訂閱與接收功能 |
| `D1582096/aita/esp32/dht11` | Broker → Node-RED（Subscribe） | `{"temp":22,"hum":60}` | 1 | 否（原始發佈） | 更新即時儀表板 |
| `D1582096/aita/esp32/dht11` | Broker → 電腦端 Python（Subscribe） | `{"temp":22,"hum":60}` | 1（規劃） | 否（原始發佈） | CSV 歷史資料儲存及統計（規劃中） |

- Broker：本機電腦上的 Eclipse Mosquitto。
- TCP Port：1883（本次區域網路實作，未啟用 TLS）。
- `temp`：溫度（°C）；`hum`：相對濕度（% RH）。
- 程式設定每輪讀取間隔 `INTERVAL = 2` 秒；實際上報週期還會包含感測、通訊及訊息檢查所需時間。
- QoS 1 提供至少一次交付，傳送端收到 PUBACK 後可確認 Broker 已接收；可能重複傳送，因此不能等同於恰好一次交付。
- 不使用 Retain，避免新訂閱端將舊讀值誤認為目前讀值。
- 目前沒有實作遠端控制指令 Topic。

### 5.1 失效處理

| 異常 | 處理方式 |
| --- | --- |
| Wi-Fi 斷線 | 每輪連線等待約 30 秒；失敗後延遲並由主迴圈再次嘗試 |
| Broker 連不上 | 每輪使用有限次數遞迴重試（最多 3 次）；耗盡後主迴圈稍後重新嘗試 |
| 感測器回傳 None 或讀取逾時 | 記錄異常，跳過無效值，不發佈該筆資料，藍燈提示 |
| MQTT 發佈或接收失敗 | 清除失效的連線，稍後重連並重新訂閱 |
| ESP32 斷電後重新上電 | 儲存在裝置上的 `main.py` 自動啟動，重新初始化硬體與建立 Wi-Fi、MQTT 連線 |

## 6. 安裝與執行步驟

> 本節為可重現安裝流程的初稿。ESP32 與 Node-RED 的原型已實際操作；電腦端 uv 專案、可匯入的 flow.json 及獨立設定檔仍需整理與驗證後才能視為完整交付；系統架構圖及爆炸圖已收錄。

### 6.1 預計 Repository 結構

```text
Repository 根目錄/
├── README.md
├── .gitignore
├── pyproject.toml
├── uv.lock
├── src/
│   ├── main.py
│   └── storage.py
├── esp32/
│   ├── main.py
│   └── wifi_config.example.py
├── node-red/
│   └── flow.json
├── data/
│   └── readings.csv（電腦端程式執行後產生）
└── docs/
    ├── architecture.webp
    └── exploded_view.webp
```

`pyproject.toml` 與 `uv.lock` 預計放在根目錄，以便從 Repository 根目錄執行老師指定的命令。這是預計的結構，不表示上述檔案都已建立。

### 6.2 前置環境

- 電腦：Windows、Python、uv、Thonny、Eclipse Mosquitto、Node-RED。
- Node-RED 安裝本專題使用的傳統版 `node-red-dashboard`。
- ESP32 已安裝相容的 MicroPython 韌體及 `umqtt.simple`。
- ESP32 與 Broker 電腦可透過同一區域網路互相通訊。

### 6.3 設定私密連線資訊

待將原本 ESP32 程式中的 Wi-Fi 與 MQTT 設定移出，使用 `esp32/wifi_config.example.py` 提供不含真實密碼的示範。

在自己的電腦複製該示範文件為 `esp32/wifi_config.py`，填入 Wi-Fi SSID、Wi-Fi 密碼、Broker 電腦的當前區域網路 IP、Port 和 MQTT 帳密。將真正的 `wifi_config.py` 及任何含密碼的設定檔排除於版本控制之外。

設定檔完成後，ESP32 的 `main.py` 須改成從 `wifi_config.py` 讀取，而非在公開程式中寫死密碼。

### 6.4 啟動 Mosquitto

啟動本機 Broker，確認其 1883 埠可供同區域網路的 ESP32 連線。使用已設定的帳號驗證，並僅在可信任的區域網路內開放必要的連線，不將未啟用 TLS 的服務直接暴露至網際網路。

Node-RED 若和 Broker 同在一台電腦，可使用 `127.0.0.1:1883`。ESP32 則須使用 Broker 電腦的區域網路 IP，不可使用 `127.0.0.1`。

### 6.5 電腦端 uv 安裝與執行（待完成）

本專題規劃以電腦端 Python 程式支援無 ESP32 硬體時的測試，並處理 CLI 輸入、MQTT 資料接收／驗證及資料儲存。完成 `src/main.py`、`src/storage.py` 與依賴設定、產生鎖定檔之後，在 Repository 根目錄的 PowerShell 輸入：

```powershell
uv sync
uv run src/main.py
```

以上是老師要求的目標命令，尚未驗證目前專案可執行；ESP32 的 MicroPython 程式不能直接交由電腦上的 uv 執行。完成後應再次測試有硬體、無硬體及 Broker 未啟動的情況，並更新本節的實際輸入及執行結果。

### 6.6 匯入 Node-RED Flow（待匯出）

1. 啟動 Node-RED，開啟 `http://localhost:1880`。
2. 選擇選單 → Import，匯入本專案的 `node-red/flow.json`。
3. 確認 MQTT in 訂閱的 Topic 正確，並設定本機 Broker 的 IP、Port 與個人帳密（勿將真實帳密匯入公開檔案）。
4. 按 Deploy。
5. 開啟 `http://localhost:1880/ui` 查看傳統版 Dashboard。

待匯出實際 Flow 檔案並於乾淨的 Node-RED 環境驗證匯入流程。

### 6.7 ESP32 實機執行

1. 依接線表組裝 ESP32、DHT11 與 RGB LED。
2. 以 USB 資料線將 ESP32 接到電腦，開啟 Thonny，選擇 MicroPython (ESP32) 直譯器。
3. 將已拆除明文連線資訊的 `esp32/main.py` 和本機設定檔存入 MicroPython 裝置。
4. 確認 Broker、Wi-Fi 與 Node-RED 皆已啟動。
5. 執行程式，查看 Thonny 是否出現 `MQTT connected` 與 `PUBACK received`。
6. 開啟 MQTT Explorer 或 Node-RED Debug，確認真實感測資料持續更新。
7. 將程式正確存為 ESP32 的 `main.py` 後，重新供電可自動啟動。依簡報第 14 頁的測試紀錄，拔除 USB 再接回及暫時關閉熱點後重新開啟皆測試通過；若改接行動電源，仍需確認該供電方式與最新設定下能持續傳輸。

### 6.8 程式架構與遞迴設計

| 執行位置／檔案 | 功能 | 目前狀態 |
| --- | --- | --- |
| ESP32：`esp32/main.py` | Wi-Fi 及 MQTT 連線、感測器讀取、RGB LED、JSON 發佈與訂閱、遞迴重試 | 原型已實作；待分離私密設定後上傳 |
| 電腦：`src/main.py` | CLI、MQTT 訂閱與資料接收 | 規劃中 |
| 電腦：`src/storage.py` | JSON 解析與欄位驗證、CSV 寫入、歷史資料平均值計算 | 規劃中 |
| `data/readings.csv` | 保存歷史量測紀錄 | 規劃中，由電腦端程式產生 |

依目前可確認的 ESP32 程式版本，主要函式包含 `wifi_connect()`、`retry_connect()`、`read_dht11()`、`classify_humidity()`、`set_led()`。其中 `retry_connect(remaining)` 每次連線失敗且仍有次數時延遲後呼叫自身，將剩餘次數減一；成功回傳 MQTT client 物件，重試耗盡或 Wi-Fi 斷線回傳 `None`，由主迴圈稍後重新嘗試。本設計避免無限制的遞迴堆疊。

### 6.9 測試案例與驗證結果（依期末簡報第 14 頁紀錄）

| 測試項目 | 方法 | 預期結果 | 簡報記錄 |
| --- | --- | --- | --- |
| 正常溫濕度監測 | 啟動 ESP32 讀取 DHT11 | 持續讀取及發佈資料 | 通過 |
| MQTT 資料傳輸 | 發佈與訂閱指定 Topic | Broker 成功接收及轉發 | 通過 |
| Dashboard 即時更新 | 持續傳送感測資料 | 儀表板與趨勢圖更新 | 通過 |
| Broker 連線失敗 | 使用無法連線的 Broker IP | 有限次數遞迴重試，耗盡後再次嘗試 | 通過 |
| 感測器讀取異常 | DHT11 讀取逾時 | 跳過無效資料，繼續監測 | 通過 |
| 斷電後重新上電 | 拔除 USB 再插入 | 自動啟動並恢復資料傳輸 | 通過 |
| Wi-Fi 中途斷線 | 暫時關閉熱點再重新開啟 | 恢復網路及 MQTT 連線 | 通過 |
| 濕度分級警示 | 測試不同濕度區間 | LED 顯示對應顏色 | 通過 |
| 電腦端 CSV 儲存與統計 | 訂閱資料並寫入 CSV | 產生歷史檔案、可查詢平均值 | 尚未完成驗證 |
| 無硬體 uv 執行 | 拔除 ESP32，執行電腦端程式 | 程式可處理未收到資料的情境而不崩潰 | 尚未完成驗證 |

前八項為使用者簡報記錄的原型測試結果，並非本次文件修訂時重新執行的測試；第九、十項尚未提供實作結果。

## 7. 已知問題與未來工作

### 7.1 已知問題

- 前期學校 Broker 的 Topic 顯示與連線遇到問題；排查連線參數後改採本機 Mosquitto，成功收發感測訊息。
- 切換 Wi-Fi 或手機熱點時，Broker 電腦的 IP 可能改變，需重新確認設定。
- DHT11 偶爾出現讀取逾時，透過例外處理跳過異常資料。
- USB 線材或通訊異常可能造成 Thonny EOF；曾更換 USB 線後恢復程式執行。
- Node-RED 儀表曾無資料，先使用 Inject 模擬測試，再以真實 MQTT 數據確認。
- 目前使用本機區域網路未加密 MQTT，未部署正式遠端安全連線。
- 未完成長期防霉成效驗證。
- 電腦端 uv 專案、CLI、持久化紀錄、模組切分、公開用設定檔和 Flow 匯出需要在正式提交前確認完成或誠實標示限制。

### 7.2 未來工作

- 改善感測器精度。
- 完成規劃中的 CSV 紀錄與統計，後續擴充長期歷史資料庫及趨勢分析。
- 整合手機通知。
- 整合風扇或除濕設備，提供主動環境控制。
- 評估 AI 預測模型，以長期資料分析高濕度風險。

## 8. 參考資料與 AI 使用聲明

### 8.1 參考資料

- 115-1 基礎程式設計（一）課堂教材及周永振老師示範程式。
- [MicroPython — Quick reference for the ESP32](https://docs.micropython.org/en/latest/esp32/quickref.html)
- [OASIS — MQTT Version 3.1.1](https://docs.oasis-open.org/mqtt/mqtt/v3.1.1/os/mqtt-v3.1.1-os.html)
- [Eclipse Mosquitto — Documentation](https://mosquitto.org/man/mosquitto-8.html)
- [MQTT Explorer](https://mqtt-explorer.com/)
- [Node-RED — MQTT Recipes](https://cookbook.nodered.org/mqtt/)
- [Node-RED Dashboard（傳統版）](https://flows.nodered.org/node/node-red-dashboard)
- [Astral uv — Locking and syncing](https://docs.astral.sh/uv/concepts/projects/sync/)

查閱日期：2026 年 12 月 21 日。

### 8.2 AI 使用聲明

本專題使用 OpenAI ChatGPT 作為開發及學習輔助工具，協助專題規劃、程式設計與修改（包含遞迴及例外處理）、MQTT 連線除錯、Node-RED 設定協助、Mosquitto 建置資料查詢、簡報架構及示意圖輔助，以及本 README 整理。

本人負責硬體組裝與實際操作、GPIO 腳位與連線參數調整、Mosquitto 建置、Node-RED Flow 與 Dashboard 設定、硬體及通訊問題排查，以及實際程式執行、感測資料接收與截圖記錄。AI 提供的程式及建議透過實際執行結果進行討論及修正。測試模擬值與真實感測值分開說明，尚未驗證的功能不宣稱通過。

<!-- 提交前依照實際完成的項目修正聲明、補齊所有待辦與圖檔，並確認公開 Repository 無任何明文密碼。 -->
