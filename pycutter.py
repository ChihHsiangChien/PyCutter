import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import glob, math, threading, time, os, traceback

try: import serial
except ImportError: serial = None
try: import svgpathtools
except ImportError: svgpathtools = None
try:
    import usb.core
    import usb.util
except ImportError: usb = None

class SerialScanner:
    @staticmethod
    def scan(): return glob.glob('/dev/ttyUSB*') + glob.glob('/dev/ttyACM*')

class USBThrottledSender(threading.Thread):
    def __init__(self, vid, pid, hpgl_commands, delay_getter, ui_callback, lock):
        super().__init__()
        self.vid, self.pid, self.hpgl_commands, self.delay_getter, self.ui_callback, self.lock = vid, pid, hpgl_commands, delay_getter, ui_callback, lock
        self.running, self.paused, self.dev = True, False, None

    def run(self):
        with self.lock:
            try:
                self.dev = usb.core.find(idVendor=self.vid, idProduct=self.pid)
                if self.dev is None:
                    self.ui_callback(-1, -1, f"Device not found (VID:{hex(self.vid)})", 0); return
                try: self.dev.reset(); time.sleep(0.5)
                except: pass
                if self.dev.is_kernel_driver_active(0): self.dev.detach_kernel_driver(0)
                self.dev.set_configuration()
                cfg = self.dev.get_active_configuration()
                intf = cfg[(0,0)]
                ep_out = usb.util.find_descriptor(intf, custom_match=lambda e: usb.util.endpoint_direction(e.bEndpointAddress) == usb.util.ENDPOINT_OUT)
                if not ep_out:
                    self.ui_callback(-1, -1, "No OUT endpoint", 0); return

                total = len(self.hpgl_commands); start_time = time.time()
                for i, cmd in enumerate(self.hpgl_commands):
                    while self.paused and self.running: time.sleep(0.1)
                    if not self.running: break
                    data = cmd.encode('utf-8')
                    for j in range(0, len(data), 64):
                        if not self.running: break
                        self.dev.write(ep_out.bEndpointAddress, data[j:j+64], timeout=5000)
                    
                    # Read delay dynamically from slider via the getter function
                    current_delay = float(self.delay_getter())
                    time.sleep(current_delay)
                    
                    elap = time.time() - start_time
                    rem = (elap / (i + 1)) * (total - i - 1)
                    self.ui_callback(i+1, total, cmd, rem)
            except Exception as e:
                self.ui_callback(-1, -1, str(e), 0)
            finally:
                if self.dev: usb.util.dispose_resources(self.dev)

    def stop(self): self.running = False
    def pause(self): self.paused = True
    def resume(self): self.paused = False

class ThrottledSender(threading.Thread):
    def __init__(self, port, baudrate, hpgl_commands, delay_getter, ui_callback):
        super().__init__()
        self.port, self.baudrate, self.hpgl_commands, self.delay_getter, self.ui_callback = port, baudrate, hpgl_commands, delay_getter, ui_callback
        self.running, self.paused, self.ser = True, False, None
    def run(self):
        try:
            self.ser = serial.Serial(self.port, self.baudrate, rtscts=True, timeout=1)
            total = len(self.hpgl_commands); start = time.time()
            for i, cmd in enumerate(self.hpgl_commands):
                while self.paused and self.running: time.sleep(0.1)
                if not self.running: break
                self.ser.write(cmd.encode('utf-8'))
                
                # Read delay dynamically
                current_delay = float(self.delay_getter())
                time.sleep(current_delay)
                
                elap = time.time() - start
                rem = (elap / (i + 1)) * (total - i - 1)
                self.ui_callback(i+1, total, cmd, rem)
        except Exception as e: self.ui_callback(-1, -1, str(e), 0)
        finally:
            if self.ser: self.ser.close()
    def stop(self): self.running = False

class SVGConverter:
    SCALE = 40.0
    @staticmethod
    def parse_dim(s):
        if not s: return None
        s = s.strip().lower()
        if s.endswith('mm'): return float(s[:-2])
        if s.endswith('cm'): return float(s[:-2])*10
        if s.endswith('in'): return float(s[:-2])*25.4
        try: return float(s)
        except: return None

    @staticmethod
    def convert(svg_file, smooth=0.5):
        try:
            paths, attrs, svg_attrs = svgpathtools.svg2paths2(svg_file)
            pw = SVGConverter.parse_dim(svg_attrs.get('width'))
            ph = SVGConverter.parse_dim(svg_attrs.get('height'))
            if not pw or not ph:
                vb = svg_attrs.get('viewBox', '').split()
                if len(vb)==4: pw, ph = float(vb[2]), float(vb[3])
        except: paths, attrs = svgpathtools.svg2paths(svg_file); pw, ph = None, None
        segs = []
        for p in paths:
            if not p: continue
            pts = []
            for sg in p:
                l = sg.length()
                if l < 1e-6: continue
                if isinstance(sg, svgpathtools.Line):
                    if not pts: pts.append(sg.start)
                    pts.append(sg.end)
                else:
                    n = max(2, int(l/smooth))
                    if not pts: pts.append(sg.point(0))
                    for i in range(1, n+1): pts.append(sg.point(i/n))
            if pts:
                clean = []
                for pt in pts:
                    if not clean or abs(clean[-1]-pt)>1e-5: clean.append(pt)
                if len(clean)>=2: segs.append([(p.real, p.imag) for p in clean])
        if not segs: return [], 0, 0
        bx, by = (0, ph) if pw and ph else (min(p[0] for s in segs for p in s), max(p[1] for s in segs for p in s))
        hp_w = pw*40 if pw else (max(p[0] for s in segs for p in s)-min(p[0] for s in segs for p in s))*40
        hp_h = ph*40 if ph else (max(p[1] for s in segs for p in s)-min(p[1] for s in segs for p in s))*40
        final_segs = []
        for s in segs: final_segs.append([((p[0]-bx)*40, (by-p[1])*40) for p in s])
        return final_segs, hp_w, hp_h

class PyCutterApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("PyCutter - SVG Workstation")
        self.geometry("1300x900")
        self.raw_segs, self.hpgl_cmds, self.pw, self.ph = [], [], 0, 0
        self.curr_x, self.curr_y = 0, 0
        self.off_x, self.off_y = 0, 0
        self.sender = None
        self.usb_lock = threading.Lock()
        self.setup_ui()
        self.refresh_ports()
        self.protocol("WM_DELETE_WINDOW", self.on_close)

    def on_close(self):
        if self.sender: self.sender.stop()
        self.destroy()

    def setup_ui(self):
        t = ttk.Frame(self); t.pack(side=tk.TOP, fill=tk.X, padx=5, pady=5)
        self.port_var = tk.StringVar()
        self.port_cb = ttk.Combobox(t, textvariable=self.port_var, state="readonly", width=25); self.port_cb.pack(side=tk.LEFT, padx=5)
        ttk.Button(t, text="Refresh", command=self.refresh_ports).pack(side=tk.LEFT, padx=5)
        self.btn_send = ttk.Button(t, text="SEND CUT", command=self.start_sending); self.btn_send.pack(side=tk.LEFT, padx=20)
        self.btn_stop = ttk.Button(t, text="STOP", command=self.stop_sending, state=tk.DISABLED); self.btn_stop.pack(side=tk.LEFT, padx=5)

        m = ttk.Frame(self); m.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        side = ttk.Frame(m, width=320); side.pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=5)
        
        # Section 1: File & Sliders
        f_fr = ttk.LabelFrame(side, text="1. SVG & Processing", padding=10); f_fr.pack(fill=tk.X, pady=5)
        ttk.Button(f_fr, text="Load SVG File", command=self.load_svg).pack(fill=tk.X, pady=5)
        self.delay_var = tk.StringVar(value="0.05s")
        self.delay_sl = ttk.Scale(f_fr, from_=0.01, to=1.0, command=lambda v: self.delay_var.set(f"{float(v):.2f}s"))
        self.delay_sl.set(0.05); self.delay_sl.pack(fill=tk.X); ttk.Label(f_fr, textvariable=self.delay_var, foreground="blue").pack()
        ttk.Label(f_fr, text="* Complex: 0.08s | Simple: 0.02s", font=('Arial', 8), foreground="gray").pack(pady=(0, 10))
        
        self.smooth_var = tk.StringVar(value="0.50mm")
        self.smooth_sl = ttk.Scale(f_fr, from_=0.1, to=2.0, command=lambda v: self.smooth_var.set(f"{float(v):.2f}mm"))
        self.smooth_sl.set(0.5); self.smooth_sl.pack(fill=tk.X); ttk.Label(f_fr, textvariable=self.smooth_var, foreground="blue").pack()
        ttk.Label(f_fr, text="* High Quality: 0.2mm | Fast: 1.0mm", font=('Arial', 8), foreground="gray").pack()

        b_fr = ttk.LabelFrame(side, text="2. Blade Compensation", padding=10); b_fr.pack(fill=tk.X, pady=5)
        self.b_off, self.b_ovr = tk.StringVar(value="0.25"), tk.StringVar(value="1.0")
        ttk.Label(b_fr, text="Blade Offset (mm):").pack(anchor=tk.W)
        ttk.Entry(b_fr, textvariable=self.b_off).pack(fill=tk.X)
        ttk.Label(b_fr, text="Overcut (mm):").pack(anchor=tk.W)
        ttk.Entry(b_fr, textvariable=self.b_ovr).pack(fill=tk.X)
        ttk.Button(b_fr, text="Apply Compensation", command=self.prepare_hpgl).pack(fill=tk.X, pady=5)

        c_fr = ttk.LabelFrame(side, text="3. Calibration & Jog", padding=10); c_fr.pack(fill=tk.BOTH, expand=True, pady=5)
        self.jog_step = tk.IntVar(value=10)
        ttk.Radiobutton(c_fr, text="1mm", variable=self.jog_step, value=1).pack(anchor=tk.W)
        ttk.Radiobutton(c_fr, text="10mm", variable=self.jog_step, value=10).pack(anchor=tk.W)
        jg = ttk.Frame(c_fr); jg.pack(pady=5)
        ttk.Button(jg, text="▲", width=5, command=lambda: self.jog(1, 0)).grid(row=0, column=1)
        ttk.Button(jg, text="◀", width=5, command=lambda: self.jog(0, 1)).grid(row=1, column=0)
        ttk.Button(jg, text="SET", width=5, command=self.set_origin).grid(row=1, column=1)
        ttk.Button(jg, text="▶", width=5, command=lambda: self.jog(0, -1)).grid(row=1, column=2)
        ttk.Button(jg, text="▼", width=5, command=lambda: self.jog(-1, 0)).grid(row=2, column=1)
        ttk.Button(c_fr, text="Go to Origin", command=self.go_to_origin).pack(fill=tk.X, pady=2)
        self.pos_lbl = ttk.Label(c_fr, text="X0, Y0", font=('Monospace', 10, 'bold'), foreground="darkgreen"); self.pos_lbl.pack()

        ctr = ttk.Frame(m); ctr.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.canvas = tk.Canvas(ctr, bg="white"); self.canvas.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        self.prog_sl = ttk.Scale(ctr, from_=0, to=1, command=lambda v: self.draw_hpgl()); self.prog_sl.pack(fill=tk.X, padx=10, pady=10)
        self.status = tk.StringVar(value="Ready")
        ttk.Label(self, textvariable=self.status, relief=tk.SUNKEN).pack(side=tk.BOTTOM, fill=tk.X)

    def refresh_ports(self):
        p = SerialScanner.scan()
        if usb and usb.core.find(idVendor=0x4348, idProduct=0x5584): p.append("USB BULK (0x4348:0x5584)")
        self.port_cb['values'] = p
        if p: self.port_cb.current(0)

    def load_svg(self):
        f = filedialog.askopenfilename(filetypes=[("SVG Files", "*.svg")])
        if not f: return
        try:
            self.raw_segs, self.pw, self.ph = SVGConverter.convert(f, float(self.smooth_sl.get()))
            self.prepare_hpgl()
            self.status.set(f"Loaded: {f}")
        except Exception as e: messagebox.showerror("Error", str(e))

    def prepare_hpgl(self):
        if not self.raw_segs: return
        self.hpgl_cmds = ["IN;", "PA;"]
        off, ovr = float(self.b_off.get())*40, float(self.b_ovr.get())*40
        for s in self.raw_segs:
            if len(s)<2: continue
            cs = []
            for i in range(len(s)):
                dx, dy = (s[i+1][0]-s[i][0], s[i+1][1]-s[i][1]) if i<len(s)-1 else (s[i][0]-s[i-1][0], s[i][1]-s[i-1][1])
                d = math.sqrt(dx*dx+dy*dy)
                if d>0: cs.append((s[i][0]-dx/d*off + self.off_x, s[i][1]-dy/d*off + self.off_y))
                else: cs.append((s[i][0] + self.off_x, s[i][1] + self.off_y))
            if ovr>0:
                lx, ly = cs[-1][0]-cs[-2][0], cs[-1][1]-cs[-2][1]; ld = math.sqrt(lx*lx+ly*ly)
                if ld>0: cs.append((cs[-1][0]+lx/ld*ovr, cs[-1][1]+ly/ld*ovr))
            self.hpgl_cmds.append(f"PU{int(round(cs[0][0]))},{int(round(cs[0][1]))};")
            for p in cs[1:]: self.hpgl_cmds.append(f"PD{int(round(p[0]))},{int(round(p[1]))};")
        self.hpgl_cmds.append(f"PU{int(round(self.off_x))},{int(round(self.off_y))};")
        self.prog_sl.config(to=max(1, len(self.hpgl_cmds)-1)); self.prog_sl.set(len(self.hpgl_cmds)-1)
        self.draw_hpgl()

    def jog(self, dx, dy):
        u = self.jog_step.get()*40; self.curr_x += dx*u; self.curr_y += dy*u
        self.pos_lbl.config(text=f"X{int(self.curr_x)}, Y{int(self.curr_y)}")
        self.send_immediate(f"IN;PA;VS10;PU{int(self.curr_x)},{int(self.curr_y)};")
        self.draw_hpgl()

    def set_origin(self):
        self.off_x, self.off_y = self.curr_x, self.curr_y
        self.prepare_hpgl(); messagebox.showinfo("Origin", f"Logic Origin Set: {int(self.off_x)},{int(self.off_y)}")

    def go_to_origin(self):
        self.curr_x, self.curr_y = self.off_x, self.off_y
        self.send_immediate(f"IN;PA;PU{int(self.curr_x)},{int(self.curr_y)};")
        self.draw_hpgl()

    def send_immediate(self, cmd):
        p = self.port_var.get()
        if not p: return
        with self.usb_lock:
            try:
                if p.startswith("USB"):
                    dev = usb.core.find(idVendor=0x4348, idProduct=0x5584)
                    if dev:
                        try:
                            try:
                                if dev.is_kernel_driver_active(0): dev.detach_kernel_driver(0)
                            except: pass
                            dev.reset(); time.sleep(0.3); dev.set_configuration()
                            ep = usb.util.find_descriptor(dev.get_active_configuration()[(0,0)], custom_match=lambda e: usb.util.endpoint_direction(e.bEndpointAddress)==usb.util.ENDPOINT_OUT)
                            dev.write(ep.bEndpointAddress, cmd.encode('utf-8'), timeout=1000)
                        finally: usb.util.dispose_resources(dev)
                elif serial:
                    ser = serial.Serial(p, 9600, timeout=1); ser.write(cmd.encode('utf-8')); ser.close()
            except Exception as e: print(f"Jog failed: {e}")

    def draw_hpgl(self):
        if not self.winfo_exists(): return
        self.canvas.delete("all"); lim = int(self.prog_sl.get())
        v_pw, v_ph = self.ph, self.pw
        pts = [(0,0), (self.pw, self.ph)] if self.pw and self.ph else [(0,0)]
        for c in self.hpgl_cmds:
            if c.startswith(("PU","PD")):
                p = c[2:].strip(';').split(',')
                if len(p)>=2: pts.append((float(p[0]), float(p[1])))
        mx, Mx, my, My = min(p[0] for p in pts), max(p[0] for p in pts), min(p[1] for p in pts), max(p[1] for p in pts)
        cw, ch = max(self.canvas.winfo_width(), 600), max(self.canvas.winfo_height(), 400)
        sc = min((cw-100)/v_pw, (ch-100)/v_ph) if v_pw > 0 else min((cw-100)/5000, (ch-100)/5000)
        ox, oy = (cw + v_pw*sc)/2, (ch + v_ph*sc)/2
        def C(hx, hy): return ox-(hy*sc), oy-(hx*sc)
        if self.pw and self.ph:
            self.canvas.create_rectangle(C(0,0), C(self.pw, self.ph), outline="#44AA44", dash=(5,5))
            self.canvas.create_text(C(0, self.ph), text=f"SVG PAGE ({int(self.pw/40)}x{int(self.ph/40)}mm)", fill="#44AA44", anchor=tk.SW)
        if self.hpgl_cmds:
            px, py = None, None
            for i, cmd in enumerate(self.hpgl_cmds):
                if i > lim: break
                if cmd.startswith(("PU","PD")):
                    p = cmd[2:].strip(';').split(',')
                    if len(p)>=2:
                        nx, ny = C(float(p[0]), float(p[1]))
                        if px is not None:
                            if cmd.startswith("PD"): self.canvas.create_line(px, py, nx, ny, fill="red", width=2)
                            else: self.canvas.create_line(px, py, nx, ny, fill="#DDD", dash=(2,2))
                        px, py = nx, ny
        cx, cy = C(self.curr_x, self.curr_y)
        self.canvas.create_line(cx-15, cy, cx+15, cy, fill="#00AAFF", width=2)
        self.canvas.create_line(cx, cy-15, cx, cy+15, fill="#00AAFF", width=2)

    def start_sending(self):
        p = self.port_var.get()
        if not self.hpgl_cmds or not p: return
        # Pass self.delay_sl.get (function) instead of fixed float
        if p.startswith("USB"): self.sender = USBThrottledSender(0x4348, 0x5584, self.hpgl_cmds, self.delay_sl.get, self.update_status, self.usb_lock)
        else: self.sender = ThrottledSender(p, 9600, self.hpgl_cmds, self.delay_sl.get, self.update_status)
        self.btn_send.config(state=tk.DISABLED); self.btn_stop.config(state=tk.NORMAL); self.sender.start()

    def stop_sending(self):
        if self.sender: self.sender.stop()
        self.reset_ui()

    def reset_ui(self):
        if self.winfo_exists(): self.btn_send.config(state=tk.NORMAL); self.btn_stop.config(state=tk.DISABLED)

    def update_status(self, cur, tot, cmd, rem):
        if not self.winfo_exists(): return
        if cur == -1: self.after(0, lambda: messagebox.showerror("Error", cmd)); self.after(0, self.reset_ui); return
        if cur == tot: self.after(0, lambda: self.status.set("Finished")); self.after(0, self.reset_ui); return
        self.after(0, lambda: self._sync_ui(cur, tot, cmd, rem))

    def _sync_ui(self, cur, tot, cmd, rem):
        if not self.winfo_exists(): return
        self.prog_sl.set(cur-1); self.draw_hpgl()
        self.status.set(f"Step: {cur}/{tot} | ETA: {int(rem//60):02d}:{int(rem%60):02d}")

if __name__ == "__main__":
    app = PyCutterApp(); app.mainloop()
