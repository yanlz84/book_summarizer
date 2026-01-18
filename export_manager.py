"""
Markdown 导出管理器
"""
import os
from datetime import datetime
from typing import Dict, List, Any

class ExportManager:
    """导出管理器"""
    
    def __init__(self, output_folder: str = "outputs"):
        self.output_folder = output_folder
        os.makedirs(output_folder, exist_ok=True)
    
    def generate_markdown(self, book_info: Dict[str, Any], 
                          summary_data: Dict[str, Any]) -> str:
        """生成 Markdown 格式的摘要"""
        md = []
        
        # 头部信息
        md.append(f"# 《{book_info.get('title', '未知书籍')}》摘要\n")
        md.append(f"*生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*\n")
        
        if book_info.get('author'):
            md.append(f"*作者：{book_info['author']}*\n")
        
        md.append("---\n")
        
        # 全书摘要
        md.append("## 📖 全书概览\n")
        md.append(f"{summary_data.get('book_summary', '（暂无摘要）')}\n")
        md.append("\n---\n")
        
        # 章节摘要
        chapters = summary_data.get('chapters', [])
        if chapters:
            md.append("## 📑 章节摘要\n\n")
            
            for i, chapter in enumerate(chapters, 1):
                md.append(f"### 第{i}章 {chapter.get('title', '未知章节')}\n\n")
                md.append(f"**摘要：** {chapter.get('summary', '（暂无摘要）')}\n\n")
                md.append("---\n\n")
        
        # 脚注
        md.append("\n---\n")
        md.append("*本摘要由 AI 书籍摘要生成器生成*\n")
        
        return ''.join(md)
    
    def export_to_file(self, content: str, filename: str) -> str:
        """导出到文件"""
        # 确保文件名有正确的扩展名
        if not filename.endswith('.md'):
            filename += '.md'
        
        filepath = os.path.join(self.output_folder, filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        
        return filepath
    
    def export_with_metadata(self, book_info: Dict[str, Any], 
                            summary_data: Dict[str, Any]) -> Dict[str, str]:
        """导出并返回文件信息"""
        # 生成文件名
        safe_title = ''.join(c for c in book_info.get('title', 'book') 
                           if c.isalnum() or c in (' ', '-', '_')).strip()
        safe_title = safe_title.replace(' ', '_')
        filename = f"{safe_title}_摘要_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
        
        # 生成内容
        content = self.generate_markdown(book_info, summary_data)
        
        # 保存文件
        filepath = self.export_to_file(content, filename)
        
        return {
            "filepath": filepath,
            "filename": filename,
            "content": content
        }

export_manager = ExportManager()
