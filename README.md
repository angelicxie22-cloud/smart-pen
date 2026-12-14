# Smart Pen · 智能笔

用 Seeed Studio XIAO nRF52840 Sense 和三片 Interlink FSR400 记录书写时三个手指接触点的受力变化。项目另有蓝牙传输测试和笔杆倾角测量程序。

**首次测试建议打开 [FSR_3Channel_Denoised.ino](firmware/FSR_3Channel_Denoised/FSR_3Channel_Denoised.ino)。** 该版本通过 USB 输出三条降噪曲线，目标采样频率为每路 100 Hz。三个通道都以 ADC 计数表示，换算到牛顿前需要在实际安装条件下逐路标定。

## 接线与上传

使用带 AO、DO、VCC、GND 的传感器模块时，先断电并核对模块的供电规格和模拟输出范围。三个模块与 XIAO 共地，确保送入 XIAO 的信号在 0 至 3.3 V 范围内。采集程序使用 AO 模拟输出，DO 可留空。

| 连接 | XIAO 引脚 | 绘图名称 |
| --- | --- | --- |
| 模块 1 的 AO | A0 | FSR1 |
| 模块 2 的 AO | A1 | FSR2 |
| 模块 3 的 AO | A2 | FSR3 |

使用裸 FSR 时，另见[分压接线说明](接线与测试说明.md)和[接线图](output/FSR400三路接线图-核对版.png)。带模块的 AO 端无需按裸片图再接一组分压电阻。

1. 在 Arduino IDE 中选择 Seeed XIAO nRF52840 Sense 和对应的 USB 端口。本项目的编译环境使用 Seeeduino nRF52 1.1.13，开发板标识为 `Seeeduino:nrf52:xiaonRF52840Sense`。
2. 上传降噪程序。启动后放开全部感应片约 3 秒，等待自动归零。
3. 打开串口绘图器，选择 115200。依次轻按每片传感器，再松开。发送 `Z` 可重新归零，期间保持空载。
4. 需要保存数据时，先关闭 Arduino 绘图器和监视器，再运行电脑端记录工具。

## 选择程序

每个目录都是一份独立的 Arduino 草稿。上传新草稿会替换板上运行的版本。

| 固件 | 适用任务 | 配套工具 |
| --- | --- | --- |
| [FSR_3Channel_Denoised](firmware/FSR_3Channel_Denoised/) | 三路 USB 降噪、接触检测、保留原始读数 | [记录三路压力和接触状态](output/记录三路压力和接触状态.command) |
| [FSR_Raw100](firmware/FSR_Raw100/) | USB 记录未扣底读数、板端时间戳和采样序号 | [测频率和空载噪声](output/测频率和空载噪声.command) |
| [FSR_BLE_Test](firmware/FSR_BLE_Test/) | 通过蓝牙发送三路扣底数据，目标 20 Hz，设备名 `SmartPen-FSR` | [打开蓝牙接收器](output/打开蓝牙接收器.command) |
| [SmartPen](firmware/SmartPen/) | 通过 USB 联合观察三路 ADC 和笔杆倾角，约 20 组/秒 | Arduino 串口监视器，笔杆竖直静止时发送 `V` |
| [FSR_USB_Test](firmware/FSR_USB_Test/) | 初期接线排查，观察 0–300 ADC 的局部范围 | [固定量程说明](output/固定量程说明.md) |

倾角程序使用 Seeed Arduino LSM6DS3 2.0.8。蓝牙测试版和 100 Hz 降噪版功能独立。各版本仍需按实际装配验证采样、接触检测和标定误差。

## 在 macOS 上记录实验

从项目根目录运行下面的命令，给双击启动工具准备 Python 环境。建议使用 Python 3.11，固定量程绘图器还需要 Tkinter。

```sh
TOOLS="$HOME/Library/Application Support/SmartPenTools"
python3 -m venv "$TOOLS"
"$TOOLS/bin/python" -m pip install -r requirements.txt
```

双击表格中的对应 `.command` 文件。也可以在已经装好依赖的 Python 环境直接运行 `python3 output/FSR_Denoised_Log.py`。蓝牙使用前需允许终端访问蓝牙。重新生成裸片接线图才需要 Pillow 和脚本中指定的 macOS 字体。

USB 降噪版的记录工具自动发送 `D` 开始详细输出，正常退出后发送 `P` 恢复绘图。CSV 包括采样序号、板端微秒时间戳和以下四类数值。

| 列名后缀 | 含义 |
| --- | --- |
| `raw` | 每个采样点读取 10 次的平均值，保留空载底数 |
| `delta` | 扣除空载底数的变化量，可为负数 |
| `contact` | 1 表示检测到接触，0 表示未检测到 |
| `plot` | 绘图值，未检测到接触时显示 0 |

预设连续 3 点超过 25 判为接触，连续 3 点小于或等于 15 判为松开。曲线使用三点中值和 6 Hz 一阶低通。门槛是试验起点，需要另做空载和轻触验证。原始读数仍可用于离线分析。

## 实验与数据管理

参阅[智能笔预实验操作表](output/智能笔预实验操作表.md)，按空载测试、重复加载、逐路标定和倾角验证的顺序开展实验。USB 记录保存在 `output/FSR记录/`，蓝牙记录保存在 `output/ble_data/`。Git 默认排除这些目录和编译产物。
