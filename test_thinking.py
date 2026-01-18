"""
测试深度思考是否关闭
"""
import requests
import json

def test_thinking():
    url = "http://localhost:11434/api/generate"
    
    payload = {
        "model": "qwen3:4b",
        "prompt": "请用一句话概括《西游记》的主要内容。直接回答，不要有任何推理过程或思考步骤。",
        "stream": False,
        "options": {
            "temperature": 0.3,
            "num_predict": 200,
            "think": False
        }
    }
    
    print("测试深度思考是否关闭...")
    print("-" * 50)
    
    try:
        response = requests.post(url, json=payload, timeout=60)
        lines = response.text.strip().split('\n')
        result = json.loads(lines[0])
        
        response_text = result.get("response", "")
        thinking = result.get("thinking", "")
        
        print("模型回复:")
        print(response_text)
        print("-" * 50)
        
        if thinking:
            print("失败：模型仍返回thinking字段")
            print(f"Thinking内容长度: {len(thinking)} 字符")
        else:
            print("成功：thinking字段为空")
            
    except Exception as e:
        print(f"测试失败: {e}")

if __name__ == "__main__":
    test_thinking()
