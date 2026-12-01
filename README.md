# Night Lamp v2 PCB · Combined schematic / 合成总图

**Live page / 网页：** https://antece1.github.io/night-lamp-pcb/

![Combined schematic](schematic-en.png)

A PCB version of the UC Berkeley Physics 111A night lamp (Michael An & Jason Lei's final project): USB-C 5 V, discrete transistors only. The page shows every module on one +5V rail, with animated current flow (blue dots, conventional direction) for each state: light, motion, jumpers JP1/JP2, DIP switch SW1 and the RGB ring oscillator. Currents come from ngspice simulation; the board has not been built yet.

UC Berkeley Physics 111A 小夜灯（Michael An 和 Jason Lei 的期末项目）同原理的 PCB 版本：USB-C 5 V 供电，全部用分立三极管。网页把所有模块画在同一条 +5V 电源线上，用蓝色小点（常规电流方向）显示每种状态下电流怎么流：环境光、有人移动、跳线 JP1/JP2、拨码开关 SW1、RGB 环形振荡。电流数值来自 ngspice 仿真，板子还没有实物打样。

Rebuild: `python build_web.py`, then export `schematic-{zh,en}.svg` to PNG with headless Edge or Chrome (`--force-device-scale-factor=2 --window-size=2800,830 --screenshot=...`).
