"""DeepSeek API 客户端封装"""
import os
import json
from typing import List, Dict, Optional, Generator
from openai import OpenAI
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

class DeepSeekClient:
    """DeepSeek API 客户端"""
    
    def __init__(self):
        self.api_key = os.getenv("DEEPSEEK_API_KEY")
        self.base_url = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
        self.model = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
        self.temperature = float(os.getenv("DEEPSEEK_TEMPERATURE", "0.7"))
        self.max_tokens = int(os.getenv("DEEPSEEK_MAX_TOKENS", "4096"))
        
        if not self.api_key or self.api_key == "your_deepseek_api_key_here":
            raise ValueError("请配置 DEEPSEEK_API_KEY 环境变量")
        
        # 初始化OpenAI客户端（DeepSeek使用OpenAI兼容API）
        self.client = OpenAI(
            api_key=self.api_key,
            base_url=self.base_url
        )
    
    def chat(
        self,
        messages: List[Dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        stream: bool = False
    ) -> str:
        """
        调用DeepSeek聊天接口
        
        Args:
            messages: 消息列表 [{"role": "user", "content": "..."}]
            temperature: 温度参数（控制随机性）
            max_tokens: 最大token数
            stream: 是否流式返回
        
        Returns:
            模型回复内容
        """
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature or self.temperature,
                max_tokens=max_tokens or self.max_tokens,
                stream=stream
            )
            
            if stream:
                # 流式返回
                return self._handle_stream_response(response)
            else:
                # 普通返回
                return response.choices[0].message.content
        
        except Exception as e:
            raise Exception(f"DeepSeek API调用失败: {str(e)}")
    
    def chat_json(
        self,
        messages: List[Dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None
    ) -> Dict:
        """
        调用DeepSeek并解析JSON响应
        
        Args:
            messages: 消息列表
            temperature: 温度参数
            max_tokens: 最大token数
        
        Returns:
            解析后的JSON对象
        """
        content = self.chat(messages, temperature, max_tokens)
        
        # 尝试解析JSON
        try:
            # 清理可能的markdown代码块标记
            content = content.strip()
            if content.startswith("```json"):
                content = content[7:]
            if content.startswith("```"):
                content = content[3:]
            if content.endswith("```"):
                content = content[:-3]
            content = content.strip()
            
            return json.loads(content)
        except json.JSONDecodeError:
            # 如果解析失败，返回原始文本
            return {"raw_content": content}
    
    def _handle_stream_response(self, response) -> str:
        """处理流式响应"""
        full_content = ""
        for chunk in response:
            if chunk.choices[0].delta.content:
                full_content += chunk.choices[0].delta.content
        return full_content
    
    def test_connection(self) -> bool:
        """测试API连接"""
        try:
            messages = [{"role": "user", "content": "你好"}]
            response = self.chat(messages, max_tokens=10)
            return bool(response)
        except Exception as e:
            print(f"API连接测试失败: {e}")
            return False


# 全局客户端实例
_deepseek_client: Optional[DeepSeekClient] = None

def get_deepseek_client() -> DeepSeekClient:
    """获取DeepSeek客户端单例"""
    global _deepseek_client
    if _deepseek_client is None:
        _deepseek_client = DeepSeekClient()
    return _deepseek_client
