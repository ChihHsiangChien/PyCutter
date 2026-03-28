import usb.core
import usb.util
import time
import sys

VID = 0x4348
PID = 0x5584

def test_jog(cmd):
    print(f"Attempting to send: {cmd}")
    dev = usb.core.find(idVendor=VID, idProduct=PID)
    
    if dev is None:
        print("Device not found!")
        return

    try:
        # 1. Handle Kernel Driver
        if dev.is_kernel_driver_active(0):
            print("Detaching kernel driver...")
            dev.detach_kernel_driver(0)
        
        # 2. Reset (Crucial for stability)
        print("Resetting device...")
        dev.reset()
        time.sleep(1.0)
        
        # 3. Set Configuration
        dev.set_configuration()
        
        # 4. Find Endpoint
        cfg = dev.get_active_configuration()
        intf = cfg[(0,0)]
        ep = usb.util.find_descriptor(
            intf,
            custom_match=lambda e: usb.util.endpoint_direction(e.bEndpointAddress) == usb.util.ENDPOINT_OUT
        )
        
        if ep is None:
            print("No OUT endpoint found!")
            return

        # 5. Write command
        print(f"Writing to endpoint {hex(ep.bEndpointAddress)}...")
        # Send an explicit initialization string first
        init_str = "IN;PA;VS10;"
        dev.write(ep.bEndpointAddress, init_str.encode('utf-8'))
        time.sleep(0.1)
        
        dev.write(ep.bEndpointAddress, cmd.encode('utf-8'))
        print("Write successful!")

    except Exception as e:
        print(f"Error occurred: {str(e)}")
    finally:
        usb.util.dispose_resources(dev)
        print("Resources disposed.")

if __name__ == "__main__":
    # Test a small relative move
    test_jog("PU100,100;")
