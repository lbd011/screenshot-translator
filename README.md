# 📷 截图翻译工具 (Screenshot Translator)

一款基于 Python + PyQt6 的桌面截图翻译工具，能够自动识别截图中的英文文字并翻译为中文。

---

## ✨ 功能特性

- **多种输入方式**：剪贴板粘贴（Ctrl+V）、文件打开（Ctrl+O）、拖放图片
- **OCR 文字识别**：使用 Tesseract 引擎精准识别英文
- **智能翻译**：通过 MyMemory API 翻译为中文（免费、无需 API Key）
- **双重展示**：
  - 🈶 翻译文字覆盖在原图上（类似 Google Lens）
  - 📖 中英对照文本 + 纯翻译文本 + 原文
- **快捷操作**：复制翻译文本、保存翻译图片
- **后台翻译**：翻译在后台线程进行，不阻塞 UI
- **日志记录**：所有操作都有日志，方便排查问题

---

## 🚀 快速开始

### 1. 确保 Tesseract OCR 已安装

Tesseract 安装在本项目的 `tesseract.exe`，已自动配置。

### 2. 运行程序

双击 `启动截图翻译工具.bat` 即可运行！

或在命令行中：
```bash
cd D:\develop\python.project\screenshot-translator
python main.py
```

---

## 📋 使用方法

### 输入图片

| 方式 | 操作 |
|------|------|
| 粘贴截图 | 按 `Ctrl+V` 或点击工具栏"📋 粘贴截图" |
| 打开文件 | 按 `Ctrl+O` 或点击工具栏"📁 打开图片" |
| 拖放 | 直接拖放图片文件到窗口 |

### 翻译

1. 加载图片后，点击"🔄 开始翻译"按钮（或按 `Ctrl+T`）
2. 等待 OCR 识别和翻译完成（通常 2-3 秒）
3. 查看结果：
   - **左侧**：切换"原图"和"翻译覆盖"标签查看对比
   - **右侧**：查看中英对照、纯翻译、原文

### 导出结果

| 操作 | 方式 |
|------|------|
| 复制翻译文本 | 点击"📝 复制翻译文本"按钮 |
| 保存翻译图 | 按 `Ctrl+S` 或点击"💾 保存翻译图" |

---

## ⌨️ 快捷键

| 快捷键 | 功能 |
|--------|------|
| `Ctrl+V` | 从剪贴板粘贴截图 |
| `Ctrl+T` | 开始翻译 |
| `Ctrl+O` | 打开图片文件 |
| `Ctrl+S` | 保存翻译覆盖图片 |

---

## 🗂️ 项目结构

```
screenshot-translator/
├── main.py                    # 程序入口
├── 启动截图翻译工具.bat        # 一键启动脚本
├── requirements.txt           # Python 依赖
├── config.json                # 配置文件（自动生成）
├── app.log                    # 运行日志
├── README.md                  # 本文件
│
├── core/                      # 核心模块
│   ├── ocr.py                 # OCR 文字识别 (Tesseract)
│   ├── translator.py          # 翻译引擎 (MyMemory)
│   └── image_overlay.py       # 图像覆盖翻译
│
├── ui/                        # UI 模块
│   └── main_window.py         # 主窗口界面 (PyQt6)
│
├── utils/                     # 工具模块
│   ├── clipboard.py           # 剪贴板工具
│   └── config.py              # 配置管理
│
└── assets/                    # 资源文件
```

---

## ⚙️ 配置说明

首次运行后会在项目目录生成 `config.json`，可修改以下配置：

```json
{
  "tesseract_path": "D:\\develop\\python.project\\tesseract.exe",
  "source_lang": "en",
  "target_lang": "zh-CN",
  "overlay_bg_color": "#FFFFFF",
  "overlay_text_color": "#000000",
  "overlay_padding": 2
}
```

| 配置项 | 说明 |
|--------|------|
| `tesseract_path` | Tesseract 可执行文件路径 |
| `source_lang` | 源语言代码（默认 en） |
| `target_lang` | 目标语言代码（默认 zh-CN） |
| `overlay_bg_color` | 覆盖翻译的背景色 |
| `overlay_text_color` | 覆盖翻译的文字颜色 |
| `overlay_padding` | 文字内边距（像素） |

---

## 🛠️ 技术栈

| 组件 | 技术 |
|------|------|
| 编程语言 | Python 3.11 |
| GUI 框架 | PyQt6 6.12.1 |
| OCR 引擎 | Tesseract v5.5.3 (pytesseract) |
| 翻译引擎 | MyMemory API (deep-translator) |
| 图像处理 | Pillow 13.0.0 |

---

## ❓ 常见问题

**Q: 提示找不到 Tesseract？**  
A: 请检查 `config.json` 中的 `tesseract_path` 是否正确。

**Q: 翻译失败？**  
A: MyMemory API 免费额度较大（每天 5000 字符），一般够用。如遇限流稍等片刻重试。

**Q: OCR 识别不准确？**  
A: 建议使用清晰的截图，避免模糊、反光或手写文字。

**Q: 程序卡住或崩溃？**  
A: 查看 `app.log` 日志文件获取详细错误信息。

---

## 📝 更新日志

### v1.0.0 (2026-12-18)
- 初始版本发布
- 支持 OCR 识别 + 翻译
- 支持原图覆盖翻译显示
- 支持文本对照显示（中英对照 / 纯翻译 / 原文）
- 支持剪贴板粘贴 / 文件打开 / 拖放输入
- 后台线程翻译，不卡 UI
- 完善的错误处理和日志系统
- 使用 MyMemory 免费翻译 API（无需密钥）
