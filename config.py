import os

class Config:
    """项目配置"""

    # Flask配置
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-key-book-summarizer'
    MAX_CONTENT_LENGTH = 100 * 1024 * 1024  # 最大上传100MB

    # 上传配置
    UPLOAD_FOLDER = 'uploads'
    OUTPUT_FOLDER = 'outputs'
    ALLOWED_EXTENSIONS = {'txt'}

    # Ollama配置
    OLLAMA_BASE_URL = 'http://localhost:11434'
    OLLAMA_MODEL = 'qwen2.5:3b'

    # 文本处理配置
    CHUNK_SIZE = 8000  # 分块大小（字符数）
    CHUNK_OVERLAP = 500  # 重叠大小
    MAX_TOKENS = 4000  # 最大生成tokens

    # 摘要配置
    CHAPTER_SUMMARY_LENGTH = 300  # 章节摘要字数
    BOOK_SUMMARY_LENGTH = 8000  # 全书摘要字数

    @staticmethod
    def init_app(app):
        """初始化应用"""
        # 确保目录存在
        os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)
        os.makedirs(Config.OUTPUT_FOLDER, exist_ok=True)
        os.makedirs('models', exist_ok=True)
        os.makedirs('logs', exist_ok=True)
