"""
Ollama大模型调用接口
提供稳定的大模型调用服务
"""

import requests
import json
import time
from typing import Dict, Optional, Any
from pydantic import BaseModel
import sys

sys.path.insert(0, '/home/fengchen/projects/agent')

from config.settings import settings


class LLMResponse(BaseModel):
    """大模型响应"""
    success: bool
    content: str = ""
    error_message: Optional[str] = None
    latency: float = 0.0
    model: str = ""
    tokens_used: int = 0


class OllamaClient:
    """Ollama客户端"""
    
    def __init__(
        self,
        base_url: str = None,
        model: str = None,
        timeout: int = 60
    ):
        """
        初始化Ollama客户端
        
        Args:
            base_url: Ollama服务地址
            model: 模型名称
            timeout: 请求超时时间
        """
        self.base_url = base_url or settings.llm.base_url
        self.model = model or settings.llm.model
        self.timeout = timeout
        self.session = requests.Session()
        
        # 重试配置
        self.max_retries = 3
        self.retry_delay = 1.0
    
    def is_available(self) -> bool:
        """检查Ollama服务是否可用"""
        try:
            response = self.session.get(
                f"{self.base_url}/api/tags",
                timeout=5
            )
            return response.status_code == 200
        except Exception:
            return False
    
    def list_models(self) -> list:
        """列出可用模型"""
        try:
            response = self.session.get(
                f"{self.base_url}/api/tags",
                timeout=10
            )
            if response.status_code == 200:
                data = response.json()
                return [model['name'] for model in data.get('models', [])]
        except Exception:
            pass
        return []
    
    def generate(
        self,
        prompt: str,
        system: Optional[str] = None,
        temperature: float = None,
        max_tokens: int = None,
        stream: bool = False
    ) -> LLMResponse:
        """
        生成文本
        
        Args:
            prompt: 输入提示
            system: 系统提示
            temperature: 温度参数
            max_tokens: 最大token数
            stream: 是否流式输出
            
        Returns:
            LLMResponse: 模型响应
        """
        start_time = time.time()
        
        temperature = temperature or settings.llm.temperature
        max_tokens = max_tokens or settings.llm.max_tokens
        
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": stream,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens
            }
        }
        
        if system:
            payload["system"] = system
        
        # 重试机制
        for attempt in range(self.max_retries):
            try:
                response = self.session.post(
                    f"{self.base_url}/api/generate",
                    json=payload,
                    timeout=self.timeout
                )
                
                response.raise_for_status()
                
                if stream:
                    # 处理流式响应
                    full_content = ""
                    for line in response.iter_lines():
                        if line:
                            data = json.loads(line)
                            if 'response' in data:
                                full_content += data['response']
                            if data.get('done', False):
                                break
                    
                    return LLMResponse(
                        success=True,
                        content=full_content,
                        latency=time.time() - start_time,
                        model=self.model
                    )
                else:
                    # 处理非流式响应
                    data = response.json()
                    
                    return LLMResponse(
                        success=True,
                        content=data.get('response', ''),
                        latency=time.time() - start_time,
                        model=self.model,
                        tokens_used=data.get('eval_count', 0) + data.get('prompt_eval_count', 0)
                    )
            
            except requests.exceptions.Timeout:
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay * (attempt + 1))
                    continue
                return LLMResponse(
                    success=False,
                    error_message="请求超时",
                    latency=time.time() - start_time
                )
            
            except requests.exceptions.RequestException as e:
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay * (attempt + 1))
                    continue
                return LLMResponse(
                    success=False,
                    error_message=f"请求失败: {str(e)}",
                    latency=time.time() - start_time
                )
            
            except Exception as e:
                return LLMResponse(
                    success=False,
                    error_message=f"未知错误: {str(e)}",
                    latency=time.time() - start_time
                )
        
        return LLMResponse(
            success=False,
            error_message="超过最大重试次数",
            latency=time.time() - start_time
        )
    
    def chat(
        self,
        messages: list,
        temperature: float = None,
        max_tokens: int = None
    ) -> LLMResponse:
        """
        对话模式
        
        Args:
            messages: 消息列表
            temperature: 温度参数
            max_tokens: 最大token数
            
        Returns:
            LLMResponse: 模型响应
        """
        start_time = time.time()
        
        temperature = temperature or settings.llm.temperature
        max_tokens = max_tokens or settings.llm.max_tokens
        
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens
            }
        }
        
        for attempt in range(self.max_retries):
            try:
                response = self.session.post(
                    f"{self.base_url}/api/chat",
                    json=payload,
                    timeout=self.timeout
                )
                
                response.raise_for_status()
                
                data = response.json()
                
                return LLMResponse(
                    success=True,
                    content=data.get('message', {}).get('content', ''),
                    latency=time.time() - start_time,
                    model=self.model
                )
            
            except Exception as e:
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay * (attempt + 1))
                    continue
                return LLMResponse(
                    success=False,
                    error_message=f"对话失败: {str(e)}",
                    latency=time.time() - start_time
                )
        
        return LLMResponse(
            success=False,
            error_message="超过最大重试次数",
            latency=time.time() - start_time
        )


def test_ollama_client():
    """测试Ollama客户端"""
    client = OllamaClient()
    
    print("="*60)
    print("Ollama客户端测试")
    print("="*60)
    
    # 测试服务可用性
    print("\n[测试1] 检查服务可用性...")
    if client.is_available():
        print("✅ Ollama服务可用")
    else:
        print("❌ Ollama服务不可用，请确保服务已启动")
        return
    
    # 测试模型列表
    print("\n[测试2] 获取可用模型...")
    models = client.list_models()
    if models:
        print(f"✅ 可用模型: {models}")
    else:
        print("❌ 无法获取模型列表")
    
    # 测试文本生成
    print("\n[测试3] 测试文本生成...")
    response = client.generate(
        prompt="你好，请用一句话介绍你自己。",
        temperature=0.7,
        max_tokens=100
    )
    
    if response.success:
        print(f"✅ 生成成功")
        print(f"   内容: {response.content[:100]}...")
        print(f"   延迟: {response.latency:.2f}秒")
        print(f"   Token数: {response.tokens_used}")
    else:
        print(f"❌ 生成失败: {response.error_message}")


if __name__ == "__main__":
    test_ollama_client()
