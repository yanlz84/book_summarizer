# 📚 AI 书籍摘要生成器

基于 Python + Ollama (Qwen3:4b) 的本地书籍摘要生成器

## ✨ 功能特性

- 📖 **全书摘要**：生成完整的书籍概要
- 📑 **章节摘要**：为每个章节生成详细摘要
- 🎯 **中文优化**：专为中文书籍优化
- 💾 **本地运行**：保护隐私，无需联网
- 📄 **Markdown导出**：方便保存和分享

## 🚀 快速开始

### 1. 安装 Ollama

```bash
# Windows: 下载安装包 https://ollama.com
# Linux/Mac:
curl -fsSL https://ollama.com/install.sh | sh
```

### 2. 安装模型

```bash
# 启动Ollama服务
ollama serve

# 拉取Qwen3:4b模型（新终端）
ollama pull qwen3:4b
```

### 3. 配置项目

```bash
# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
.\venv\Scripts\activate   # Windows

# 安装依赖
pip install -r requirements.txt
```

### 4. 启动应用

```bash
# Windows
start.bat

# Linux/Mac
chmod +x start.sh
./start.sh
```

### 5. 使用

1. 打开浏览器访问：http://localhost:5000
2. 上传 .txt 格式的书籍文件
3. 等待AI处理完成
4. 下载Markdown格式的摘要

## 📁 项目结构

```
book_summarizer/
├── app.py              # Flask主应用
├── config.py           # 配置文件
├── ollama_client.py    # Ollama API客户端
├── text_processor.py   # 文本处理模块
├── summary_generator.py # 摘要生成模块
├── export_manager.py   # 导出管理模块
├── static/             # 前端资源
│   ├── css/style.css
│   └── js/main.js
├── templates/          # HTML模板
│   └── index.html
├── uploads/           # 上传文件
├── outputs/           # 生成摘要
└── requirements.txt   # 依赖包
```

## ⚙️ 配置说明

在 `config.py` 中可以修改：

```python
# 模型配置
OLLAMA_MODEL = 'qwen3:4b'  # 使用其他模型

# 文本处理
CHUNK_SIZE = 8000          # 分块大小
CHUNK_OVERLAP = 500        # 重叠大小

# 摘要长度
CHAPTER_SUMMARY_LENGTH = 300
BOOK_SUMMARY_LENGTH = 800
```

## 🐛 常见问题

### 1. Ollama连接失败
```bash
# 确保Ollama服务正在运行
ollama serve

# 检查端口
netstat -an | findstr 11434
```

### 2. 模型不存在
```bash
# 重新拉取模型
ollama pull qwen3:4b
```

### 3. 内存不足
- 关闭其他程序
- 使用更小的模型：`ollama pull qwen3:1.5b`

### 4. 生成质量差
- 调整 `temperature` 参数
- 增加 `CHUNK_SIZE`
- 清理书籍格式

## 📝 技术栈

- **后端**：Flask + Python
- **AI**：Ollama + Qwen3:4b
- **前端**：HTML/CSS/JavaScript
- **部署**：本地运行

## 📄 许可证

MIT License

## 🤝 贡献

欢迎提交Issue和Pull Request！

---

*Happy Reading! 📚*
