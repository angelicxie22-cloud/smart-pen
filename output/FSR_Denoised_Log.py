"""USB logger for FSR_3Channel_Denoised. Sends D to record, P to restore plot mode."""
from datetime import datetime
from pathlib import Path
import csv
import time
import serial
from serial.tools import list_ports

HEAD = ['slot', 'device_us'] + [f'fsr{i}_{key}' for key in ('raw','delta','contact','plot') for i in (1,2,3)]

def parse(data):
    fields = data.strip().split(b',')
    if fields[0] != b'FSRD1' or len(fields)!=15: return None
    try: v = [int(x) for x in fields[1:]]
    except ValueError: return None
    if not all(0<=i<2**32 for i in v[:2]): return None
    if not all(0<=i<=4095 for i in v[2:5]+v[11:]): return None
    if not all(abs(i)<=4095 for i in v[5:8]): return None
    if not all(i in (0,1) for i in v[8:11]): return None
    return v

def record(port, seconds, path):
    deadline=time.monotonic()+10
    while True:
        port.write(b'D')
        until=time.monotonic()+.3
        while time.monotonic()<until:
            if parse(port.readline()) is not None: break
        else:
            if time.monotonic()>deadline:
                raise ValueError('未识别到新版数据，请检查是否上传了 FSR_3Channel_Denoised。')
            continue
        break
    print('已连接，3 秒后记录。')
    until=time.monotonic()+3
    while time.monotonic()<until: port.readline()
    print('开始记录，文件位于',path,flush=True)
    with path.open('x',encoding='utf-8',newline='') as f:
        w=csv.writer(f)
        w.writerow(HEAD)
        n=elapsed=missed=0
        active=[0]*3
        events=[0]*3
        last=None
        update=1
        last_good=time.monotonic()
        while elapsed<seconds*1000000:
            row=parse(port.readline())
            if time.monotonic()-last_good>3: raise ValueError('记录中断，请重新测试。')
            if row is None: continue
            last_good=time.monotonic()
            if last is not None:
                step=(row[0]-last[0])%(2**32)
                dt=(row[1]-last[1])%(2**32)
                if not 0<step<10000 or not 0<dt<100000000:
                    raise ValueError('采样序号或时钟异常，可能已经重新归零，请重测。')
                if elapsed+dt>=seconds*1000000: break
                missed+=step-1
                elapsed+=dt
            last=row
            w.writerow(row)
            n+=1
            for j,val in enumerate(row[8:11]):
                if val and not active[j]: events[j]+=1
                active[j]=val
            if elapsed>=update*1000000:
                print(f'已记录 {update}/{seconds} 秒，显示值 {row[11:]}，接触段数 {events}    ',end='\r',flush=True)
                f.flush()
                update+=1
        if n<2: raise ValueError('有效数据不足。')
        print(f'\n共 {n} 组，板端有效频率 {(n-1)*1e6/elapsed:.2f} Hz，缺少 {missed} 个时段。')
        print('FSR1、FSR2、FSR3 各自的接触段数（含开头已按住）',events)
        print('raw 为未扣底读数，delta 为扣底值，contact 为按下标记，plot 为绘图值。')

def main():
    print('请先关闭 Arduino 绘图器和串口监视器。录制时不要发送归零命令。')
    ports=sorted(p.device for p in list_ports.comports() if p.device.startswith('/dev/cu.usbmodem'))
    if not ports: raise ValueError('请用 USB 数据线连接 XIAO。')
    for i,p in enumerate(ports): print(i+1,p)
    idx=int(input('选择 XIAO 的端口编号：'))-1 if len(ports)>1 else 0
    if not 0<=idx<len(ports): raise ValueError('端口编号无效。')
    seconds=int(input('录制秒数，直接回车默认 60 秒：') or '60')
    if not 1<=seconds<=3600: raise ValueError('请填写 1 到 3600 秒。')
    folder=Path(__file__).resolve().parent/'FSR记录'
    folder.mkdir(exist_ok=True)
    path=folder/datetime.now().strftime('FSR_%Y%m%d_%H%M%S_%f.csv')
    with serial.Serial(ports[idx],115200,timeout=.25,write_timeout=1,exclusive=True) as port:
        port.reset_input_buffer()
        try: record(port,seconds,path)
        finally: port.write(b'P')

if __name__=='__main__':
    try: main()
    except KeyboardInterrupt: print('\n已停止。')
    except Exception as exc: print('\n未完成。',exc)
