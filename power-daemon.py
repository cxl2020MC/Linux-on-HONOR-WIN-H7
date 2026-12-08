#!/usr/bin/env python3
import pathlib
import time

import pyudev

I7_INTC_DEV = pathlib.Path("/sys/bus/platform/devices/INTC10A0:00")
U7_INTC_DEV = pathlib.Path("/sys/bus/platform/devices/INTC1042:00")

if I7_INTC_DEV.exists():
    print("找到 I7 INTC 设备")
    INTC_DEV = I7_INTC_DEV
elif U7_INTC_DEV.exists():
    print("找到 U7 INTC 设备")
    INTC_DEV = U7_INTC_DEV
else:
    raise RuntimeError("未找到 ACPI 握手文件。你是否在受支持的 Intel 平台上运行？")

RAPL_MMIO = pathlib.Path("/sys/class/powercap/intel-rapl-mmio/intel-rapl-mmio:0")
IMOK_FILE = INTC_DEV / "imok"

PL1_LIMIT = 130000000  # 130W
PL2_LIMIT = 157000000  # 157W


if not IMOK_FILE.exists():
    raise RuntimeError("未找到 ACPI 握手文件。你是否在受支持的 Intel 平台上运行？")

if not RAPL_MMIO.exists():
    raise RuntimeError(
        "未找到 RAPL MMIO power 文件夹。你是否在受支持的 Intel 平台上运行？"
    )

(RAPL_MMIO / "constraint_0_power_limit_uw").write_text(str(PL1_LIMIT))  # Set PL1 limit
(RAPL_MMIO / "constraint_1_power_limit_uw").write_text(str(PL2_LIMIT))  # Set PL2 limit


# while True:
#     # Keep ACPI handshake alive periodically every 15 seconds
#     IMOK_FILE.write_text("1")
#     time.sleep(15)

# 立即写入一次握手文件，确保 ACPI 驱动知道用户空间已准备好
IMOK_FILE.write_text("1")

print("ACPI 握手文件已写入，开始监听 thermal 事件...")

context = pyudev.Context()
monitor = pyudev.Monitor.from_netlink(context)
# 内核级过滤：只接收 thermal 子系统的事件，减少唤醒次数
monitor.filter_by(subsystem="thermal")

# 开始监听
monitor.start()

print("开始监听 thermal 事件...")

for device in iter(monitor.poll, None):
    # 检查 ACTION 是否为 change
    print(
        f"捕获到事件: ACTION={device.action}, SUBSYSTEM={device.subsystem}, DEVPATH={device.device_path}, NAME={device.properties.get('NAME', '')}, EVENT={device.properties.get('EVENT', '')}"
    )
    if device.action != "change":
        continue

    # 获取设备属性。NAME 和 EVENT 通常是 udev 属性。
    # 有些情况下 NAME 可能存在于父设备中，但 INT3400 这类 thermal 设备通常直接拥有。
    props = device.properties
    name = props.get("NAME", "").strip('"')  # udev 的 NAME 可能带引号，需要去除
    event_num = props.get("EVENT", "")

    # 5. 用户空间精确匹配 NAME 和 EVENT
    if name == "INT3400 Thermal" and event_num == "8":
        print(
            f"捕获目标事件: 设备路径: {device.device_path} 属性: ACTION={device.action}, NAME={name}, EVENT={event_num}"
        )
        # 在这里执行你的业务逻辑
        print("执行 ACPI 握手操作...")
        IMOK_FILE.write_text("1")
