# Linux-on-HONOR-WIN-H7

> 注意： 
> 
> 运行官方未正式支持和测试的系统存在安全风险
> 
> 包括但不限于：
> 
> 硬件烧毁，软件故障，保修失效

## 本仓库已经完成修复了的问题

1. 在 linux 下，CPU 功耗被异常锁定到PL1: 40W PL2: 50W


## 修复方案

### CPU 功耗

这个主要是由于 Windows 下 [英特尔®动态调谐技术（Intel® DTT）](https://www.intel.cn/content/www/cn/zh/support/articles/000102775/processors.html) 和 Linux 下 [thermald](https://github.com/intel/thermal_daemon) 实现有着细微差别导致的

> PS: 这问题挺明显的,不知道intel为啥一直不修

> 注：为了设备安全，请使用 intel 的 thermald 对设备进行温度控制和保护， 并且应用正确的 dtt 策略
> 并且保证 thermald 添加了 `--adaptive` 参数
> 
> [相关文档](https://man.archlinux.org/man/thermald.8#adaptive)

主要缺失的东西就只有一个，i7 版本在 `/sys/bus/platform/devices/INTC10A0:00` / U7 版本在 `/sys/bus/platform/devices/INTC1042:00` 下有个 `imok` 接口，只需要往内部定时写入 `1` 告诉 EC DTT 驱动正在正常运行。

> 2026/12/8 补充：
> 经过研究： EC 会主动发出 Notify (IETM, 0xA0) ，内核 int3400_notify() 收到 INT3400_KEEP_ALIVE (0xA0) 后，在 INT3400 Thermal 的 thermal zone 设备上发出 KOBJ_CHANGE uevent：
> ```text
> ACTION=change, SUBSYSTEM=thermal, NAME=INT3400 Thermal, EVENT=8
> ```
>   - 用户态收到 EVENT=8 后再向 imok 写 1，内核执行 IETM.IMOK(1) 回复 EC。
>   - 补充：imok 还有一个用途——部分 OEM 在 DataVault 里用 NotifyPlatform 动作通过 IETM.IMOK(arg) 传参（机器表里的 Inlet_Fail 就有 NotifyPlatform 9527）。
>

> 注意：
> 在等不久就不再需要这个方案了
> thermald 仓库正在计划发布的 Release 2.5.14-rc1 版本已经添加了 EVENT=8 的事件响应，所以我们只需要等待 2.5.14 版本发布，然后就可以移除本仓库的脚本了


所以非常简单的就可以得出解决方案
为本仓库目录下的 [power-daemon.py](power-daemon.py) 添加为系统服务并且开机自启动， 并且按照上文配置好 termald 服务

代码里面启动的时候写 PL1, PL2 功耗墙是为了，保证性能不会被 mmio-rapl 限制

## 相关资料

[rs0x29a/Linux-on-HONOR-MagicBook-14-Pro-2026-AI_ZQC-P_M1010](https://github.com/rs0x29a/Linux-on-HONOR-MagicBook-14-Pro-2026-AI_ZQC-P_M1010/blob/main/patch/fan/README.md#why-windows-behaves-differently) 这个仓库很多的东西对这台机器都有用


还有感谢官方提供的功耗上不去是 DTT 驱动导致的线索