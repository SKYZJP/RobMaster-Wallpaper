# RobMaster-Wallpaper

> 《强迫症大师系列 - 中正壁纸》| 免费生成自动对中的强迫症壁纸

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://python.org)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Platform](https://img.shields.io/badge/Platform-Windows-lightgrey.svg)](https://github.com/您的用户名/RobMaster-Wallpaper/releases)

免费生成自动对中的强迫症壁纸，可用 Win11 自动 4 分屏验证。根据有效分辨率（排除任务栏）自动对中，多参数定制，无限清晰，强迫症患者必备。

## ✨ 功能特点

- 🎯 **智能居中**：自动排除任务栏，根据有效分辨率绝对居中
- 🖼️ **四分屏验证**：专为 Win11 自动 4 分屏设计，对齐完美
- 🎨 **自由定制**：背景色/十字线色/四角方块颜色均可自定义
- 📐 **多参数调节**：间隔比例、缩放倍数、方块高度精细控制
- 💾 **配置持久**：参数自动保存，重启不丢失
- 🖥️ **托盘常驻**：系统托盘快捷操作，右键一键呼出菜单
- 📦 **一键打包**：支持输出路径自定义与目录压缩

## 🚀 使用方法

### 方式一：源码运行（需 Python 3.8+）

```bash
# 1. 克隆或下载本项目
git clone https://github.com/您的用户名/RobMaster-Wallpaper.git
cd RobMaster-Wallpaper

# 2. 安装依赖
pip install -r requirements.txt

# 3. 运行程序
python main.py

方式二：直接使用（推荐 ⭐）
前往 Releases 下载最新 .exe 版本，解压后双击运行即可，无需安装 Python。
📂 项目结构
12345678
📂 RobMaster-Wallpaper/ ├── main.py                      # 主程序入口 ├── logo.ico                     # 托盘与窗口图标 ├── 微信支付宝收款码.png          # 捐赠二维码（可选） ├── requirements.txt             # Python 依赖列表 ├── README.md                    # 项目说明文档 ├── LICENSE                      # MIT 开源协议 └── .gitignore                   # Git 忽略规则
🛠️ 打包成 exe（可选）
bash
1234567
# 1. 安装 PyInstallerpip install pyinstaller# 2. 打包命令（单文件 + 无控制台 + 指定图标）pyinstaller --onefile --windowed --icon=logo.ico --name=中正壁纸 main.py# 3. 生成的 exe 位于 dist/ 目录
💡 打包后请将 logo.ico 和 微信支付宝收款码.png 与 中正壁纸.exe 放在同一目录，否则图标和捐赠功能可能无法加载。
⚙️ 配置说明
首次运行会在程序同级目录生成 wallpaper_config.json，包含以下可配置项：
json
123456789
{  "gap_percent": 8,           // 十字线间隔百分比  "block_colors": [[255,255,255]]*4,  // 四角方块颜色 [R,G,B]  "background_color": [0,0,0],        // 背景颜色  "gap_color": [0,0,0],               // 十字线颜色  "scale_factor": 16,                 // 缩放倍数（16=16 倍超清）  "height_percent": 5,                // 方块区域占屏幕高度百分比  "output_dir": "C:\\Users\\xxx\\Desktop"  // 输出目录}
❓ 常见问题
Q: 为什么打包后图标不显示？
A: 请确保 logo.ico 与 中正壁纸.exe 在同一目录。
Q: 捐赠二维码图片找不到？
A: 请将 微信支付宝收款码.png 放在与 exe 同级目录。
Q: 可以修改默认输出路径吗？
A: 可以，在配置窗口中点击"浏览"选择任意文件夹。
Q: 程序可以开机自启吗？
A: 可将 exe 快捷方式放入 shell:startup 目录实现开机启动。
📜 许可证
本项目采用 MIT License 开源协议，您可自由使用、修改与分发，但请保留原作者署名。
🙋 作者
强迫症大师 | 2026.05.19
如果本项目对您有帮助，欢迎点击右上角 ⭐ Star 支持！
也欢迎 捐赠支持 开发者继续优化～
🔄 更新日志
v1.0.0 (2026.05.19)
✅ 首次公开发布
✅ 智能居中 + 四分屏验证
✅ 多参数定制 + 托盘常驻
✅ 单实例保护 + 打包兼容
