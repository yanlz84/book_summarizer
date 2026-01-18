"""
书籍摘要生成器 - Flask Web应用
"""
import os
import uuid
import threading
import json
from datetime import datetime
from flask import Flask, render_template, request, jsonify, send_file, after_this_request, Response
from werkzeug.utils import secure_filename
from config import Config
from ollama_client import OllamaClient
from text_processor import TextProcessor
from summary_generator import get_summary_generator
from export_manager import export_manager

app = Flask(__name__)
app.config.from_object(Config)

Config.init_app(app)

tasks = {}
logs = {}

def log_message(task_id: str, message: str, level: str = "info"):
    """记录日志"""
    if task_id not in logs:
        logs[task_id] = []
    
    log_entry = {
        "time": datetime.now().strftime("%H:%M:%S"),
        "level": level,
        "message": message
    }
    logs[task_id].append(log_entry)
    
    # 同时更新任务消息
    if task_id in tasks:
        tasks[task_id]['message'] = message
        tasks[task_id]['logs'] = logs[task_id][-10:]  # 只保留最近10条日志

def allowed_file(filename):
    """检查文件扩展名"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in Config.ALLOWED_EXTENSIONS

def process_book_task(task_id: str, filepath: str, filename: str):
    """后台处理书籍"""
    try:
        tasks[task_id]['status'] = 'processing'
        tasks[task_id]['started_at'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        log_message(task_id, f"开始处理文件: {filename}")
        
        # 读取文件
        log_message(task_id, "正在读取文件...")
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        file_size = len(content)
        log_message(task_id, f"文件读取完成，大小: {file_size} 字符")
        
        # 预处理
        log_message(task_id, "正在预处理文本...")
        processor = TextProcessor()
        content = processor.preprocess(content)
        
        # 检测章节
        log_message(task_id, "正在分析章节结构...")
        chapters = processor.detect_chapters(content)
        
        if not chapters:
            log_message(task_id, "未检测到章节，将作为全书处理")
            chapters = [{"title": "全书", "content": content}]
        
        total_chapters = len(chapters)
        tasks[task_id]['total_chapters'] = total_chapters
        tasks[task_id]['chapters_processed'] = []
        tasks[task_id]['book_summary'] = ""
        
        log_message(task_id, f"检测到 {total_chapters} 个章节，开始生成摘要...")
        
        # 生成章节摘要
        generator = get_summary_generator()
        
        for i, chapter in enumerate(chapters, 1):
            chapter_title = chapter.get('title', f'第{i}章')
            log_message(task_id, f"正在生成第 {i}/{total_chapters} 章摘要：{chapter_title}")
            
            # 生成摘要
            summary = generator.generate_chapter_summary(chapter)
            
            # 记录已完成的章节
            chapter_result = {
                "index": i,
                "title": summary['title'],
                "summary": summary['summary'],
                "completed_at": datetime.now().strftime("%H:%M:%S")
            }
            
            if 'chapters_processed' not in tasks[task_id]:
                tasks[task_id]['chapters_processed'] = []
            
            tasks[task_id]['chapters_processed'].append(chapter_result)
            tasks[task_id]['processed_chapters'] = i
            
            log_message(task_id, f"第 {i} 章摘要生成完成", "success")
        
        # 生成全书摘要
        log_message(task_id, "正在整合全书摘要...")
        chapter_summaries = tasks[task_id]['chapters_processed']
        book_summary = generator.generate_book_summary(chapter_summaries)
        tasks[task_id]['book_summary'] = book_summary
        
        log_message(task_id, "全书摘要生成完成", "success")
        
        # 导出
        book_info = {
            'title': secure_filename(filename).replace('.txt', ''),
            'filename': filename,
            'filepath': filepath
        }
        
        log_message(task_id, "正在导出摘要...")
        summary_data = {
            'book_summary': book_summary,
            'chapters': chapter_summaries
        }
        export_result = export_manager.export_with_metadata(book_info, summary_data)
        
        tasks[task_id]['status'] = 'completed'
        tasks[task_id]['message'] = '处理完成！'
        tasks[task_id]['result'] = {
            'download_url': f"/download/{os.path.basename(export_result['filepath'])}",
            'preview': export_result['content'][:2000],
            'chapters_count': total_chapters,
            'filename': export_result['filename'],
            'completed_at': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        
        log_message(task_id, f"✅ 处理完成！共 {total_chapters} 个章节", "success")
        
    except Exception as e:
        tasks[task_id]['status'] = 'error'
        tasks[task_id]['message'] = f'处理失败：{str(e)}'
        tasks[task_id]['error'] = str(e)
        log_message(task_id, f"错误: {str(e)}", "error")

@app.route('/')
def index():
    """主页"""
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload():
    """上传文件"""
    if 'file' not in request.files:
        return jsonify({'error': '没有文件'}), 400
    
    file = request.files['file']
    
    if file.filename == '':
        return jsonify({'error': '没有选择文件'}), 400
    
    if file and allowed_file(file.filename):
        task_id = str(uuid.uuid4())
        
        filename = secure_filename(file.filename or 'unknown')
        filepath = os.path.join(Config.UPLOAD_FOLDER, f"{task_id}_{filename}")
        file.save(filepath)
        
        tasks[task_id] = {
            'status': 'pending',
            'message': '等待处理...',
            'filename': filename,
            'filepath': filepath,
            'started_at': None,
            'total_chapters': 0,
            'processed_chapters': 0,
            'chapters_processed': [],
            'logs': []
        }
        
        logs[task_id] = []
        
        thread = threading.Thread(target=process_book_task, 
                                 args=(task_id, filepath, filename))
        thread.start()
        
        return jsonify({
            'task_id': task_id,
            'message': '文件上传成功，开始处理...'
        })
    
    return jsonify({'error': '不支持的文件格式'}), 400

@app.route('/status/<task_id>')
def task_status(task_id):
    """获取任务状态"""
    if task_id not in tasks:
        return jsonify({'error': '任务不存在'}), 404
    
    task = tasks[task_id]
    response = {
        'status': task['status'],
        'message': task['message']
    }
    
    if task['status'] == 'processing':
        response['progress'] = {
            'total_chapters': task.get('total_chapters', 0),
            'processed_chapters': task.get('processed_chapters', 0),
            'started_at': task.get('started_at')
        }
        response['chapters'] = task.get('chapters_processed', [])
        response['logs'] = task.get('logs', [])
    elif task['status'] == 'completed':
        response['result'] = task.get('result')
        response['chapters'] = task.get('chapters_processed', [])
        response['book_summary'] = task.get('book_summary', '')
        response['logs'] = logs.get(task_id, [])
    elif task['status'] == 'error':
        response['error'] = task.get('error')
        response['logs'] = logs.get(task_id, [])
    
    return jsonify(response)

@app.route('/stream/<task_id>')
def stream_task(task_id):
    """SSE流式推送任务进度"""
    def generate():
        last_log_count = 0
        
        while True:
            if task_id not in tasks:
                yield f"event: error\ndata: 任务不存在\n\n"
                break
            
            task = tasks[task_id]
            current_logs = logs.get(task_id, [])
            new_logs = current_logs[last_log_count:]
            
            # 发送新日志
            for log in new_logs:
                log_data = json.dumps(log)
                yield f"event: log\ndata: {log_data}\n\n"
            
            last_log_count = len(current_logs)
            
            # 发送进度
            if task['status'] == 'processing':
                progress = {
                    'status': 'processing',
                    'message': task['message'],
                    'total_chapters': task.get('total_chapters', 0),
                    'processed_chapters': task.get('processed_chapters', 0),
                    'latest_chapter': task.get('chapters_processed', [])[-1] if task.get('chapters_processed') else None
                }
                yield f"event: progress\ndata: {json.dumps(progress)}\n\n"
            
            # 发送完成
            elif task['status'] == 'completed':
                result = {
                    'status': 'completed',
                    'message': '处理完成！',
                    'result': task.get('result'),
                    'chapters': task.get('chapters_processed', []),
                    'book_summary': task.get('book_summary', '')
                }
                yield f"event: completed\ndata: {json.dumps(result)}\n\n"
                break
            
            # 发送错误
            elif task['status'] == 'error':
                error = {
                    'status': 'error',
                    'message': task.get('message'),
                    'error': task.get('error')
                }
                yield f"event: error\ndata: {json.dumps(error)}\n\n"
                break
            
            import time
            time.sleep(1)
    
    return Response(generate(), mimetype='text/event-stream')

@app.route('/logs/<task_id>')
def get_logs(task_id):
    """获取任务日志"""
    if task_id not in logs:
        return jsonify({'error': '任务不存在'}), 404
    
    return jsonify({
        'logs': logs[task_id],
        'total': len(logs[task_id])
    })

@app.route('/download/<filename>')
def download_file(filename):
    """下载文件"""
    filepath = os.path.join(Config.OUTPUT_FOLDER, filename)
    
    if not os.path.exists(filepath):
        return jsonify({'error': '文件不存在'}), 404
    
    @after_this_request
    def remove_file(response):
        return response
    
    return send_file(filepath, as_attachment=True, download_name=filename)

@app.route('/health')
def health_check():
    """健康检查"""
    client = OllamaClient()
    ollama_status = client.test_connection()
    
    return jsonify({
        'status': 'ok',
        'ollama': ollama_status
    })

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5001)
