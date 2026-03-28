import usb.core
import usb.util
import time

VID = 0x4348
PID = 0x5584
OUT_ENDPOINT = 0x02  # 根據你的偵查結果修改為 0x02

dev = usb.core.find(idVendor=VID, idProduct=PID)

if dev:
    try:
        if dev.is_kernel_driver_active(0):
            dev.detach_kernel_driver(0)
        dev.set_configuration()
        
        # 發送一個簡單的正方形路徑測試
        # IN: 初始化; SP1: 選刀; PA: 絕對座標移動; PD: 下刀; PU: 抬刀
        test_cmd = "IN;SP1;PA500,500;PD1000,500;PD1000,1000;PD500,1000;PD500,500;PU0,0;"
        
        print(f"正在往 {hex(OUT_ENDPOINT)} 發送測試指令...")
        dev.write(OUT_ENDPOINT, test_cmd.encode())
        print("指令已送出！請觀察機器動作。")
        
    except Exception as e:
        print(f"發生錯誤: {e}")
else:
    print("找不到裝置")
