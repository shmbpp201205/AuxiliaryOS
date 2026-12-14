# AuxiliaryOS · Xiaomi Pad 8 Pro

[English](#english) · [通用分支 / General branch](https://github.com/shmbpp201205/AuxiliaryOS/tree/main) · [Project SunUEFI](https://github.com/shmbpp201205/Project-SunUEFI)

本分支对应第一阶段启动界面实测版。验证设备为小米平板 8 Pro（`piano`，SM8750，京东方屏），系统为 Windows 11 ARM64 28000.3620。实测组合为 **AuxiliaryOS v3 + SunUEFI v4**。v4 的模糊放大动画在固件中运行。

## 启动过程与改动

1. 在 SunUEFI 选择 `WINDOWS` 后，固件把选择页过渡到启动图，显示镜像校验、内核解压、设备树准备和内核交接进度。
2. AuxiliaryOS 接着绘制矢量机型标识、两侧图案和底部署名。“正在加载”后显示当前阶段。进度条根据设备检测、存储识别和菜单就绪等事件平滑推进，到达下一阶段前停在当前进度。
3. 内屏开始输出首个有效双 DSI 帧后，系统才释放固件画面，处理此前在“检测设备”时出现的黑屏。
4. AuxiliaryOS 扫描 EFI 卷。检测到唯一的 Windows Boot Manager 时，启动菜单默认选中它。多个 Windows 卷同时出现时，菜单等待用户选择。
5. 交给 Windows 时，AuxiliaryOS 清除加载文字、进度条和署名，通过 ACPI BGRT 传递居中的机型标识与两侧图案。转圈和安装阶段的提示由 Windows 绘制。

本分支还包含 Windows 28000 引导兼容性及显示、供电、蓝牙和 USB-C 的 ACPI 适配。NT36532 在启动槽位信息缺失时会按面板型号继续查找 A/B 分区中的触控固件。WCN7860 默认交给 Windows 初始化，处理此前出现的 Wi-Fi 代码 10 和登录前等待过长。

## English

Phase one was tested on a Xiaomi Pad 8 Pro (`piano`, SM8750, BOE panel) running Windows 11 ARM64 28000.3620. The tested pair is **AuxiliaryOS v3 and SunUEFI v4**. The firmware runs the v4 blur and zoom transition.

1. Selecting `WINDOWS` in SunUEFI starts the transition and shows progress for image verification, kernel decompression, device tree setup and kernel handoff.
2. AuxiliaryOS continues the vector scene with the model name, side graphics, a short stage label and centered credits. The bar advances smoothly to milestones such as device detection, storage discovery and menu readiness. It waits at each milestone until the next event.
3. The firmware image stays visible until the panel presents its first valid dual-DSI frame. This addresses a black screen during device detection.
4. The built-in EFI scanner selects Windows Boot Manager when it finds exactly one matching volume. With multiple matches, the menu waits for a choice.
5. At handoff, AuxiliaryOS removes the status line, progress bar and credits. ACPI BGRT supplies the centered model artwork. Windows draws its own spinner and setup messages.

This branch also adapts the Windows 28000 loader path and ACPI resources for display, power, Bluetooth and USB-C. When the boot slot is missing, the NT36532 driver looks for panel-specific touch firmware across the A/B partitions. Windows initializes WCN7860 by default to address Wi-Fi Code 10 and delays before sign-in.

## 构建与打包 / Build and package

在 Linux 上将两个仓库放在同一级目录。实测工具链为 AArch64 GCC 15.2、Binutils 2.46 和 GNU Make 4.4.1。打包需要 Python 3 和 `device-tree-compiler` 提供的 `fdtput`。下面的命令从 SunUEFI 的原始模板生成新的镜像。

Place both repositories side by side on Linux. The tested build used AArch64 GCC 15.2, Binutils 2.46 and GNU Make 4.4.1. Packaging requires Python 3 and `fdtput` from `device-tree-compiler`. The commands below use the original SunUEFI template.

```bash
git clone --branch xiaomi-pad-8-pro https://github.com/shmbpp201205/AuxiliaryOS.git
git clone https://github.com/shmbpp201205/Project-SunUEFI.git
cd AuxiliaryOS
git submodule update --init --recursive
out="$(pwd)/../piano-out"
mkdir -p "$out"
cp configs/piano_defconfig "$out/.config"
make O="$out" ARCH=arm64 olddefconfig
make -j8 O="$out" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- LTO=0 \
    CFLAGS=-Wno-error=format-security kernel.kern initramfs.cpio
git -C ../Project-SunUEFI show 0dc76ef970654b2a72f7a8440f559ccd78e3064b:vendor/auxos/AuxiliaryOS.img > "$out/template.img"
python3 utils/pack-piano.py "$out/template.img" "$out/kernel.kern" \
    "$out/initramfs.cpio" "$out/AuxiliaryOS.img"
cp "$out/AuxiliaryOS.img" ../Project-SunUEFI/vendor/auxos/AuxiliaryOS.img
```

打包器从模板提取设备树，移除 PM8550B eUSB2 中继器的 `qcom,param-override-seq`，保留主机模式参数，校验设备树哈希并回读打包结果。输出文件名需未被占用。镜像沿用已解锁测试机的模板布局，保留原始 AVB 元数据。内核中的构建信息可能随环境变化。

The packer extracts the device tree, removes `qcom,param-override-seq` from the PM8550B eUSB2 repeater, preserves the host settings, checks the resulting tree hash and reads the image back. Use a fresh output filename. The image retains the template layout and original AVB metadata used on the unlocked test device. Kernel build metadata can vary across environments.

实测镜像 / Tested `AuxiliaryOS-Piano-Win28000-Vector-20261214-v3.img` SHA-256

```text
2fa6ba031a040273099ba061121792475f4e31fb5cd78a9aa594cce0569c2c72
```

## 源码与致谢 / Sources and credits

- 通用源码 / Upstream source · [BigfootACA/AuxiliaryOS · b1c10c04](https://github.com/BigfootACA/AuxiliaryOS/commit/b1c10c0404706c52386426b5386ffd4f46e39c26)
- Piano 蓝牙与启动项识别 / Bluetooth and boot selection · [GUF296/AuxiliaryOS · 0a56f03e](https://github.com/GUF296/AuxiliaryOS/commit/0a56f03ec970fe64201182b7a3c94042683ffef7)
- 矢量绘制与字形 / Vector renderer and glyphs · [piano-scene.h](include/piano-scene.h) · [piano-vectors.py](utils/piano-vectors.py) · [Noto Sans SC](user/gui/fonts/OFL-NotoSansSC.txt)
- 配套固件 / Companion firmware · [Project SunUEFI](https://github.com/shmbpp201205/Project-SunUEFI)
