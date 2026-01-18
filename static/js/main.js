// 全局变量
let currentTaskId = null;
let eventSource = null;

// 页面加载完成后执行
document.addEventListener('DOMContentLoaded', function() {
    checkOllamaStatus();
    initUploadHandlers();
});

// 检查Ollama服务状态
async function checkOllamaStatus() {
    try {
        const response = await fetch('/health');
        const data = await response.json();
        
        const statusDot = document.getElementById('statusDot');
        const statusText = document.getElementById('statusText');
        
        if (data.ollama && data.ollama.status === 'success') {
            statusDot.classList.add('connected');
            if (data.ollama.available) {
                statusText.textContent = '✓ Ollama服务已连接';
            } else {
                statusText.textContent = '⚠ 模型未安装';
                alert('请安装模型：ollama pull qwen2.5:3b');
            }
        } else {
            statusDot.classList.add('error');
            statusText.textContent = '✗ Ollama服务未连接';
            alert('请确保Ollama服务已启动：ollama serve');
        }
    } catch (error) {
        console.error('检查状态失败:', error);
        document.getElementById('statusText').textContent = '✗ 无法连接到服务器';
    }
}

// 初始化上传处理
function initUploadHandlers() {
    const uploadBox = document.getElementById('uploadBox');
    const fileInput = document.getElementById('fileInput');
    
    // 点击上传
    uploadBox.addEventListener('click', () => fileInput.click());
    
    // 文件选择
    fileInput.addEventListener('change', handleFileSelect);
    
    // 拖拽上传
    uploadBox.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadBox.style.borderColor = '#764ba2';
    });
    
    uploadBox.addEventListener('dragleave', (e) => {
        e.preventDefault();
        uploadBox.style.borderColor = '#667eea';
    });
    
    uploadBox.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadBox.style.borderColor = '#667eea';
        const files = e.dataTransfer.files;
        if (files.length > 0) {
            uploadFile(files[0]);
        }
    });
}

// 处理文件选择
function handleFileSelect(event) {
    const file = event.target.files[0];
    if (file) {
        uploadFile(file);
    }
}

// 上传文件
async function uploadFile(file) {
    // 验证文件
    if (!file.name.endsWith('.txt')) {
        alert('请上传 .txt 格式的文件');
        return;
    }
    
    if (file.size > 100 * 1024 * 1024) {
        alert('文件大小不能超过100MB');
        return;
    }
    
    // 显示处理状态
    showProcessingUI(file.name);
    
    // 创建FormData
    const formData = new FormData();
    formData.append('file', file);
    
    try {
        // 上传文件
        const response = await fetch('/upload', {
            method: 'POST',
            body: formData
        });
        
        const data = await response.json();
        
        if (data.error) {
            throw new Error(data.error);
        }
        
        // 开始流式监听
        currentTaskId = data.task_id;
        startStreaming(data.task_id);
        
    } catch (error) {
        alert('上传失败：' + error.message);
        resetUI();
    }
}

// 显示处理中界面
function showProcessingUI(filename) {
    document.getElementById('uploadSection').classList.add('hidden');
    document.getElementById('processingSection').classList.remove('hidden');
    document.getElementById('statusMessage').textContent = `正在处理：${filename}`;
    
    // 清空日志和章节
    document.getElementById('logsContainer').innerHTML = '<div class="log-entry log-info">等待开始...</div>';
    document.getElementById('chaptersContainer').innerHTML = '<div class="chapter-item"><p class="chapter-waiting">章节摘要将在生成后显示...</p></div>';
}

// 开始流式监听
function startStreaming(taskId) {
    // 关闭之前的连接
    if (eventSource) {
        eventSource.close();
    }
    
    // 创建 SSE 连接
    eventSource = new EventSource(`/stream/${taskId}`);
    
    // 处理日志
    eventSource.addEventListener('log', function(e) {
        const log = JSON.parse(e.data);
        addLogEntry(log);
    });
    
    // 处理进度
    eventSource.addEventListener('progress', function(e) {
        const data = JSON.parse(e.data);
        updateProgress(data);
        updateChaptersPreview(data.latest_chapter);
    });
    
    // 处理完成
    eventSource.addEventListener('completed', function(e) {
        const data = JSON.parse(e.data);
        showCompletedResult(data);
        eventSource.close();
    });
    
    // 处理错误
    eventSource.addEventListener('error', function(e) {
        const data = JSON.parse(e.data);
        alert('处理失败：' + data.message);
        resetUI();
        eventSource.close();
    });
    
    // 连接错误
    eventSource.onerror = function() {
        console.error('SSE连接错误');
    };
}

// 添加日志条目
function addLogEntry(log) {
    const logsContainer = document.getElementById('logsContainer');
    
    const logEntry = document.createElement('div');
    logEntry.className = `log-entry log-${log.level}`;
    logEntry.innerHTML = `
        <span class="log-time">[${log.time}]</span>
        <span class="log-message">${escapeHtml(log.message)}</span>
    `;
    
    logsContainer.appendChild(logEntry);
    
    // 滚动到底部
    logsContainer.scrollTop = logsContainer.scrollHeight;
}

// 更新进度
function updateProgress(data) {
    document.getElementById('statusMessage').textContent = data.message;
    
    if (data.total_chapters > 0) {
        const percent = Math.round((data.processed_chapters / data.total_chapters) * 100);
        document.getElementById('progressFill').style.width = percent + '%';
        document.getElementById('progressText').textContent = `${data.processed_chapters}/${data.total_chapters} 章`;
    }
}

// 更新章节预览
function updateChaptersPreview(chapter) {
    if (!chapter) return;
    
    const chaptersContainer = document.getElementById('chaptersContainer');
    
    // 如果是第一个，清空等待消息
    if (chaptersContainer.querySelector('.chapter-waiting')) {
        chaptersContainer.innerHTML = '';
    }
    
    // 检查是否已存在
    let existingItem = document.getElementById(`chapter-${chapter.index}`);
    
    if (existingItem) {
        // 更新现有项
        existingItem.classList.add('completed');
        existingItem.querySelector('.chapter-summary').textContent = chapter.summary.substring(0, 200) + '...';
        existingItem.querySelector('.status-icon').textContent = '✅';
    } else {
        // 创建新项
        const chapterItem = document.createElement('div');
        chapterItem.id = `chapter-${chapter.index}`;
        chapterItem.className = 'chapter-item completed';
        chapterItem.innerHTML = `
            <div class="chapter-title">
                <span class="status-icon">⏳</span>
                <span>第 ${chapter.index} 章 - ${escapeHtml(chapter.title)}</span>
            </div>
            <div class="chapter-summary">${escapeHtml(chapter.summary)}</div>
        `;
        
        chaptersContainer.appendChild(chapterItem);
        
        // 动画效果
        chapterItem.style.opacity = '0';
        chapterItem.style.transform = 'translateY(-10px)';
        setTimeout(() => {
            chapterItem.style.transition = 'all 0.3s ease';
            chapterItem.style.opacity = '1';
            chapterItem.style.transform = 'translateY(0)';
        }, 50);
        
        // 滚动到新章节
        chapterItem.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }
}

// 显示完成结果
function showCompletedResult(data) {
    document.getElementById('processingSection').classList.add('hidden');
    document.getElementById('resultSection').classList.remove('hidden');
    
    document.getElementById('spinner').classList.add('hidden');
    document.getElementById('statusTitle').textContent = '✅ 处理完成！';
    
    document.getElementById('resultInfo').textContent = 
        `共处理 ${data.chapters.length} 个章节，生成摘要文件：${data.result.filename}`;
    
    // 显示全书摘要
    document.getElementById('bookSummaryContent').textContent = data.book_summary;
    
    // 显示所有章节
    const chaptersList = document.getElementById('allChaptersList');
    chaptersList.innerHTML = '';
    
    data.chapters.forEach(chapter => {
        const chapterItem = document.createElement('div');
        chapterItem.className = 'chapter-result-item';
        chapterItem.innerHTML = `
            <h4>📑 第 ${chapter.index} 章 - ${escapeHtml(chapter.title)}</h4>
            <p>${escapeHtml(chapter.summary)}</p>
        `;
        chaptersList.appendChild(chapterItem);
    });
    
    // 设置下载按钮
    document.getElementById('downloadBtn').onclick = () => {
        window.location.href = data.result.download_url;
    };
}

// 重置UI
function resetUI() {
    document.getElementById('uploadSection').classList.remove('hidden');
    document.getElementById('processingSection').classList.add('hidden');
    document.getElementById('resultSection').classList.add('hidden');
    
    document.getElementById('progressFill').style.width = '0%';
    document.getElementById('progressText').textContent = '0%';
    document.getElementById('spinner').classList.remove('hidden');
    
    currentTaskId = null;
    
    if (eventSource) {
        eventSource.close();
        eventSource = null;
    }
}

// HTML转义
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}
