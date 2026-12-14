"""Fixed 0..300 raw ADC viewer. Does not convert ADC to Pa or change measurements."""
import math
import re
import time
import tkinter as tk
from tkinter import ttk, messagebox
from collections import deque
import serial
from serial.tools import list_ports

PATTERN = re.compile(r'\bFSR([123]):\s*([-+]?\d+(?:\.\d+)?)')
COLORS = ('#087dbb', '#d76b0a', '#00936e')

def parse_line(line):
    values = {int(i)-1: float(v) for i, v in PATTERN.findall(line)}
    return values if values and all(math.isfinite(v) for v in values.values()) else None

def clip_y(t0, v0, t1, v1):
    """Clip a line to 0..300; never overwrite or saturate the raw samples."""
    if v0 == v1:
        return (t0, v0, t1, v1) if 0 <= v0 <= 300 else None
    a, b = sorted(((0-v0)/(v1-v0), (300-v0)/(v1-v0)))
    lo, hi = max(0, a), min(1, b)
    if lo > hi:
        return None
    return (t0+(t1-t0)*lo, v0+(v1-v0)*lo,
            t0+(t1-t0)*hi, v0+(v1-v0)*hi)

class Viewer:
    def __init__(self, root):
        self.root, self.device, self.pending = root, None, b''
        self.points = deque(maxlen=2000)
        self.latest = {}
        self.last_rx = 0
        root.title('FSR 测试 · 固定纵轴 0–300（ADC 原始值，不是 Pa）')
        root.geometry('1120x700')
        bar = ttk.Frame(root, padding=12); bar.pack(fill='x')
        self.port = ttk.Combobox(bar, width=33, state='readonly'); self.port.pack(side='left')
        ttk.Button(bar, text='刷新端口', command=self.refresh).pack(side='left', padx=6)
        self.button = ttk.Button(bar, text='连接', command=self.toggle); self.button.pack(side='left')
        ttk.Button(bar, text='清空曲线', command=self.clear).pack(side='left', padx=6)
        self.status = tk.StringVar(value='先关闭 Arduino 串口绘图器和串口监视器，再点击连接。')
        ttk.Label(root, textvariable=self.status, padding=8).pack(fill='x')
        self.readout = tk.StringVar(value='等待数据；兼容 FSR_USB_Test 程序，无需为此窗口重新上传。')
        ttk.Label(root, textvariable=self.readout, padding=8).pack(fill='x')
        self.canvas = tk.Canvas(root, background='white', highlightthickness=0)
        self.canvas.pack(fill='both', expand=True, padx=12, pady=8)
        ttk.Label(root, text='纵轴始终 0–300；超出范围的曲线不显示，真实读数仍显示在上方。未做归零或压力标定。', padding=10).pack(fill='x')
        self.refresh()
        root.protocol('WM_DELETE_WINDOW', self.close)
        root.after(50, self.poll)

    def refresh(self):
        ports = [p.device for p in list_ports.comports()]
        ports.sort(key=lambda p: ('usbmodem' not in p, p))
        self.port['values'] = ports
        if self.port.get() not in ports and ports:
            self.port.set(ports[0])

    def clear(self):
        self.points.clear(); self.latest.clear()
        self.readout.set('已清空曲线；原始读数没有归零。')

    def disconnect(self):
        if self.device:
            self.device.close()
        self.device = None; self.button.config(text='连接')

    def toggle(self):
        if self.device:
            self.disconnect(); self.status.set('已断开连接。'); return
        try:
            if not self.port.get():
                raise ValueError('未找到串口，请连接 XIAO 后刷新。')
            self.device = serial.Serial(self.port.get(), 115200, timeout=0, exclusive=True)
            self.pending = b''; self.last_rx = time.monotonic(); self.clear()
            self.button.config(text='断开')
            self.status.set('已连接，等待 FSR1:数值 格式的数据。')
        except (OSError, ValueError, serial.SerialException) as e:
            self.disconnect()
            messagebox.showerror('无法连接', f'{e}\n\n请先关闭 Arduino 的串口监视器和绘图器。')

    def poll(self):
        if self.device:
            try:
                self.pending += self.device.read(min(self.device.in_waiting, 16384))
                while b'\n' in self.pending:
                    line, self.pending = self.pending.split(b'\n', 1)
                    values = parse_line(line.decode('ascii', errors='ignore'))
                    if values:
                        self.last_rx = time.monotonic()
                        self.points.append((self.last_rx, values))
                        self.latest = values
                        self.readout.set('    '.join(f'FSR{i+1}: {v:g}' + ('（超出显示范围）' if v>300 or v<0 else '') for i,v in sorted(values.items())))
                        self.status.set('正在接收 · 原始数据 · 纵轴固定 0–300')
                if len(self.pending) > 65536:
                    self.pending = b''
                if time.monotonic()-self.last_rx > 5:
                    self.status.set('超过 5 秒未收到有效数据：检查固件 OUTPUT_MODE 是否为 1。')
            except (OSError, serial.SerialException) as e:
                self.disconnect(); self.status.set(f'连接中断：{e}')
        self.draw()
        self.root.after(50, self.poll)

    def draw(self):
        c=self.canvas; c.delete('all')
        width,height=c.winfo_width(),c.winfo_height()
        if width<200 or height<150: return
        l,r,t,b=65,width-30,35,height-45
        c.create_text(l,t-20,anchor='w',text='ADC 原始值（不是 Pa）',fill='#354554')
        for value in range(0,301,50):
            y=b-value/300*(b-t)
            c.create_line(l,y,r,y,fill='#e0e7eb')
            c.create_text(l-10,y,anchor='e',text=str(value),fill='#354554')
        end=time.monotonic(); start=end-10
        for seconds in range(0,11,2):
            x=l+seconds/10*(r-l)
            c.create_text(x,b+20,text=f'{seconds-10}s')
        data=[p for p in self.points if start<=p[0]<=end]
        for channel,color in enumerate(COLORS):
            c.create_text(r-210+channel*75,t-20,text=f'FSR{channel+1}',fill=color)
            for (s0,v0),(s1,v1) in zip(data,data[1:]):
                if channel not in v0 or channel not in v1 or s1-s0>0.5: continue
                seg=clip_y(s0,v0[channel],s1,v1[channel])
                if seg:
                    a,u,z,v=seg
                    c.create_line(l+(a-start)/10*(r-l),b-u/300*(b-t),
                                  l+(z-start)/10*(r-l),b-v/300*(b-t),fill=color,width=2)

    def close(self):
        self.disconnect(); self.root.destroy()

if __name__ == '__main__':
    root=tk.Tk(); Viewer(root); root.mainloop()
