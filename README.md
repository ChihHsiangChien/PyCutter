# PyCutter - Linux 智慧切割工作站

PyCutter 是一款專為 Linux 設計的輕量化割字機控制軟體。它能夠讀取 SVG 向量檔案，自動轉換為 HPGL 指令，並提供直觀的物理空間校正、即時速度控制與專業的刀尖補償功能。

特別針對採用 **CH341 (VID: 0x4348, PID: 0x5584)** 晶片的割字機進行了 USB Bulk 傳輸最佳化。

---

## 核心特色

- **機器導向視角**：畫布與控制鍵完全符合你面對機器時的物理方向（原點位於右下角）。
- **原點校正系統**：支援手動微調 (Jog)，並可隨時將當前位置設為邏輯起點。
- **動態節流傳送**：在切割過程中可實時調整指令間的延遲時間 (Inter-step Delay)，防止硬體緩衝區溢位。
- **專業補償算法**：內建「刀尖補償 (Blade Offset)」解決圓角問題，以及「封口補償 (Overcut)」確保材料完美脫落。
- **實時監控預覽**：同步顯示刀頭物理位置（藍色準星）與設計頁面邊界（綠色虛線）。

---

## 🛠️ 安裝說明

### 1. 系統需求
- Python 3.10+
- Linux 作業系統 (Ubuntu/Debian/Raspberry Pi OS 推薦)

### 2. 環境架設
在專案目錄下執行以下指令：

```bash
# 建立虛擬環境
python3 -m venv venv

# 啟動 (進入) 虛擬環境
source venv/bin/activate

# 安裝依賴庫 (確保已在 venv 內)
pip install -r requirements.txt
```

> **提示**：完成工作後，可以輸入 `deactivate` 退出虛擬環境。若不想進入環境，也可以直接使用 `./venv/bin/python3 pycutter.py` 來啟動程式。

### 3. 權限設定 (重要)
若要存取序列埠或 USB 裝置，請將使用者加入 `dialout` 群組：
```bash
sudo usermod -aG dialout $USER
# 完成後請重新登入或重啟系統
```

---

##  操作指南

### 第一步：連接與讀取
1. 啟動程式：`./venv/bin/python3 pycutter.py`
2. 在頂部 **Port** 選單選擇你的裝置。若使用 USB 直連，請點擊 **Refresh** 並選擇 `USB BULK`。
3. 點擊 **1. Load SVG File** 載入你的設計稿。

### 第二步：校正與定位 (物理空間)
PyCutter 採用 **「面對機器」** 的視角：
- **▲ / ▼**：控制紙張進退 (Paper Feed)。
- **◀ / ▶**：控制刀頭左右橫移 (Blade Move)。
- **SET**：當刀尖移到材料的起始位置後，按下此鍵。此時畫布上的紅線會與藍色準星對齊。

### 第三步：設定切割參數
- **Inter-step Delay**：若機器切到一半停住，請調高此值 (建議 0.05s~0.08s)。**切割中可隨時調整。**
- **Curve Smoothness**：0.2mm 提供最高精度；1.0mm 提供最快速度。
- **Blade Offset**：通常設定為 0.25mm。若發現正方形切出來角不尖，請微調此值。
- **Overcut**：設定為 1.0mm，確保每個閉合圖形都有重疊切割，方便撕除。

### 第四步：預覽與發送
1. 拉動 **Preview Step** 滑桿，確認切割順序是否正確。
2. 檢查紅色路徑是否完全落在綠色 A4 頁面框內。
3. 點擊 **SEND CUT** 開始切割。

---

## ⚠️ 故障排除

| 問題 | 可能原因 | 解決方法 |
| :--- | :--- | :--- |
| **微調 (Jog) 沒反應** | 機器處於離線狀態 | 確保機器面板顯示為「Online」或「Remote」。 |
| **Resource Busy** | 裝置被其他程式占用 | 關閉其他割字軟體，或重新拔插 USB。 |
| **Operation Timeout** | USB 通訊掛起 | PyCutter 會自動嘗試重置，若持續發生請重啟機器。 |
| **路徑變形或圓角** | 缺少刀尖補償 | 請在 Section 2 設定 Blade Offset 並點擊 Apply。 |

---

