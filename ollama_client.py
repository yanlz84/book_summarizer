"""
Ollama API 客户端封装
"""
import requests
import json
import time
from typing import Iterator, Dict, Any, Optional

class OllamaClient:
    """Ollama API 客户端"""
    
    def __init__(self, base_url: str = "http://localhost:11434", model: str = "qwen2.5:3b"):
        self.base_url = base_url
        self.model = model
        self.api_url = f"{base_url}/api/generate"
        self.chat_url = f"{base_url}/api/chat"
    
    def generate(self, prompt: str, system_prompt: Optional[str] = None, 
                 temperature: float = 0.7, max_tokens: int = 4000) -> str:
        """生成文本"""
        messages = []
        
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        
        messages.append({"role": "user", "content": prompt})
        
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens
            }
        }
        
        try:
            response = requests.post(self.chat_url, json=payload, timeout=120)
            response.raise_for_status()
            
            result = response.json()
            return result.get("message", {}).get("content", "").strip()
        
        except requests.exceptions.RequestException as e:
            print(f"API请求错误: {e}")
            return f"生成失败: {str(e)}"
    
    def generate_stream(self, prompt: str, system_prompt: Optional[str] = None,
                        temperature: float = 0.7) -> Iterator[str]:
        """流式生成文本"""
        messages = []
        
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        
        messages.append({"role": "user", "content": prompt})
        
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": True,
            "options": {
                "temperature": temperature
            }
        }
        
        try:
            response = requests.post(self.chat_url, json=payload, stream=True, timeout=120)
            response.raise_for_status()
            
            for line in response.iter_lines():
                if line:
                    data = json.loads(line)
                    if "message" in data and "content" in data["message"]:
                        yield data["message"]["content"]
        
        except Exception as e:
            yield f"生成失败: {str(e)}"
    
    def chat(self, messages: list, temperature: float = 0.7) -> str:
        """聊天模式"""
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": temperature
            }
        }
        
        try:
            response = requests.post(self.chat_url, json=payload, timeout=120)
            response.raise_for_status()
            
            result = response.json()
            return result.get("message", {}).get("content", "").strip()
        
        except Exception as e:
            return f"聊天失败: {str(e)}"
    
    def test_connection(self) -> Dict[str, Any]:
        """测试连接"""
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=10)
            if response.status_code == 200:
                models = response.json().get("models", [])
                model_names = [m["name"] for m in models]
                return {
                    "status": "success",
                    "available": self.model in model_names,
                    "models": model_names
                }
            else:
                return {"status": "error", "message": "无法连接到Ollama服务"}
        except Exception as e:
            return {"status": "error", "message": str(e)}

ollama_client = OllamaClient()
