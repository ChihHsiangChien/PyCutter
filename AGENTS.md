## **AI Agent 專案規格書：Linux 智慧切割傳送器 (PyCutter)**

### **1\. 專案目標 (Project Objective)**

## **開發一個輕量化的 Linux 桌面應用程式，能夠讀取 SVG 檔案，自動轉換為 HPGL 指令，並透過 序列埠 (Serial Port) 實時監控並「節流傳送」給割字機，解決硬體緩衝區溢位導致的停機問題。**

## ---

### **2\. 技術棧要求 (Tech Stack)**

* ## **語言： Python 3.10+**

* ## **GUI 框架： Tkinter (內建，確保輕量) 或 PyQt6**

* ## **向量處理： svgpathtools (解析 SVG)**

* ## **硬體通訊： pyserial (串列埠通訊)**

* ## **多執行緒： threading (分離 UI 與傳送邏輯)**

## ---

### **3\. 核心功能模組 (Functional Modules)**

#### **A. 檔案與路徑處理 (SVG to HPGL)**

* ## **自動解析： 將 SVG 中的 \<path\>, \<rect\>, \<circle\> 轉換為點座標。**

* ## **動態離散化 (Adaptive Sampling)： \* 直線僅保留端點。**

  * ## **曲線根據半徑自動決定點數，確保點間距落在 0.5mm \~ 1.0mm。**

* ## **單位換算： 固定比例 $1\\text{ mm} \= 40\\text{ plotter units}$ ($1016\\text{ DPI}$)。**

* ## **路徑優化： 實作簡單的「最近鄰算法」，減少抬刀移動的空跑距離。**

#### **B. 硬體連線管理 (Connection Manager)**

* ## **自動偵測： 啟動時掃描 /dev/ttyUSB\* 與 /dev/ttyACM\*。**

* ## **連線選單： 下拉式選單切換 Port，支援重新整理。**

* ## **通訊設定： 預設 9600 鮑率，支援 RTS/CTS 硬體流控 設定。**

#### **C. 視覺化監控畫布 (Live Monitor)**

* ## **同步繪圖： 當指令送出時，畫布上的游標同步移動並繪製線條。**

* ## **座標縮放： 自動將 HPGL 萬級座標縮放至 600x400 的視窗內。**

* ## **顏色區分： 抬刀 (PU) 用灰色虛線，下刀 (PD) 用紅色實線。**

#### **D. 流量控制傳送引擎 (Throttled Sender)**

* ## **逐行傳送： 讀取 HPGL 陣列，一條一條 ser.write()。**

* ## **智慧延遲： 提供滑桿調整 Inter-step Delay (預設 0.05s)。**

* ## **暫停/終止： 支援切割中途立即停止通訊。**

## ---

### **4\. 使用者介面需求 (UI Requirements)**

* ## **頂部列： Port 選擇、連接按鈕、重新整理按鈕。**

* ## **左側邊欄： \* 速度延遲設定 (Slider)。**

  * ## **曲線平滑度設定 (Slider)。**

  * ## **檔案選擇按鈕。**

* ## **中央區域： 繪圖監控大畫布。**

* ## **底部狀態列： 顯示 當前指令/總指令數、預計剩餘時間、連線狀態。**

## ---

### **5\. AI Agent 的開發任務分解 (Task Breakdown)**

## **你可以要求 Agent 按照以下順序執行：**

1. ## **Task 1: 編寫一個獨立的 Scanner 類別，列出 Linux 所有序列埠。**

2. ## **Task 2: 使用 svgpathtools 編寫轉換邏輯，輸入 SVG 路徑，輸出符合 1016 DPI 的 HPGL 字串列表。**

3. ## **Task 3: 建立 Tkinter 主視窗，包含 Canvas 繪圖與基本的 UI 佈局。**

4. ## **Task 4: 整合 pyserial 傳送引擎，確保在 threading 模式下運作。**

5. ## **Task 5: 優化：加入 stty 權限檢查邏輯，若無權限則彈窗提示。**

## ---

### **6\. 預期錯誤處理 (Error Handling)**

* ## **Permission Denied: 提示使用者執行 sudo usermod \-aG dialout $USER。**

* ## **Disconnected: 若傳送中 USB 拔除，應立即捕捉異常並停止計時。**

* ## **Scale Error: 若圖檔太大超過畫布，應具備 Fit to Canvas 的自動縮放邏輯。**

## ---

### **給 AI Agent 的 Prompt (範例指令)**

## **「請根據上述規格書，使用 Python 實作一個 Linux 專用的 SVG 切割控制軟體。重點在於實現 SVG 直接轉 HPGL 並透過 pyserial 逐行延遲傳送。請確保 UI 使用 Tkinter，且傳送邏輯必須放在獨立執行緒以防止視窗卡死。」**

## 

##  **AI Agent 專案規格書：Linux 智慧切割傳送器 (PyCutter)**

### **1\. 專案目標 (Project Objective)**

開發一個輕量化的 Linux 桌面應用程式，能夠讀取 **SVG** 檔案，自動轉換為 **HPGL** 指令，並透過 **序列埠 (Serial Port)** 實時監控並「節流傳送」給割字機，解決硬體緩衝區溢位導致的停機問題。

---

### **2\. 技術棧要求 (Tech Stack)**

* **語言：** Python 3.10+  
* **GUI 框架：** Tkinter (內建，確保輕量) 或 PyQt6  
* **向量處理：** svgpathtools (解析 SVG)  
* **硬體通訊：** pyserial (串列埠通訊)  
* **多執行緒：** threading (分離 UI 與傳送邏輯)

---

### **3\. 核心功能模組 (Functional Modules)**

#### **A. 檔案與路徑處理 (SVG to HPGL)**

* **自動解析：** 將 SVG 中的 \<path\>, \<rect\>, \<circle\> 轉換為點座標。  
* **動態離散化 (Adaptive Sampling)：** \* 直線僅保留端點。  
  * 曲線根據半徑自動決定點數，確保點間距落在 **0.5mm \~ 1.0mm**。  
* **單位換算：** 固定比例 $1\\text{ mm} \= 40\\text{ plotter units}$ ($1016\\text{ DPI}$)。  
* **路徑優化：** 實作簡單的「最近鄰算法」，減少抬刀移動的空跑距離。

#### **B. 硬體連線管理 (Connection Manager)**

* **自動偵測：** 啟動時掃描 /dev/ttyUSB\* 與 /dev/ttyACM\*。  
* **連線選單：** 下拉式選單切換 Port，支援重新整理。  
* **通訊設定：** 預設 9600 鮑率，支援 **RTS/CTS 硬體流控** 設定。

#### **C. 視覺化監控畫布 (Live Monitor)**

* **同步繪圖：** 當指令送出時，畫布上的游標同步移動並繪製線條。  
* **座標縮放：** 自動將 HPGL 萬級座標縮放至 600x400 的視窗內。  
* **顏色區分：** 抬刀 (PU) 用灰色虛線，下刀 (PD) 用紅色實線。

#### **D. 流量控制傳送引擎 (Throttled Sender)**

* **逐行傳送：** 讀取 HPGL 陣列，一條一條 ser.write()。  
* **智慧延遲：** 提供滑桿調整 Inter-step Delay (預設 0.05s)。  
* **暫停/終止：** 支援切割中途立即停止通訊。

---

### **4\. 使用者介面需求 (UI Requirements)**

* **頂部列：** Port 選擇、連接按鈕、重新整理按鈕。  
* **左側邊欄：** \* 速度延遲設定 (Slider)。  
  * 曲線平滑度設定 (Slider)。  
  * 檔案選擇按鈕。  
* **中央區域：** 繪圖監控大畫布。  
* **底部狀態列：** 顯示 當前指令/總指令數、預計剩餘時間、連線狀態。

---

### **5\. AI Agent 的開發任務分解 (Task Breakdown)**

你可以要求 Agent 按照以下順序執行：

1. **Task 1:** 編寫一個獨立的 Scanner 類別，列出 Linux 所有序列埠。  
2. **Task 2:** 使用 svgpathtools 編寫轉換邏輯，輸入 SVG 路徑，輸出符合 1016 DPI 的 HPGL 字串列表。  
3. **Task 3:** 建立 Tkinter 主視窗，包含 Canvas 繪圖與基本的 UI 佈局。  
4. **Task 4:** 整合 pyserial 傳送引擎，確保在 threading 模式下運作。  
5. **Task 5:** 優化：加入 stty 權限檢查邏輯，若無權限則彈窗提示。

---

### **6\. 預期錯誤處理 (Error Handling)**

* **Permission Denied:** 提示使用者執行 sudo usermod \-aG dialout $USER。  
* **Disconnected:** 若傳送中 USB 拔除，應立即捕捉異常並停止計時。  
* **Scale Error:** 若圖檔太大超過畫布，應具備 Fit to Canvas 的自動縮放邏輯。

---

### **給 AI Agent 的 Prompt (範例指令)**

「請根據上述規格書，使用 Python 實作一個 Linux 專用的 SVG 切割控制軟體。重點在於實現 **SVG 直接轉 HPGL** 並透過 **pyserial 逐行延遲傳送**。請確保 UI 使用 Tkinter，且傳送邏輯必須放在獨立執行緒以防止視窗卡死。」

