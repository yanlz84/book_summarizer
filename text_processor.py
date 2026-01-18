"""
文本预处理和分块处理器
"""
import re
from typing import List, Dict, Any
import logging

class TextProcessor:
    """文本处理器"""
    
    def __init__(self, chunk_size: int = 8000, chunk_overlap: int = 500):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        
        # 中文章节标题模式
        self.chapter_patterns = [
            r'^第[一二三四五六七八九十百千]+[章卷].*',  # 第X章
            r'^第[0-9]+[章卷].*',  # 第1章
            r'^[0-9]+\s*[.、]\s*',  # 1. 2.
            r'^Chapter\s+[0-9]+.*',  # Chapter 1
            r'^CHAPTER\s+[0-9]+.*',  # CHAPTER 1
        ]
        
        # 编译正则表达式
        self.chapter_regex = re.compile('|'.join(self.chapter_patterns), re.MULTILINE)
        
        # 设置日志
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)
    
    def preprocess(self, text: str) -> str:
        """文本预处理"""
        text = re.sub(r'\r\n', '\n', text)  # 统一换行符
        text = re.sub(r'\n{3,}', '\n\n', text)  # 移除多余空行
        text = re.sub(r'[ \t]+', ' ', text)  # 合并空格
        
        return text.strip()
    
    def detect_chapters(self, text: str) -> List[Dict[str, Any]]:
        """检测章节"""
        chapters = []
        lines = text.split('\n')
        current_chapter = {"title": "前言", "start": 0, "content": []}
        
        for i, line in enumerate(lines):
            # 检测是否为章节标题
            if self.chapter_regex.match(line.strip()):
                # 保存上一个章节
                if current_chapter["content"]:
                    current_chapter["end"] = i
                    current_chapter["content"] = '\n'.join(current_chapter["content"])
                    chapters.append(current_chapter)
                
                # 开始新章节
                current_chapter = {
                    "title": line.strip(),
                    "start": i,
                    "content": []
                }
            else:
                current_chapter["content"].append(line)
        
        # 保存最后一个章节
        if current_chapter["content"]:
            current_chapter["end"] = len(lines)
            current_chapter["content"] = '\n'.join(current_chapter["content"])
            chapters.append(current_chapter)
        
        self.logger.info(f"检测到 {len(chapters)} 个章节")
        return chapters
    
    def split_into_chunks(self, text: str) -> List[str]:
        """将长文本分块"""
        if len(text) <= self.chunk_size:
            return [text] if text.strip() else []
        
        chunks = []
        start = 0
        
        while start < len(text):
            end = start + self.chunk_size
            
            # 尝试在句子边界分割
            if end < len(text):
                # 查找最后一个句号
                last_period = text.rfind('。', start, end)
                if last_period > start + self.chunk_size // 2:
                    end = last_period + 1
                else:
                    # 查找最后一个换行符
                    last_newline = text.rfind('\n', start, end)
                    if last_newline > start + self.chunk_size // 2:
                        end = last_newline + 1
            
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            
            # 移动起始位置（考虑重叠）
            start = end - self.chunk_overlap
        
        self.logger.info(f"将文本分割为 {len(chunks)} 个块")
        return chunks
    
    def split_chapter_into_chunks(self, chapter_text: str) -> List[str]:
        """将章节文本分块"""
        return self.split_into_chunks(chapter_text)
    
    def estimate_tokens(self, text: str) -> int:
        """估算token数量"""
        return len(text) // 2

text_processor = TextProcessor()
