"""Read the original FSR1:... USB output or the optional RAW100 sketch."""
from pathlib import Path
from datetime import datetime
import time, statistics as st, csv, re, math

def parse(line):
    if line.startswith('RAW100,'):
        p = line.split(',')
        if len(p) != 6 or not all(x.isdigit() for x in p[1:]): return
        seq, us, *vals = map(int,p[1:])
        if max(seq,us) > 0xffffffff: return
    else:
        m = re.fullmatch(r'FSR1:\s*(\d+)\s+FSR2:\s*(\d+)\s+FSR3:\s*(\d+)(?:\s+Min:0\s+Max:300)?',line)
        if not m: return
        seq, us = None, None
        vals = list(map(int,m.groups()))
    if max(vals) <= 4095: return (seq,us,*vals)

def report(rows, idle):
    if len(rows)<3 or rows[-1][0]<=rows[0][0]: return '有效数据不足，请重试。'
    n=len(rows)
    rate=(n-1)/(rows[-1][0]-rows[0][0])
    raw=rows[0][1] is not None
    out=[f'收到 {n} 组，每组包含三路。电脑平均收到 {rate:.2f} 组/秒。']
    if raw:
        steps=[(b[1]-a[1])%2**32 for a,b in zip(rows,rows[1:])]
        dt=[(b[2]-a[2])%2**32 for a,b in zip(rows,rows[1:])]
        if not all(0<s<10000 for s in steps) or not all(0<t<100000000 for t in dt):
            return '\n'.join(out+['序号或时间异常，可能发生复位。请重测。'])
        out.append(f'按板端时间计算的有效频率 {(n-1)*1e6/sum(dt):.2f} Hz，缺少 {sum(steps)-n+1} 个采样时段，最长间隔 {max(dt)/1000:.2f} ms。')
        out.append('未扣底数的 ADC 读数，每点取 10 次平均。')
    else:
        out.append('旧格式没有板端时间戳，只能测接收频率。若使用已归零的程序，零值可能掩盖噪声，不能用这份数据估计原始噪声。')
    for i in range(3):
        v=[r[3+i] for r in rows]
        out.append(f'FSR{i+1}  中位数 {st.median(v):.1f}，标准差 {st.stdev(v):.2f}，最小 {min(v)}，最大 {max(v)}，零值占 {v.count(0)/n:.1%}')
        if raw and idle:
            k=max(1,n//6)
            drift=st.median(v[-k:])-st.median(v[:k])
            base=st.median(v)
            q=sorted(x-base for x in v)[math.ceil(.995*n)-1]
            out.append(f'  前后约 10 秒的中位数变化 {drift:+.1f}，相对空载中位数的上侧 99.5% 分位值 {q:.1f}。')
    if raw and idle: out.append('单位均为 ADC 计数。分位值用于初选接触门槛，需另录空载和轻触验证。')
    return '\n'.join(out)

def main():
    import serial
    from serial.tools import list_ports
    ports=sorted({p.device for p in list_ports.comports() if p.device.startswith('/dev/cu.usbmodem')})
    if not ports: raise RuntimeError('未找到 USB 串口。请用数据线连接 XIAO，并检查 Arduino IDE 的端口菜单。')
    for i,p in enumerate(ports): print(i+1,p)
    idx=int(input('选择 XIAO 端口编号：'))-1 if len(ports)>1 else 0
    if not 0<=idx<len(ports): raise ValueError('编号不正确')
    label=input('直接回车测空载 60 秒，或输入其他试次名（例如 A1_100g_01）：').strip()
    idle=not label
    duration=60 if idle else int(input('录制秒数（默认 30）：') or '30')
    if not 1<=duration<=3600: raise ValueError('录制时长限 1 到 3600 秒')
    label=re.sub(r'[^\w-]','_',label)[:60] or '空载'
    folder=Path(__file__).resolve().parent/'FSR记录'
    folder.mkdir(exist_ok=True)
    dest=folder/(datetime.now().strftime('%Y%m%d_%H%M%S_%f')+'_'+label+'.csv')
    if idle: print('请放稳笔，确保三个感应面都悬空，整个过程不要触碰。')
    print('请关闭 Arduino 的串口监视器、绘图器及其他串口程序。')
    rows=[]
    with serial.Serial(ports[idx],115200,timeout=.3,exclusive=True) as port:
        input('准备好后按回车，检测到数据后倒计时 3 秒。')
        port.reset_input_buffer()
        def read():
            return parse(port.readline().decode('ascii','replace').strip())
        start=time.monotonic()
        while read() is None:
            if time.monotonic()-start>10: raise RuntimeError('未读到兼容数据。请检查程序、串口占用和 USB 连接。')
        for num in (3,2,1):
            print(num,flush=True)
            until=time.monotonic()+1
            while time.monotonic()<until: read()
        print('开始记录',dest,flush=True)
        with dest.open('x',encoding='utf-8',newline='') as f:
            writer=csv.writer(f)
            writer.writerow(['host_elapsed_s','slot','device_us','fsr1_adc','fsr2_adc','fsr3_adc'])
            start=last=time.monotonic()
            update=1
            while True:
                data=read()
                now=time.monotonic()
                if now-last>3: raise RuntimeError('串口中断。已保留部分 CSV，请重测。')
                if data is None: continue
                if rows and (data[0] is None)!=(rows[0][1] is None): raise RuntimeError('数据格式发生变化，请重测。')
                last=now
                row=(round(now-start,6),*data)
                writer.writerow(row)
                rows.append(row)
                if now-start>=update:
                    print(f'已录 {update}/{duration} 秒    {data[2:]}',end='\r',flush=True)
                    f.flush()
                    update+=1
                if now-start>=duration: break
    summary=report(rows,idle)
    dest.with_suffix('.txt').write_text(summary+'\n',encoding='utf-8')
    print('\n完成。\n'+summary+'\n结果和 CSV 保存在 '+str(folder))

if __name__=='__main__':
    try: main()
    except KeyboardInterrupt: print('\n已停止。')
    except Exception as exc: print('未完成：',exc)
