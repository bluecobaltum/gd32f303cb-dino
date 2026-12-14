# GD32F303CBT6 OLED 小恐龙

给 4T8003 双节点板 **B 节点**制作的单色 OLED 小游戏。主控为 GD32F303CBT6，屏幕为 128×32。工程使用 Keil MDK，游戏代码在 `projects/GD32F303CB/main.c`。

## 课程成果

- [下载完整交付包](https://github.com/bluecobaltum/gd32f303cb-dino/archive/refs/heads/course-report.zip)，含源码、固件、课程报告和演示素材。
- [课程报告（Word）](document/基于GD32F303的OLED跑酷游戏设计与实现_课程报告.docx)
- [实板验证固件（Intel HEX）](firmware/GD32F303CB-Dino-Combo.hex)
- [暴击动效（GIF，电脑帧缓冲预览）](document/media/Dino-Critical-Hit.gif)

![游戏各阶段与反馈的点阵画面](document/media/Dino-Combo-Screens.png)

![4T8003 B 节点实拍，左为游戏运行，右为反色结算](document/media/Dino-Node-B-Photos.jpg)

## 玩法

| 板上按键 | GD32 引脚 | 功能 |
| --- | --- | --- |
| BSW1 | PC15 | 暂停 / 继续；暂停时显示双竖条图标 |
| BSW2 | PC14 | 按住蹲下；空中按下会快速落地 |
| BSW3 | PC13 | 重新开始 |
| BSW4 | PB4 | 从标题界面开始游戏，局内跳跃 |

跳过仙人掌，蹲下避开低飞的鸟。障碍物速度随通过数量增加，上限为每游戏帧 7 像素。跳起来碰到金币可得分：连续吃到时依次得 **1、2、4、8 分**；漏掉一枚金币后倍率重置为 1。左上角显示下一枚金币的倍率，右上角显示总分。

OLED 从正常显示开始，每 8 秒自动在正常显示和黑夜反色模式之间切换。

上电进入 `DINO RUN` 标题。碰撞后进入 `RUN OVER` 结算，显示本局和本次通电期间的最高分。按 BSW3 再开一局。

## 动作与反馈

- 恐龙交替摆腿。起跳时收腿，下落时伸腿，落地有短暂的压低姿势。
- 下蹲有贴地姿势和后方尘点。低飞的鸟会扇动翅膀，吃到金币时会出现散开的亮点。
- 连续吃到第 2、3 枚金币显示 `COMBO X2`、`COMBO X4`。连续吃到第 4 枚及之后的金币显示 `CRIT +8`，并出现八方向闪点。漏吃金币后倍率重新从 1 开始。
- 临近落地时提前按下跳跃，游戏会短暂保留这次输入，在落地后接上下一跳。按住下蹲会清除待执行的跳跃。
- 固件和电脑预览以 40 ms 为目标帧间隔。OLED 传输如果超过这段时间，固件会在传输结束后进入下一帧。

## 硬件连接

本工程针对 B 节点：PB5 控制 OLED2 电源（低电平开启），PB6 为软件 I²C 时钟，PB7 为数据线。OLED 使用 SSD1306 兼容的 128×32 显存格式，I²C 7 位地址为 `0x3C`。PB4 原为 JTAG 引脚，程序关闭 JTAG 并保留 SWD，供 SW4 使用。

引脚对应依据用户提供的 `SCH_4T8003_GD32_2022-08-23.pdf` 原理图。该 PDF 未包含在仓库中。

## 准备开发环境

1. 安装 Keil MDK 和 `GigaDevice.GD32F30x_DFP` 设备包。本工程使用过 DFP 2.6.0、ARM Compiler 5.06。
2. 从兆易创新官网下载 **GD32F30x Firmware Library V3.0.3**，解压后放在仓库根目录的 `sdk/GD32F30x_Firmware_Library_V3.0.3/`。目录下应能找到 `Firmware/CMSIS` 和 `Firmware/GD32F30x_standard_peripheral`。固件库由原厂提供，未随此仓库再分发。
3. 在 Keil 打开 `projects/GD32F303CB/GD32F303CB.uvprojx`，按 **F7** 编译。Keil 生成 `projects/GD32F303CB/output/Project.hex`。
4. 连接 B 节点的 SWD，在 Keil 按 **F8** 烧录。本次实板演示使用 `firmware/GD32F303CB-Dino-Combo.hex`，可直接写入 B 节点。

**注意：** `projects/GD32F303CB/build-keil.ps1` 是另一套命令行构建方式，输出位于 `build/`。Keil 的 F8 使用 `output/Project.axf`；修改代码后请先在 Keil 按 F7，再按 F8，以免烧录旧版本。

## 电脑预览

电脑上安装 Python 3（包含 Tkinter）后运行：

```powershell
python projects/GD32F303CB/tools/dino_pc_preview.py
```

预览键位：空格或上方向键开始或跳跃、下方向键蹲下、`R` 重来、`P` 暂停。预览采用与固件相同的游戏规则，实际屏幕刷新速度仍以板上表现为准。

## 文件说明

- `projects/GD32F303CB/main.c`：游戏逻辑、按键与 OLED 驱动；只刷新变化的 OLED 区域。
- `projects/GD32F303CB/GD32F303CB.uvprojx`：Keil 工程。
- `projects/GD32F303CB/tools/dino_pc_preview.py`：电脑预览。
- `projects/GD32F303CB/tools/image_to_oled.py`、`gif_to_oled.py`：之前图片和 GIF 的 OLED 编码工具。
- `projects/GD32F303CB/assets/`、`oled_image.h`、`oled_animation.h`：之前的静态图片和动画实验素材；当前游戏固件不引用这些头文件。
- `firmware/GD32F303CB-Dino-Combo.hex` 为本次课程交付固件，`firmware/GD32F303CB-Dino.hex` 为旧版固件。

## 构建验证

连击版使用 Arm GNU 工具链构建，并通过 4T DAPLINK 烧录至 B 节点。HEX 中的 6,752 个数据字节逐地址读回一致。实拍记录了游戏运行和反色结算。固定输入脚本下，固件与电脑预览的 3,000 帧画面逐像素一致。
