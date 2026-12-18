# **Pi + PC 雙機協作智慧閉眼監測系統（即時網頁與蜂鳴提醒）**

本專案使用接在 Windows 電腦上的 USB 攝影機擷取影像，透過 OpenCV 與 MediaPipe Face Mesh 追蹤眼睛特徵點。當**雙眼開合值都低於 0.050 且持續滿 3 秒**，電腦會透過區域網路通知 Raspberry Pi 4 驅動蜂鳴器。睜眼後停止鳴叫，同一次閉眼只計一次警報。

本機網頁整合即時影像、左右眼開合值、閉眼秒數與警報次數。影像只在電腦端處理，程式不錄影，樹莓派只接收蜂鳴器的開關訊號。

## **專案分工**

| 裝置 | 需要的資料夾 | VS Code 執行檔 |
| --- | --- | --- |
| Raspberry Pi | [raspberry_pi](./raspberry_pi/) | [run_demo.py](./raspberry_pi/run_demo.py) |
| Windows 電腦 | [windows_pc](./windows_pc/) | [pc_client.py](./windows_pc/pc_client.py) |

```text
final_project/
├── raspberry_pi/
│   ├── run_demo.py
│   └── buzzer.py
├── windows_pc/
│   ├── pc_client.py
│   ├── focus.py
│   ├── dashboard.py
│   ├── index.html
│   └── requirements.txt
├── README.md
├── Focus_N96154247.pdf
└── .gitignore
```

## **第一次使用：已經把 GitHub 專案 clone 到樹莓派**

樹莓派保留原本的儲存庫。Windows 只需要複製 **整個 `windows_pc` 資料夾**，不需要再 clone 一次。單獨下載 `pc_client.py` 會找不到 `focus.py`。

1. 在樹莓派的 VS Code Remote - SSH 終端機執行 `hostname -I`，記下與 Windows 同網段的 IP。
2. 在 **Windows 本機 PowerShell** 執行以下指令。依提示輸入樹莓派帳號、IP 和 SSH 密碼。範例假設儲存庫位於樹莓派家目錄下的 `lab/MCAS-2026-IOT`。

```powershell
$piUser = Read-Host "樹莓派帳號"
$piIP = Read-Host "樹莓派 IP"
scp -r "${piUser}@${piIP}:~/lab/MCAS-2026-IOT/final_project/windows_pc" "$HOME\Downloads"
cd "$HOME\Downloads\windows_pc"
code .
```

3. 在新開的本機視窗中，確認左側可以看到上方列出的 5 個 Windows 檔案。首次使用請先完成下方「環境安裝」。

若 Windows 已下載完整 ZIP，請先全部解壓縮，直接開啟其中的 `windows_pc` 資料夾即可，免用 SCP。

## **每次啟動 Demo**

1. **樹莓派遠端視窗**：在 `raspberry_pi` 執行 `python3 run_demo.py`。看到 `READY GPIO17` 後保持終端機開啟。若已在等待連線，直接進行下一步。
2. **Windows 本機視窗**：在 `windows_pc` 開啟 `pc_client.py`，按右上角 ▶「執行 Python 檔案」，輸入樹莓派 IP 後按 Enter。
3. **Windows 瀏覽器**：等攝影機啟動，網頁會自動開啟。若沒有，請開啟 Windows 終端機「監測網頁」後方的實際網址。只啟動樹莓派時，這個網址還不能使用。

[閱讀技術報告（PDF，3 頁）](./Focus_N96154247.pdf)

---

## **系統架構**

| 節點 | 角色 | 主要技術 |
| --- | --- | --- |
| Windows 電腦（影像處理端） | 擷取 USB 攝影機影像、計算雙眼開合值、計時並發送提醒指令 | Python 3.11、OpenCV、MediaPipe Face Mesh、TCP Client |
| Raspberry Pi 4（硬體控制端） | 接收指令並控制蜂鳴器 | Python 3.13.5、`RPi.GPIO`、PWM、TCP Server（Port `5068`） |
| Windows 本機瀏覽器（監測介面） | 顯示即時畫面、眼睛狀態與警報統計 | Python `http.server`、HTML、JavaScript、Canvas（預設 Port `8080`） |

```text
USB 攝影機 → Windows 電腦 → 本機網頁（預設 127.0.0.1:8080）
                    │
                    └─ TCP 5068 → Raspberry Pi → GPIO17 → 蜂鳴器
```

電腦送出 `1` 時，樹莓派以 1 kHz、30% 占空比驅動蜂鳴器。收到 `0`、連線中斷或連續 2 秒收不到資料時，樹莓派會停止鳴叫。

> 兩台裝置需使用同一個可信任的區域網路。蜂鳴器接收埠沒有登入驗證，請勿將 TCP 5068 公開到網際網路。監測網頁只允許 Windows 本機存取。

---

## **硬體需求與接線**

### **準備器材**

- Raspberry Pi 4、電源與已安裝作業系統的 microSD 卡
- Windows 電腦與 USB 攝影機各 1 台
- 課堂 Lab 3 使用的雙腳 PWM 蜂鳴器 1 個
- 杜邦線 2 條

### **蜂鳴器接線表**

樹莓派斷電後，依照下表連接 40-pin 排針。USB 攝影機接在 **Windows 電腦**。

| 蜂鳴器 | Pi 實體腳位 | BCM 編號／功能 | 用途 |
| --- | --- | --- | --- |
| 正極（＋） | Pin 11 | `GPIO17` | 輸出 PWM 訊號 |
| 負極（－） | Pin 9 | `GND` | 接地 |

> `buzzer.py` 採用 BCM 編號，所以設定為 `PIN = 17`，對應實體 Pin 11。此接法適用於本專案使用的課堂蜂鳴器。

---

## **檔案結構**

樹莓派端指令在 `raspberry_pi` 中執行，Windows 端指令在 `windows_pc` 中執行。

| 執行位置 | 檔案 | 功能 |
| --- | --- | --- |
| Raspberry Pi | `run_demo.py` | 啟動樹莓派接收端 |
| Raspberry Pi | `buzzer.py` | 監聽 TCP 5068，控制 GPIO17 與斷線停響 |
| Windows | `pc_client.py` | 讀取樹莓派 IP，啟動完整監測 |
| Windows | `focus.py` | 影像辨識、閉眼判定、警報計時與傳送指令 |
| Windows | `dashboard.py`、`index.html` | 提供本機網頁、即時影像及狀態資料 |
| Windows | `requirements.txt` | 指定影像處理套件版本 |

---

## **環境安裝**

### **1. Raspberry Pi 端（Debian 13 Trixie）**

在 VS Code 的 **Remote - SSH 視窗**開啟樹莓派終端機，切換至專案目錄並查詢區網 IP。

```bash
cd ~/lab/MCAS-2026-IOT/final_project/raspberry_pi
hostname -I
python3 -c "import RPi.GPIO as GPIO; print('GPIO OK', GPIO.VERSION)"
```

若已顯示 `GPIO OK`，即可進入啟動步驟。若缺少模組，本專案使用的 Trixie 環境可安裝下列套件。

```bash
sudo apt update
sudo apt install -y python3-rpi-lgpio
```

樹莓派只負責蜂鳴器控制，不需要安裝 Windows 端的影像處理套件。

### **2. Windows 電腦端（PowerShell）**

在 Windows **本機 VS Code 視窗**開啟電腦上的 `windows_pc`，確認終端機位於包含 `requirements.txt` 的目錄。第一次使用時，以 Python 3.11 建立虛擬環境。

```powershell
py -3.11 -m venv "$HOME\FocusIoT311"
& "$HOME\FocusIoT311\Scripts\python.exe" -m pip install -r requirements.txt
& "$HOME\FocusIoT311\Scripts\python.exe" -c "import cv2, mediapipe as mp; print(cv2.__version__, mp.__version__); print(mp.solutions.face_mesh.FaceMesh)"
```

本專案使用 `mediapipe==0.10.21` 與 `opencv-contrib-python==4.11.0.86`。在 VS Code 按 `Ctrl+Shift+P`，選擇 **Python: Select Interpreter**，指定剛建立的 `FocusIoT311\Scripts\python.exe`。

---

## **啟動方式**

### **1. 先啟動 Raspberry Pi**

在遠端視窗開啟 `run_demo.py`，按右上角 ▶ **執行 Python 檔案**，或在終端機執行以下指令。

```bash
python3 run_demo.py
```

看到以下訊息後，保持終端機開啟。

```text
預設監控網址 http://127.0.0.1:8080/ （若埠被占用，以 Windows 的 pc_client.py 顯示網址為準）
READY GPIO17
等待筆電連線，按 Ctrl+C 結束
```

### **2. 再啟動 Windows 電腦**

在本機視窗開啟 `pc_client.py`，按 ▶ 執行並輸入剛才查到的樹莓派 IP。也可以使用 PowerShell。

```powershell
& "$HOME\FocusIoT311\Scripts\python.exe" pc_client.py
```

連線成功後，樹莓派會顯示連線來源。電腦讀到第一張影像後會自動開啟本機監測網頁。若瀏覽器沒有自動開啟，請使用 Windows 終端機列出的實際網址。

### **3. 結束監測**

先按網頁右上角的「結束監測」，再回到樹莓派終端機按 `Ctrl+C`。若只關閉瀏覽器分頁，電腦端在停止收到影像請求約 8 秒後會退出。重新啟動時警報次數從零開始。

### **只預覽本機網頁**

若不接樹莓派，可在 Windows 使用下列指令。此模式只顯示畫面提醒，不會驅動蜂鳴器。

```powershell
& "$HOME\FocusIoT311\Scripts\python.exe" focus.py
```

---

## **操作說明**

### **閉眼判定與提醒**

| 使用情境 | 判定條件 | 網頁與蜂鳴器反應 |
| --- | --- | --- |
| 睜眼 | 任一眼開合值大於或等於 `0.050` | 顯示「睜眼」，計時歸零並停止鳴叫 |
| 眨眼或短暫閉眼 | 雙眼均低於門檻，未滿 3 秒 | 顯示閉眼秒數，不鳴叫 |
| 持續閉眼 | 雙眼均低於門檻達 3 秒 | 顯示「閉眼過久」，蜂鳴器響起，警報次數加一 |
| 維持閉眼 | 同一次警報尚未解除 | 持續鳴叫，不重複計次 |
| 人臉暫時消失 | 尚未觸發警報 | 暫停計時最多 0.35 秒，超過後重新計時 |
| 警報中失去人臉 | 無法取得有效眼睛資料 | 停止鳴叫並清除計時 |

程式以兩個眼角決定眼睛寬度及方向，量測三組上下眼皮特徵點在垂直於眼角連線方向的間距。

```text
單眼開合值 = (間距 1 + 間距 2 + 間距 3) / (3 × 眼寬)
閉眼條件   = max(左眼開合值, 右眼開合值) < 門檻
```

投影保留正負號。負值表示模型估計的上下眼皮點交錯。光線、頭部角度和鏡頭距離都可能影響數值，系統僅能偵測閉眼行為，無法直接判斷注意力或疲勞程度。

### **Demo 展示流程**

按 `F11` 將網頁切換為全螢幕。先正常眨眼，再瞇眼約 4 秒，觀察警報次數是否保持不變。接著完全閉眼約 5 秒，確認蜂鳴器響起，睜眼後確認停響且次數只增加一次。錄製影片時請開啟錄影軟體的麥克風，以收錄實體蜂鳴器聲音。

---

## **常見設定**

| 參數 | 專案設定 | 位置與用途 |
| --- | --- | --- |
| `THRESHOLD` | `0.050` | `focus.py`，數值越低，越難判為閉眼 |
| `LIMIT` | `3.0` 秒 | `focus.py`，觸發警報前的閉眼時間 |
| 攝影機索引 | `1` | `focus.py` 的 `VideoCapture` 第一個參數 |
| `FOCUS_PI_IP` | 未指定 | `pc_client.py` 優先讀取命令列參數，再讀取環境變數，最後提示手動輸入 |
| `PIN` | `17` | `buzzer.py`，BCM 編號，對應實體 Pin 11 |
| TCP 接收埠 | `5068` | `buzzer.py`、`focus.py`，兩端須一致 |
| 網頁位址 | `127.0.0.1:8080` | `dashboard.py`，只允許本機連線。8080 不可用時先試 8081，再由系統分配 |

---

## **疑難排解**

| 問題 | 排查方式 |
| --- | --- |
| 出現 `can't open file ... focus.py` 或 `[Errno 2]` | 看錯誤中的路徑。若是 `Downloads\focus.py`，代表啟動了最外層的單檔。請複製整個 `windows_pc`，改執行裡面的 `pc_client.py`。 |
| 8080 被 VS Code 占用 | 不必關閉 VS Code。使用 Windows 端顯示的網址，通常是 `http://127.0.0.1:8081/`。 |
| 樹莓派停在「等待筆電連線」 | 接收端已就緒。切換到 Windows 本機執行 `pc_client.py`，不要在 SSH 視窗執行它。 |
| 顯示「5068 已被使用」 | 檢查是否已有接收端執行。可在樹莓派用 `ss -ltnp 'sport = :5068'` 檢查，避免重複啟動。 |
| 電腦連線逾時 | 重新執行 `hostname -I` 確認 IP。確認兩台裝置在同一區網，並檢查 TCP 5068 是否可連線。 |
| 畫面全黑或顯示 Start DroidCam | 關閉其他相機程式，將 `focus.py` 的攝影機索引一起改為 `0` 或其他實體鏡頭編號。 |
| 找不到 `cv2` 或 `mp.solutions` | 確認 VS Code 使用正確的 Python 3.11 環境，再依 `requirements.txt` 安裝指定版本。 |
| MediaPipe 載入模型時出現 `FileNotFoundError` | 本專案測試時曾遇到中文路徑問題。可在全英文路徑重建虛擬環境並重新選擇直譯器。 |
| 網頁可用但蜂鳴器無聲 | 確認執行的是 `pc_client.py`，並確認雙眼連續低於門檻滿 3 秒。若仍無聲，確認樹莓派已顯示連線來源，並在斷電後檢查 Pin 11 與 Pin 9 的接線。 |
| 網頁顯示「監測中斷」 | 查看電腦端終端機。若程式已退出，重新啟動電腦端並保持網頁在前景，避免瀏覽器長時間暫停影像請求。 |
