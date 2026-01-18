"""
摘要生成器
"""
from typing import Dict, List, Any
from ollama_client import OllamaClient
from text_processor import TextProcessor
import logging

class SummaryGenerator:
    """摘要生成器"""
    
    def __init__(self, ollama_client: OllamaClient, text_processor: TextProcessor):
        self.client = ollama_client
        self.processor = text_processor
        self.logger = logging.getLogger(__name__)
        
        # 系统提示词
        self.chapter_system_prompt = """你是一个专业的书籍摘要助手。请为用户提供准确、简洁的书籍摘要。

要求：
1. 用中文回复
2. 摘要要包含主要情节、关键人物、重要细节
3. 语言要清晰流畅
4. 不要添加虚构内容
5. 不要显示推理过程，直接给出答案
        
请直接生成摘要，不要有任何思考过程或推理步骤。"""
        
        self.book_system_prompt = """你是一个专业的书籍分析助手。请整合各章节摘要，生成完整的全书分析。

要求：
1. 用中文回复
2. 分析书籍的主题、情节发展、人物关系
3. 提供作者的写作意图和核心思想
4. 语言要专业且易于理解
5. 不要显示推理过程，直接给出答案
        
请直接生成分析，不要有任何思考过程或推理步骤。"""
        
        self.qa_system_prompt = """你是一个专业的阅读助手。请根据书籍内容回答用户的问题。

要求：
1. 用中文回复
2. 基于书籍内容回答，不要虚构
3. 如果信息不在书中，诚实地说明
4. 回答要详细且有条理
5. 不要显示推理过程，直接给出答案
        
请直接回答问题，不要有任何思考过程或推理步骤。"""
    
    def generate_chapter_summary(self, chapter_info: Dict[str, Any]) -> Dict[str, Any]:
        """生成单个章节的摘要"""
        title = chapter_info.get("title", "未知章节")
        content = chapter_info.get("content", "")
        
        if not content.strip():
            return {"title": title, "summary": "（空章节）"}
        
        # 如果内容太长，分块处理
        chunks = self.processor.split_chapter_into_chunks(content)
        
        if len(chunks) == 1:
            # 内容较短，直接生成摘要
            prompt = self._create_chapter_prompt(title, content)
            summary = self.client.generate(prompt, self.chapter_system_prompt)
        else:
            # 内容较长，先分段摘要，再整合
            chunk_summaries = []
            for i, chunk in enumerate(chunks):
                chunk_prompt = f"""
请为以下文本片段生成简短摘要（100-150字）：

{chunk}

这是第{i+1}/{len(chunks)}个片段，请只针对这个片段生成摘要。
"""
                chunk_summary = self.client.generate(chunk_prompt, self.chapter_system_prompt)
                chunk_summaries.append(chunk_summary)
            
            # 整合分段摘要
            combined_summaries = "\n\n".join(chunk_summaries)
            final_prompt = f"""
请将以下多个摘要片段整合成一个完整的章节摘要（200-300字）：

{combined_summaries}

章节标题：{title}

请用流畅的中文整合以上内容，形成一个完整的摘要。
"""
            summary = self.client.generate(final_prompt, self.chapter_system_prompt)
        
        return {"title": title, "summary": summary}
    
    def generate_chapter_summaries(self, chapters: List[Dict[str, Any]], 
                                   progress_callback=None) -> List[Dict[str, Any]]:
        """生成多个章节的摘要"""
        results = []
        total = len(chapters)
        
        for i, chapter in enumerate(chapters):
            self.logger.info(f"处理章节 {i+1}/{total}: {chapter.get('title', '未知')}")
            
            # 生成摘要
            summary_info = self.generate_chapter_summary(chapter)
            results.append(summary_info)
            
            # 回调进度
            if progress_callback:
                progress_callback(i + 1, total, f"已完成 {chapter.get('title', '章节')}")
        
        return results
    
    def generate_book_summary(self, chapter_summaries: List[Dict[str, Any]]) -> str:
        """生成全书摘要"""
        # 构建整合提示
        summaries_text = "\n\n".join([
            f"【{item['title']}】\n{item['summary']}"
            for item in chapter_summaries
        ])
        
        prompt = f"""
请基于以下各章节摘要，生成一本完整的全书摘要和分析（800-1200字）：

{summaries_text}

请从以下方面进行分析：
1. 故事整体概述和发展脉络
2. 主要人物及其关系
3. 核心主题和作者意图
4. 重要的情节转折和亮点

请用专业且易懂的中文撰写。
"""
        
        return self.client.generate(prompt, self.book_system_prompt)
    
    def generate_structured_summary(self, chapters: List[Dict[str, Any]]) -> Dict[str, Any]:
        """生成结构化摘要"""
        # 先生成章节摘要
        chapter_summaries = self.generate_chapter_summaries(chapters)
        
        # 生成全书摘要
        book_summary = self.generate_book_summary(chapter_summaries)
        
        return {
            "book_summary": book_summary,
            "chapters": chapter_summaries
        }
    
    def answer_question(self, question: str, context: str) -> str:
        """回答关于书籍的问题"""
        prompt = f"""
请根据以下书籍内容回答问题：

{context}

问题：{question}

请基于书籍内容给出准确的回答。
"""
        
        return self.client.generate(prompt, self.qa_system_prompt)
    
    def _create_chapter_prompt(self, title: str, content: str) -> str:
        """创建章节摘要提示词"""
        # 截取内容（保留开头和结尾）
        if len(content) > 6000:
            content = content[:3000] + "\n\n...[省略中间部分]...\n\n" + content[-3000:]
        
        return f"""
请为以下章节生成详细的摘要：

章节标题：{title}

章节内容：
{content}

请生成300字左右的摘要，包括：
1. 本章主要情节
2. 关键人物和事件
3. 重要细节和信息

请用中文回复。
"""

summary_generator = None

def get_summary_generator():
    """获取摘要生成器实例"""
    global summary_generator
    if summary_generator is None:
        from ollama_client import ollama_client
        from text_processor import text_processor
        summary_generator = SummaryGenerator(ollama_client, text_processor)
    return summary_generator
