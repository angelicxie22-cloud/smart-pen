"""Receive SmartPen-FSR BLE UART notifications on macOS; save ADC counts to CSV."""
import argparse
import asyncio
import csv
from datetime import datetime, timezone
from pathlib import Path

SERVICE = '6e400001-b5a3-f393-e0a9-e50e24dcca9e'
TX = '6e400003-b5a3-f393-e0a9-e50e24dcca9e'
RX = '6e400002-b5a3-f393-e0a9-e50e24dcca9e'

class FrameParser:
    def __init__(self):
        self.pending = bytearray()

    def feed(self, data):
        self.pending.extend(data)
        frames = []
        while b'\n' in self.pending:
            line, _, remaining = self.pending.partition(b'\n')
            self.pending = bytearray(remaining)
            try:
                fields = line.decode('ascii').strip().split(',')
                if len(fields) != 3: continue
                values = tuple(int(v) for v in fields)
                if all(0 <= v <= 4095 for v in values): frames.append(values)
            except (ValueError, UnicodeError):
                continue
        if len(self.pending) > 4096: self.pending.clear()
        return frames

async def run(args):
    from bleak import BleakClient, BleakScanner
    name = args.name
    dest = Path(args.output) if args.output else Path(__file__).parent / 'ble_data'
    dest.mkdir(parents=True, exist_ok=True)
    path = dest / f'fsr_ble_{datetime.now().strftime("%Y%m%d_%H%M%S_%f")}.csv'
    print(f'蓝牙设备：{name}\n保存位置：{path}', flush=True)
    print('单位：扣除空载底数后的 ADC 计数，不是牛顿。按 Ctrl+C 停止。', flush=True)
    print('若 macOS 询问蓝牙权限，请允许运行此程序的“终端”。', flush=True)
    zero_requested = args.zero
    with path.open('x', newline='', encoding='utf-8') as file:
        writer = csv.writer(file)
        writer.writerow(['received_utc', 'connection', 'fsr1_adc_delta', 'fsr2_adc_delta', 'fsr3_adc_delta'])
        file.flush()
        connection = 0
        while True:
            print(f'正在扫描 {name} …', flush=True)
            # Scanning failures (Bluetooth off/permission denied) reach main with guidance.
            device = await BleakScanner.find_device_by_filter(
                lambda d, ad: (ad.local_name or d.name) == name,
                service_uuids=[SERVICE], timeout=10)
            if device is None:
                print('未发现：确认已上传蓝牙固件并供电，且未被手机连接。5 秒后重试。', flush=True)
                await asyncio.sleep(5)
                continue
            disconnected = asyncio.Event()
            parser = FrameParser()
            last_received = [asyncio.get_running_loop().time()]
            count = [0]
            def receive(_, data):
                for values in parser.feed(data):
                    writer.writerow([datetime.now(timezone.utc).isoformat(), connection, *values])
                    file.flush()
                    count[0] += 1
                    last_received[0] = asyncio.get_running_loop().time()
                    if count[0] % 5 == 1:
                        print(f'FSR1={values[0]:4d}  FSR2={values[1]:4d}  FSR3={values[2]:4d}  已收 {count[0]} 条', flush=True)
            try:
                async with BleakClient(device, disconnected_callback=lambda _: disconnected.set()) as client:
                    connection += 1
                    if zero_requested:
                        print('请松开全部传感器，3 秒后开始归零。', flush=True)
                        await asyncio.sleep(3)
                        await client.write_gatt_char(RX, b'z', response=True)
                        await asyncio.sleep(3)
                        zero_requested = False
                    await client.start_notify(TX, receive)
                    print('已连接并订阅通知：以下数据来自蓝牙，不读取 USB 串口。', flush=True)
                    while not disconnected.is_set():
                        try:
                            await asyncio.wait_for(disconnected.wait(), timeout=5)
                        except asyncio.TimeoutError:
                            if asyncio.get_running_loop().time()-last_received[0] > 5:
                                print('已连接但超过 5 秒未收到数据；检查固件或重新连接。', flush=True)
                print('设备断开，准备重新扫描。', flush=True)
            except Exception as e:
                print(f'连接中断或失败：{e}；5 秒后重试。', flush=True)
            await asyncio.sleep(5)

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--name', default='SmartPen-FSR')
    ap.add_argument('--output', help='CSV output directory')
    ap.add_argument('--zero', action='store_true', help='Explicitly re-zero sensors once after connection')
    args = ap.parse_args()
    try:
        asyncio.run(run(args))
    except KeyboardInterrupt:
        print('\n已停止，已收到的数据保存在 CSV 中。')
    except Exception as e:
        print(f'无法启动蓝牙接收：{e}\n请检查蓝牙已打开，并在系统设置 → 隐私与安全性 → 蓝牙中允许终端访问。')
        raise SystemExit(1)

if __name__ == '__main__':
    main()
