[English](README.md) · **中文**

# Hald LUT Baker

把 Lightroom Classic 的预设批量转换成 `.cube` 三维 LUT，全程无需手动干预。

指定一个目录，它会为 Lightroom 里的每一个 Develop 预设生成一个 `.cube` 文件，可以直接
导入 DaVinci Resolve、Premiere、Final Cut、OBS、RapidRAW、darktable，或任何支持三维
LUT 的软件。

| Lightroom Classic —— 自带预设 `LN06` | Photomator —— 同一个预设转换成的 `LN06.cube` |
|---|---|
| ![Lightroom Classic 应用预设 LN06](images/lr-LN06.jpg) | ![Photomator 应用转换后的 LN06 LUT](images/photomator-LN06.jpg) |

**接近的效果** LUT 能把预设带到一个完全不认识 Lightroom 预设的软件里，
但每个软件在应用 LUT **之前**都有自己一套 RAW 解码方式，所以只能期待接近，不能期待完全相同。
详见[不能转换的功能](#不能转换的功能)。

> 不再维护， 欢迎自行 fork 修改。

---

## 原理

预设只是一组滑块数值，不是一个色彩变换，而 Adobe 的处理管线是封闭的——所以没有任何公式能把
预设直接算成 LUT 数据。这个工具改为让 Lightroom 来做这件事：

1. 从一张 *identity Hald CLUT* 出发——图中的像素按已知顺序穷举了 64×64×64 网格里的每一种
   颜色。
2. 在 Lightroom 里给它套用预设，然后导出。
3. 把像素读回来。每个像素现在装的就是这个预设对该颜色做了什么。这就是一个三维 LUT。

因为渲染是 Lightroom 自己做的，结果会紧跟 Lightroom——在下面这些限制之内。

---

## 不能转换的功能

三维 LUT 只做颜色到颜色的映射，它不知道像素在画面的什么位置，也不知道画面里有什么，所以
任何与位置或画面内容相关的功能都无法转换：

| 预设功能 | 结果 |
|---|---|
| 颗粒 Grain | **会毁掉 LUT**——把网格格点随机化。这些请删掉。 |
| 暗角 Vignette | 无法转换——与位置相关。 |
| 清晰度、去薄雾、纹理、锐化、降噪 | 无法转换——基于半径运算。 |
| 蒙版、渐变滤镜、径向滤镜、AI 选区 | 无法转换——属于局部调整。 |
| 自动色调、自动白平衡、Adaptive/AI 预设 | **结果是垃圾，而且会卡住批处理**——它们要分析画面内容，而色彩网格图不是照片。默认已跳过，见「疑难排解」。 |
| 镜头校正、几何校正 | 无法转换。 |

其余部分都能忠实转换：曝光、对比度、色调曲线、白平衡、HSL、颜色分级、分离色调、黑白混色、
校准。

还有一个限制：这个 LUT 复现的是预设**作用在已渲染的 sRGB 图像上**的效果，而不是作用在 RAW
上的效果——Lightroom 的 RAW 管线中色调映射顺序不同，所以同一预设用在 RAF/CR3 上会接近但
不完全相同。如果 LUT 是给视频或已转好的 JPEG/TIFF 用的，那这正是你要的。

---

## 环境要求

| | |
|---|---|
| **Lightroom Classic** | 任何带 Lua SDK 的版本（6 及以上）。云端版的「Lightroom」**不行**——它没有插件 SDK。 |
| **Python 3** | 3.7 及以上。macOS 自带 `/usr/bin/python3`。 |
| **numpy** | `python3 -m pip install --user numpy` |
| **ffmpeg** | 用于 16 位 TIFF 的读写。macOS：`brew install ffmpeg`。会自动在 `PATH` 里查找；也可以用 `--ffmpeg /路径/ffmpeg` 指定，或设置环境变量 `HALD_FFMPEG`。 |

不需要其他 Python 包。这里特意**没有**用 Pillow——它处理不了 16 位 RGB。

---

## 文件放在哪里

所有文件都在同一个工作目录下，默认是 `~/Downloads/HaldBake/`。这个路径是相对于用户主目录
的，所以 macOS 和 Windows 上每个用户都能直接用，不用改任何东西。

想放到别的位置（外置硬盘、临时盘之类），需要改**两处**，并保持一致：

1. `HaldBake.lrplugin/HaldBake.lua` 顶部的 `WORK_DIR`
2. Python 脚本：设置环境变量 `HALD_DIR`，或者直接用参数指定路径

```bash
export HALD_DIR=/Volumes/Scratch/HaldBake
python3 make_hald.py
python3 hald2cube.py
```

两个脚本也都支持 `-i` / `-o`，优先级最高，会覆盖上面所有设置。

插件也会读 `HALD_DIR`，但别依赖它：macOS 上从 Dock 或 Finder 启动的 Lightroom 看不到你在
终端里设的环境变量。改 Lua 里的 `WORK_DIR` 才是可靠的做法。

---

## 安装

**1. 脚本** —— `make_hald.py` 和 `hald2cube.py` 放在任意位置即可。本文假设放在
`~/Documents/LR-PresetToCube/`。

**2. 插件** —— 把整个 `HaldBake.lrplugin` 文件夹复制到 Lightroom 的自动加载目录：

- **macOS** —— `~/Library/Application Support/Adobe/Lightroom/Modules/`
- **Windows** —— `%APPDATA%\Adobe\Lightroom\Modules\`

`Modules` 目录不存在就自己新建。然后**重启 Lightroom Classic**——插件只在启动时扫描。

在 File → Plug-in Manager（文件 → 增效工具管理器）里确认：应该能看到「Hald LUT Baker」
且状态是绿色。如果不想用 Modules 目录，也可以在这个界面点 **Add**，直接选中
`HaldBake.lrplugin` 文件夹。

---

## 使用步骤

### 第 1 步 —— 把预设装进 Lightroom Classic

Develop 预设存放在目录之外，位置是：

- **macOS** —— `~/Library/Application Support/Adobe/CameraRaw/Settings/`
- **Windows** —— `%APPDATA%\Adobe\CameraRaw\Settings\`

一个子文件夹对应一个预设组。把 `.xmp` 预设丢进去（或者通过 Lightroom 的预设面板导入），
然后重启。确认它们出现在 Develop → Presets 里。

### 第 2 步 —— 放好 identity Hald 图

压缩包里已经带了一张现成的，复制到插件读取的位置即可：

```bash
mkdir -p ~/Downloads/HaldBake
cp identity.tif ~/Downloads/HaldBake/
```

Windows 下把 `identity.tif` 复制到 `%USERPROFILE%\Downloads\HaldBake\`。

这张图是 512×512、16 位、64³ 网格——除非有特殊需求，这就是最合适的选择。要换网格尺寸：

```bash
python3 make_hald.py -n 36
```

它会直接写到 `~/Downloads/HaldBake/identity.tif`。网格尺寸见下文的表格。`-o` 可以改输出
路径，但插件只认默认路径。

### 第 3 步 —— 新建一个一次性目录（catalog）

File → New Catalog，起名比如 `HaldBake`。

**这一步不能省。** 插件会为每个预设导入一张照片，而 Lightroom SDK 没有「从目录中移除」
的接口，所以用正式目录会被塞进几百张垃圾照片。更重要的是，**在已经含有这些 Hald 照片的
目录里重跑，会让预设一个叠一个**，并且悄无声息地把 LUT 弄错。每次运行都用一个新目录。

### 第 4 步 —— 转换预设

File → Plug-in Extras → **Bake develop presets to Hald images**
（在 Library 模块下也可以从 Library → Plug-in Extras 进入）

它会先报告选中了多少个预设、跳过了多少个，然后给两个选项：

- **First 3 only** —— 只跑前 3 个，用来试运行。第一次务必先跑这个。
- **Convert all** —— 正式运行。

输出在 `~/Downloads/HaldBake/out/`，按预设组分子目录，和 Lightroom 预设面板里看到的结构
一致：

```
out/
    #WL - 1 - Landscape/
        Aerial 1 - Skies Above.tif
        Landscape 5 - Kodak.tif
    VSCO/
        S - Kodak Portra 400.tif
```

每个预设大约几秒钟。

### 选择要转换哪些预设组

**预设数量会比你自己装的多得多。** Lightroom 会把它自带的预设组和你的一起列出——
`Portraits:`、`Style:`、`Subject:`、`Seasons:`、`Auto+`、`Video:` 以及那些旧版分组，
加起来 300 多个。其中转换不出东西的（adaptive/AI、颗粒、锐化、暗角、光学）已默认过滤掉；
其余的能正常转换，所以保留了。

要精确挑选，不需要改代码：

1. 运行插件，然后点 **Cancel**。此时 `~/Downloads/HaldBake/groups.txt` 已经写好了。
2. 打开这个文件。每个组占一行：标记、预设数量、组名。
   ```
   bake   72  VSCO
   skip    9  Adaptive: Sky
   bake   13  Creative
   ```
3. 把不想要的组的 `bake` 改成 `skip`，保存。
4. 再运行一次插件。对话框会提示它正在使用 `groups.txt` 里的选择。

删掉 `groups.txt` 就回到插件的默认设置。之后新出现、而文件里没有列出的组，也按默认处理。

### 第 5 步 —— 转成 .cube

```bash
python3 hald2cube.py
```

读取 `~/Downloads/HaldBake/out/`，输出到 `~/Downloads/HaldBake/cube/`。组的子目录结构会
保留，也就是 `cube/<组名>/<预设名>.cube`。它是递归查找的，所以平铺的一堆 TIFF 也能处理。
路径可以用 `-i` 和 `-o` 改。

### 第 6 步 —— 清理

删掉 `~/Downloads/HaldBake/in/`（每个预设一份 Hald 拷贝，很占空间）以及那个一次性目录。

---

## 验证结果是否正确

两个测试，都值得做一次。

**identity 回环测试** —— 验证工具链本身没问题，不涉及 Lightroom：

```bash
mkdir -p /tmp/haldcheck/in
cp ~/Downloads/HaldBake/identity.tif "/tmp/haldcheck/in/IDENTITY.tif"
python3 hald2cube.py -i /tmp/haldcheck/in -o /tmp/haldcheck/out
```

`/tmp/haldcheck/out/IDENTITY.cube` 的第一行数据必须是 `0.000000 0.000000 0.000000`，
数据行数必须等于网格数的三次方（64³ 就是 262,144 行）。

**中性预设对照测试** —— 验证 *Lightroom* 那一侧是中性的。如果你的预设包里有「Clear All」
之类什么都不改的复位预设，它转换出来的 LUT 应该接近 identity。如果不是，说明 Lightroom 额外
叠加了它自己的基础渲染（通常是导入时的色彩空间不匹配），那么每一个 LUT 都会带上这个偏移。

然后才是真正的检验：把某个 `.cube` 套在一张照片上，和 Lightroom 里用同一个预设的效果对比。
应该很接近——但不会逐像素相同，因为两个软件在 LUT 介入之前对 RAW 的解码方式就不一样。

---

## 网格尺寸

Hald 图必须是正方形，所以网格数必须是完全平方数：25、36、49、64、81 ……

| 网格 | Hald 图尺寸 | `.cube` 数据行数 | 单个 LUT 大小 |
|---|---|---|---|
| 25³ | 125×125 | 15,625 | 约 0.4 MB |
| 36³ | 216×216 | 46,656 | 约 1.2 MB |
| **64³（默认）** | 512×512 | 262,144 | 约 6.7 MB |
| 144³ | 1728×1728 | 2,985,984 | 约 80 MB |

**64 是实际可用的上限。** 再往上就会遇到拒绝加载或处理不了这种 LUT 的软件——大多数调色
软件真正测试过的尺寸是 33 和 65。往下则会在色相过渡剧烈的预设上损失精度（橙青调、胶片
模拟这类）。对于平滑的影调类预设，36³ 和 64³ 的差别看不出来。

---

## 疑难排解

**批处理停在「AI Updates Recommended」弹窗上。**
Lightroom 列出的不只是你装的预设，**还包括它自带的预设组**，其中就有 adaptive/AI 那几组
（`Adaptive: Subject`、`Adaptive: Sky`、`Adaptive: Portrait`）。这类预设一旦被套用，
Lightroom 会要求先更新它的 AI 模型版本才肯导出——而且每张照片都问一次，所以长时间运行
到最后会变成一连串弹窗。

这些预设本来也转换不出东西：它们要分析画面内容，而一张色彩网格图既没有主体也没有天空。
**`HaldBake.lua` 已通过 `SKIP_GROUPS` 默认跳过它们。**

如果还是弹了出来，点 **Cancel**（不要点 Export——勾着「Update affected photos」的话，
它会在一张色彩网格图上跑 AI 主体识别，又慢又毫无意义），然后用左上角标识牌上进度条的
**X** 停止整个任务。已经在 `out/` 里的文件都是完好的。

要精确控制转换哪些预设，改 `~/Downloads/HaldBake/groups.txt` 里的 `bake`／`skip` 标记
——见上文「选择要转换哪些预设组」。

**Plug-in Manager 里是绿色，但菜单里找不到命令。**
去 **File → Plug-in Extras** 找，不是 Library。`Library` 菜单只在 Library 模块下才存在
——在 Develop 模块下菜单栏显示的是 `Develop`。插件正是为此在两个位置都做了注册。

**提示「Baked 0 of 3」。**
导出执行了但没有拿到渲染结果。把 `HaldBake.lua` 里的 `session:doExportOnCurrentTask()`
换成 `session:doExportOnNewTask()`。

**提示「Missing identity Hald」。**
先完成第 2 步。插件只认这个路径：`~/Downloads/HaldBake/identity.tif`。

**提示「No develop presets found in this catalog.」**
预设没装在 Lightroom 读取的位置（见第 1 步），或者装完之后没有重启 Lightroom。

**所有 LUT 看起来都一样，或者像是好几个预设叠在一起。**
预设叠加了：你在已经有 Hald 照片的目录里重跑了。换一个新目录，并且先删掉
`~/Downloads/HaldBake/in/`。

**LUT 有色阶断层（banding）。**
导出成了 8 位。插件是明确请求 16 位的，所以这说明 `LR_export_bitDepth` 与你的 Lightroom
版本不匹配——检查 `HaldBake.lua` 里的导出设置那一段。

**报错 `ffmpeg not found`。**
`brew install ffmpeg`，或者用 `--ffmpeg /路径/ffmpeg` 指定，或者设置 `HALD_FFMPEG`。

---

## 文件说明

```
identity.tif                 预先做好的 64^3 identity Hald，可直接使用
make_hald.py                 生成其他网格尺寸的 identity Hald
hald2cube.py                 把导出的 Hald 图转成 .cube LUT
HaldBake.lrplugin/
    Info.lua                 插件清单、菜单注册
    HaldBake.lua             枚举预设、导入、套用、导出
```

工作目录，全部位于 `~/Downloads/HaldBake/` 下：

```
identity.tif                 identity Hald 图（复制或生成的）
groups.txt                   所有预设组的 bake/skip 清单，可直接编辑
in/                          每个预设一份拷贝，会被导入 Lightroom
out/                         转换好的 TIFF，按预设组分子目录
cube/                        最终的 .cube LUT，子目录结构相同
```

---

## 许可

MIT —— 见 [LICENSE](LICENSE)。随便用。
