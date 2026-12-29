# 圆周率计算器 · Aero π

一款 **Windows 7 Aero 玻璃风格** 的桌面圆周率计算器：自定义小数点后位数（1 – 1,000,000 位），用纯 Python 整数运算在 **本地 CPU** 上计算，支持实时进度、取消、复制与保存。

![界面预览](screenshots/preview.png)

> 界面完全自绘：无边框半透明玻璃窗体、Win7 风格标题栏按钮、玻璃球 π 徽标、高光渐变按钮、胶囊预设、流光进度条与圆角结果面板。不依赖任何系统主题，在 macOS 和 Windows 上呈现一致的 Aero 观感。

## 下载（GitHub Releases）

- **macOS（Apple Silicon / arm64）**：[PiAeroCalculator-macOS-arm64.zip](https://github.com/grfbh5b9md-stack/pi-aero-calculator/releases/latest/download/PiAeroCalculator-macOS-arm64.zip)
- **Windows 10/11（x64）原生包（推荐）**：[PiAeroCalculator-Windows-x64-pyinstaller.zip](https://github.com/grfbh5b9md-stack/pi-aero-calculator/releases/latest/download/PiAeroCalculator-Windows-x64-pyinstaller.zip)（约 42 MB，GitHub Actions 在真实 Windows runner 上打包并通过 GUI 自检）
- **Windows 10/11（x64）免安装备选包**：[PiAeroCalculator-Windows-x64-portable.zip](https://github.com/grfbh5b9md-stack/pi-aero-calculator/releases/latest/download/PiAeroCalculator-Windows-x64-portable.zip)（约 88 MB）
- **SHA-256 校验和**：[SHA256SUMS.txt](https://github.com/grfbh5b9md-stack/pi-aero-calculator/releases/latest/download/SHA256SUMS.txt)
- **源码**：[github.com/grfbh5b9md-stack/pi-aero-calculator](https://github.com/grfbh5b9md-stack/pi-aero-calculator)

> 仓库只提交源码、图标与截图；`release/` 下的二进制产物通过 Releases 分发，不进入 Git 历史。克隆仓库后如需可执行文件，请下载上面的 Release 资产，或用下文脚本自行打包。

---

## 直接运行（macOS Apple Silicon 已打包）

当前工作区（以及 Release 附件）已生成可直接运行的独立应用（不需要安装 Python 或任何依赖）：

- `release/PiAeroCalculator.app`（约 78 MB，显示名「圆周率计算器 · Aero π」）
- `release/PiAeroCalculator-macOS-arm64.zip`（约 30 MB，便于拷贝/分享）

```bash
# 方式一：双击 release/PiAeroCalculator.app
# 方式二：命令行启动
open release/PiAeroCalculator.app

# 可选：运行应用内置自检（默认校验 10,000 位，也可指定 1,000,000）
release/PiAeroCalculator.app/Contents/MacOS/PiAeroCalculator --self-test
release/PiAeroCalculator.app/Contents/MacOS/PiAeroCalculator --self-test - 1000000
```

说明：

- 该应用为本机 **arm64（Apple Silicon）** 架构，使用 PyInstaller 打包并做了 ad-hoc 签名，**没有经过 Apple 公证**。
- 在本机直接打开即可；如果通过浏览器/聊天工具传到别的 Mac，可能被 Gatekeeper 拦截。届时在「系统设置 → 隐私与安全性」里选择「仍要打开」，或执行：
  ```bash
  xattr -dr com.apple.quarantine /path/to/PiAeroCalculator.app
  ```
- 自检模式会真实启动界面、等待默认计算完成、校验前 100 位与结果长度，然后自动退出；`-` 表示不保存截图。把 `-` 换成 PNG 路径即可顺带保存一张窗口截图。

---

## 直接运行（Windows 10 / 11 x64）

GitHub Release 提供两个 Windows 包，均无需安装 Python。

### 方案 A（推荐）：原生 PyInstaller 包

- 文件：`PiAeroCalculator-Windows-x64-pyinstaller.zip`（约 42 MB）
- 来源：由 GitHub Actions 工作流 [`.github/workflows/build-windows.yml`](.github/workflows/build-windows.yml) 在 `windows-latest`（真实 Windows x64，Python 3.13.17 x64 / PySide6 6.12.1 / PyInstaller 6.22.3）上自动构建。
- 已在 Windows runner 上实际跑通（[Actions 运行记录](https://github.com/grfbh5b9md-stack/pi-aero-calculator/actions/runs/52536478625)）：9 个内核单测全部通过（含 mpmath 10,000 位校验）→ PyInstaller 打包成功（解压后 102.8 MB，zip 43,665,031 字节）→ 启动打包后的 `PiAeroCalculator.exe --self-test`，窗口正常创建并完成 10,000 位计算，**退出码 0**。
- 使用：完整解压，进入 `PiAeroCalculator` 文件夹，双击 **`PiAeroCalculator.exe`**。整个文件夹需要一起分发，不要只复制 exe。
- 未做商业代码签名，首次运行如出现 SmartScreen 提示，请选择「更多信息 → 仍要运行」。
- 之后每次推送 `v*` 标签或手动触发 `workflow_dispatch`，工作流都会重新在 Windows 上构建、自检并把最新 zip 传到对应的 GitHub Release。

### 方案 B（备选）：免安装包（交叉组装）

- 文件：`PiAeroCalculator-Windows-x64-portable.zip`（约 88 MB）
- 在当前 macOS 开发机上交叉组装：MinGW-w64 编译的图形启动器 + 官方 Python 3.13.12 Windows 嵌入式运行时 + 完整解包的 PySide6-Essentials 6.12.1 / shiboken6 Windows 轮子 + 项目源码。
- 使用方法：完整解压后双击 `PiAeroCalculator.exe`；若被安全软件/组策略拦截，可双击 `Start.bat`；若启动失败，双击 `Start-Debug.bat` 查看控制台报错，目录下会生成 `error.log`。
- 包内组成：`PiAeroCalculator.exe`（图形启动器，带 π 图标与版本资源）、`runtime/`（Python 3.13.12 embeddable）、`site-packages/`（PySide6 + shiboken6 + Qt 运行库/插件）、`app/`（源码、图标与 `bootstrap.py`）、`Start.bat`、`Start-Debug.bat`、`README.txt`；`runtime/python313._pth` 已配置 `..\site-packages` 与 `..\app`，启动器把工作目录设为 `runtime` 以保证相对路径稳定解析。
- **验证状态**：这个免安装包本身只完成了静态校验（压缩包完整性、启动器 PE32+ x86-64 GUI 结构、38 处 import 在 Windows 标准库 / 运行时 / PySide6 中可解析、关键 DLL 与平台插件齐全、`_pylong.pyc` 存在、包内源码与仓库逐文件哈希一致），**未单独在真实 Windows 上启动过**；推荐优先使用已完成 Windows 实机自检的方案 A。

---

## 功能

| 功能 | 说明 |
| --- | --- |
| 自定义小数位数 | 输入框可填 **1 – 1,000,000** 的任意整数，`+ / −` 步进按钮会按当前数量级自适应步长 |
| 快捷预设 | `100`、`1,000`、`10,000`、`100,000`、`1,000,000` 五个胶囊按钮，点击即算 |
| 本地 CPU 计算 | Chudnovsky 级数 + 整数二分拆分；独立工作线程，界面保持流畅，全程不联网 |
| 实时进度 | 真实计算进度 + 流光进度条，显示当前阶段（二分拆分 / 整数开方 / 十进制转换 / 分组排版） |
| 中途取消 | 计算中主按钮变为红色「停止计算」，按 `Esc` 也可取消；取消后保留上一次结果 |
| 结果展示 | 每 10 位分组、每行 80 位等宽显示；带耗时、速度、小数位统计 |
| 一键复制 | 复制的是**连续数字**（不含空格换行），可直接粘贴到程序或文档 |
| 保存 TXT | 保存为 UTF-8 文本，内容为连续数字 + 换行；默认文件名 `pi_<位数>_digits.txt` |
| 窗口行为 | 标题栏拖动、双击最大化/还原、最小化、关闭、右下角拖拽缩放；启动时淡入 |
| 默认体验 | 启动后自动计算 10,000 位，打开就能看到结果 |

### 快捷键

| 快捷键 | 作用 |
| --- | --- |
| 在位数输入框按 `Enter`，或 `Ctrl+Enter` | 开始计算 |
| `Esc` | 计算中取消当前计算 |
| `Ctrl+Shift+C` | 复制结果连续数字 |
| `Ctrl+S` | 保存为 TXT |
| 双击标题栏 | 最大化 / 还原 |

> macOS 上这里的 `Ctrl` 指键盘上的 Control 键（不是 Command）；结果框内仍支持系统默认的 `Command+C` 复制选中文字。

---

## 从源码运行

环境要求：**Python 3.11+**（开发环境为 Python 3.13）、PySide6-Essentials 6.9+。

```bash
python3 -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt      # 若下载慢可加 -i https://mirrors.aliyun.com/pypi/simple/
python main.py
```

只想使用计算内核，不启动界面：

```bash
python -m pi_aero.core 1000          # 打印 1,000 位分组结果与耗时
python -m pi_aero.core 1000 --raw    # 只打印连续数字
```

---

## 打包成独立应用

打包后的程序是**单机可执行文件**，目标电脑不需要 Python。

### macOS（本机已打包）

```bash
bash scripts/build_macos.sh
```

- 产物：`release/PiAeroCalculator.app` 和 `release/PiAeroCalculator-macOS-<arch>.zip`。
- 脚本会自动写入显示名称、版本号并做 ad-hoc 签名校验；重新打包时旧产物会移到 `release/.previous_<时间戳>/`。
- 只能生成**当前机器架构**的包（本机为 arm64）。

### Windows 10 / 11（x64）

**已发布的 Windows 包**

Release 提供两个选择，见上文「直接运行（Windows 10 / 11 x64）」：推荐使用 GitHub Actions 在 Windows 上原生构建并通过 GUI 自检的 `PiAeroCalculator-Windows-x64-pyinstaller.zip`；`PiAeroCalculator-Windows-x64-portable.zip` 为交叉组装的免安装备选。

**自行在 Windows 上原生 PyInstaller 打包**

在 Windows 上（Python 3.11+ 64 位）执行：

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
scripts\build_windows.bat
```

- 产物：`release\PiAeroCalculator\PiAeroCalculator.exe`（PyInstaller one-dir 模式，整个 `PiAeroCalculator` 文件夹一起分发）。
- `assets\icon.ico` 已随仓库提供，打包时会写入 exe 图标。
- Windows 打包产物未签名，首次运行可能出现 SmartScreen 提示，选择「更多信息 → 仍要运行」即可。
- 该脚本已由 GitHub Actions 的 `windows-latest` 运行器实际执行通过（见上方运行记录），产物也通过了打包后 exe 的 `--self-test`（退出码 0）。本地复现时如遇依赖版本差异，请先按 `requirements.txt` 安装对应依赖并提交 Issue。

### 关于「Windows 7」的兼容性说明

这里的 **Win7 Aero 指的是视觉风格**，界面在 macOS 和 Windows 10/11 上都按同样的 Aero 玻璃语言自绘。

需要如实说明：本项目使用的 **PySide6 / Qt 6 与 Python 3.13 官方已不支持在 Windows 7 上原生运行**，因此上面的 Windows 包面向 Windows 10/11。如果你必须在正版 Windows 7 SP1 机器上运行，需要把界面层降级到 Python 3.8 + PyQt5 5.15（或 PySide2）并重新适配、打包；这不在本次交付范围内。

---

## 算法与精度

使用 Chudnovsky 公式，全部用 Python 大整数运算，不借助 `decimal` 或 `mpmath`：

```
π = 426880 · √10005 / Σ(k=0..∞) [ (-1)^k (6k)! (13591409 + 545140134k) / ((3k)! (k!)^3 · 640320^(3k)) ]
```

实现要点（`pi_aero/core.py`）：

1. **整数二分拆分（binary splitting）**：递归合并三元组 `(P, Q, T)`，避免逐项累加的分数爆炸。
2. **保护位**：实际按 `D + 24` 位运算；项数取 `(D + 24) // 14 + 2`，保证级数余项远小于截断误差。
3. **整数开方**：`math.isqrt(10005 × 10^(2·working))` 直接得到放大后的 `√10005`。
4. **纯整数截断**：`(Q × 426880 × sqrtC) // T` 得到 `π × 10^working`，再截取整数位 + 目标小数位。
5. **取消检查**：在每个叶节点检查取消事件，取消时抛出 `CalculationCancelled`，不会留下半成品。
6. **超长整数转字符串**：启动时调用 `sys.set_int_max_str_digits(0)`；Python 3.13 下大整数转十进制会懒加载 `_pylong`，打包脚本已通过 `--hidden-import _pylong` 显式包含（否则打包后运行时会报 `No module named '_pylong'`，这一点已被内置自检捕获并修复）。

### 正确性验证

- 与已知的 π 前 100 / 200 位逐字符比对通过。
- 用独立的高精度库 `mpmath` 在 **10,000 位**逐位交叉校验通过（`mpmath` 只用于测试，不是运行依赖）。
- 对 1 – 10,000 位多种长度验证了结果长度、分组排版与原始值一致性。
- 打包后的应用通过 `--self-test` 对 10,000 位和 1,000,000 位结果做了前 100 位与长度/状态校验。

### 性能实测

测试机：Apple Silicon（arm64）、macOS 26、Python 3.13.12、PySide6 6.12.1、PyInstaller 6.22.3。单线程 CPU 运算，具体耗时随 CPU 与缓存状态变化：

| 小数位数 | 实测耗时 | 速度 | 备注 |
| ---: | ---: | ---: | --- |
| 10,000 | 约 0.02 – 0.05 s（冷启动首次约 0.4 s） | 约 20 – 50 万位/秒 | 启动后自动计算 |
| 100,000 | 约 0.3 – 0.4 s | 约 25 – 31 万位/秒 | 界面冒烟测试与打包自检 |
| 1,000,000 | 约 14.7 – 15.4 s（最终打包版自检 **15.44 s**） | 约 6.5 – 6.8 万位/秒（**64,779 位/秒**） | 含二分拆分、开方、百万位十进制转换与分组排版 |

> 百万位耗时主要花在 Python 大整数转十进制字符串与界面文本排版上；计算全程不阻塞界面，可随时取消。

---

## 测试与自检

```bash
# 计算内核单元测试（9 个用例，含 mpmath 10,000 位交叉校验；未安装 mpmath 时该用例自动跳过）
.venv/bin/python -m unittest discover -s tests -v

# 界面冒烟测试：真实启动窗口，覆盖默认 10,000 位、预设 100,000 位、复制、自定义 12,345 位、
# 保存 TXT（替换文件对话框验证写盘内容）、非法输入、步进按钮、最小尺寸、取消百万位、最大化/还原
.venv/bin/python scripts/ui_probe.py

# 源码模式自检并截图（可选位数参数）
.venv/bin/python main.py --self-test screenshots/selfcheck.png
.venv/bin/python main.py --self-test screenshots/selfcheck_1m.png 1000000
```

最近一次验证结果：

- 内核单元测试：`Ran 9 tests ... OK`
- 界面冒烟测试：`ALL UI CHECKS PASSED`
- 打包应用自检（macOS 源码与打包版）：`SELFTEST OK digits=10000 raw_len=10002 ...` 与 `SELFTEST OK digits=1000000 raw_len=1000002 elapsed=15.44 s ...`
- 从发布 zip 重新解压后的 macOS 应用：签名校验通过、`--self-test` 通过
- **Windows 原生构建（GitHub Actions，`windows-latest`）**：9 个单测（含 mpmath）`OK` → PyInstaller 6.22.3 打包成功（产物 102.8 MB）→ `PiAeroCalculator.exe --self-test` 退出码 `0`；运行记录 [#52536478625](https://github.com/grfbh5b9md-stack/pi-aero-calculator/actions/runs/52536478625)
- Windows 免安装备选包（交叉组装）：压缩包完整性（`unzip -t`）、启动器 PE32+ x86-64 GUI 结构与导入表、`_pth` 相对路径、38 处 import 在 Windows 标准库 / 运行时 / PySide6 中均可解析、关键 DLL 与平台插件齐全、包内源码与仓库逐文件 SHA-256 一致——以上静态检查全部通过；该备选包本身未单独在 Windows 实机启动

> 耗时受磁盘缓存、CPU 调频影响会有波动（同为 10,000 位，不同次运行在约 20 ms – 0.45 s 之间）；表格中的百万位数据取自最终打包版自检。

`screenshots/` 目录保留了默认界面、100,000 位、运行中、最小尺寸、最大化及百万位自检等截图，便于核对。

---

## 项目结构

```
.
├── .github/workflows/build-windows.yml  # Windows 原生构建 + GUI 自检 + 回传 GitHub Release
├── main.py                      # 源码入口
├── pi_aero/
│   ├── core.py                  # Chudnovsky + 二分拆分计算内核（可独立命令行使用）
│   ├── widgets.py               # 自绘 Aero 控件：玻璃按钮、标题栏按钮、π 玻璃球、进度条、玻璃卡片
│   ├── theme.py                 # 字体解析与全局样式表
│   ├── main_window.py           # 无边框玻璃窗体、计算线程、交互与复制/保存逻辑
│   └── app.py                   # QApplication 启动与 --self-test 自检模式
├── scripts/
│   ├── generate_icon.py         # 生成 icon.png / icon.ico / icon.icns（需要 Pillow + 系统字体）
│   ├── ui_probe.py              # 开发期界面冒烟测试（自动点击、断言、截图）
│   ├── build_macos.sh           # macOS 打包脚本
│   └── build_windows.bat        # Windows 打包脚本
├── assets/                      # icon.png / icon.ico / icon.icns
├── tests/test_core.py           # 计算内核单元测试
├── release/
│   ├── PiAeroCalculator.app     # 已打包的 macOS 应用（arm64）
│   ├── PiAeroCalculator-macOS-arm64.zip
│   ├── PiAeroCalculator-Windows-x64-pyinstaller.zip # GitHub Actions 原生构建（已通过 Windows 实机自检）
│   ├── PiAeroCalculator-Windows-x64-portable.zip   # Windows 免安装备选（交叉组装，静态校验）
│   └── SHA256SUMS.txt
├── screenshots/                 # 界面预览与验证截图
├── requirements.txt
└── README.md
```

> Git 仓库通过 `.gitignore` 排除了 `release/`、`build/`、`.venv/`、`.wheels/`、`__pycache__/` 与 `.workbuddy/`，只跟踪源码、脚本、图标、测试与截图。

---

## 设计说明与已知边界

- **范围上限 1,000,000 位**：这不是算法限制，而是为了界面流畅与内存可控做的产品限制；如果需要更高位数，可调整 `pi_aero/core.py` 里的 `MAX_DECIMAL_PLACES`，但结果展示与复制会随之变慢。
- **取消响应**：二分拆分阶段在每个叶节点检查取消，响应及时；如果正好卡在一次超大整数乘法、开方或十进制转换中，需要等当前这一步完成（通常远小于 1 秒），期间按钮显示「正在停止…」。
- **窗口透明与阴影**：外框圆角外为透明区域，使用自绘多层投影，因此必须保留系统合成（现代 macOS / Windows 默认开启）。Windows 7 经典主题（关闭 Aero 合成）下透明区域会显示为黑色，本项目未针对该模式做兼容。
- **不联网**：应用不包含任何网络请求代码；打包时也排除了 PySide6 的网络/QML 等非必要模块（Qt 自身依赖的框架除外）。
