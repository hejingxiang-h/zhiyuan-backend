"""
DeepSeek API 客户端 - 简化版
直接使用 OpenAI 兼容格式调用 DeepSeek API
"""
import os
from openai import OpenAI
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()


class DeepSeekClient:
    """DeepSeek API 客户端"""
    
    def __init__(self):
        """初始化 DeepSeek 客户端"""
        api_key = os.getenv("DEEPSEEK_API_KEY")
        if not api_key:
            raise ValueError("未配置 DEEPSEEK_API_KEY 环境变量")
        
        base_url = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
        
        self.client = OpenAI(
            api_key=api_key,
            base_url=base_url
        )
    
    def chat_completion(
        self,
        messages: list,
        model: str = "deepseek-chat",
        temperature: float = 0.7,
        max_tokens: int = 4000
    ) -> dict:
        """
        调用 DeepSeek 聊天补全 API
        
        Args:
            messages: 消息列表 [{"role": "user", "content": "..."}]
            model: 模型名称（deepseek-chat 或 deepseek-reasoner）
            temperature: 温度参数（0-1）
            max_tokens: 最大 token 数
        
        Returns:
            API 响应字典
        """
        response = self.client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens
        )
        
        return {
            "choices": [
                {
                    "message": {
                        "content": response.choices[0].message.content
                    }
                }
            ],
            "usage": {
                "total_tokens": response.usage.total_tokens if response.usage else 0
            }
        }
    
    def test_connection(self) -> bool:
        """
        测试 API 连接
        
        Returns:
            连接是否成功
        """
        try:
            response = self.chat_completion(
                messages=[{"role": "user", "content": "你好"}],
                max_tokens=10
            )
            return bool(response and "choices" in response)
        except Exception as e:
            print(f"连接测试失败: {e}")
            return False


# 全局客户端实例
_client_instance = None


def get_deepseek_client() -> DeepSeekClient:
    """
    获取 DeepSeek 客户端单例
    
    Returns:
        DeepSeekClient 实例
    """
    global _client_instance
    if _client_instance is None:
        _client_instance = DeepSeekClient()
    return _client_instance
