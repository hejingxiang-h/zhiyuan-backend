"""志愿填报方案生成服务"""
import json
import re
from typing import Dict, List, Any, Optional
from app.core.deepseek import get_deepseek_client
from app.core.prompts import build_messages_for_scheme_generation, build_validation_prompt


class SchemeGenerationService:
    """方案生成服务"""
    
    def __init__(self):
        self.deepseek = get_deepseek_client()
    
    async def generate_schemes(self, user_profile: Dict[str, Any]) -> Dict[str, Any]:
        """
        生成志愿填报方案
        
        Args:
            user_profile: 用户档案信息
                - score: 分数
                - rank: 排名
                - province: 省份
                - subject_type: 选科组合
                - preferred_regions: 偏好地区（可选）
                - preferred_uni_types: 偏好院校类型（可选）
                - preferred_majors: 偏好专业（可选）
        
        Returns:
            生成的方案数据，格式与test_data一致
        """
        # 构建提示词
        messages = build_messages_for_scheme_generation(user_profile)
        
        # 调用DeepSeek API
        try:
            content = self.deepseek.chat(messages, max_tokens=4096)
        except Exception as e:
            # 如果API调用失败，返回错误信息
            return {
                "error": True,
                "message": f"大模型调用失败: {str(e)}",
                "detail": "请检查DEEPSEEK_API_KEY配置或网络连接"
            }
        
        # 解析响应
        try:
            # 尝试提取JSON
            result = self._extract_json(content)
            return result
        except Exception as e:
            # 解析失败，返回原始内容
            return {
                "error": True,
                "message": f"响应解析失败: {str(e)}",
                "raw_content": content
            }
    
    async def validate_schemes(
        self,
        user_profile: Dict[str, Any],
        schemes: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        校验志愿填报方案
        
        Args:
            user_profile: 用户档案信息
            schemes: 志愿方案列表
        
        Returns:
            校验结果
        """
        # 构建提示词
        prompt = build_validation_prompt(user_profile, schemes)
        messages = [
            {"role": "system", "content": "你是一位专业的高考志愿填报顾问，负责校验志愿方案的合理性。"},
            {"role": "user", "content": prompt}
        ]
        
        # 调用DeepSeek API
        try:
            content = self.deepseek.chat(messages, max_tokens=2048)
        except Exception as e:
            return {
                "error": True,
                "message": f"大模型调用失败: {str(e)}"
            }
        
        # 解析响应
        try:
            result = self._extract_json(content)
            return result
        except Exception as e:
            return {
                "error": True,
                "message": f"响应解析失败: {str(e)}",
                "raw_content": content
            }
    
    def _extract_json(self, text: str) -> Dict[str, Any]:
        """
        从文本中提取JSON
        
        Args:
            text: 包含JSON的文本
        
        Returns:
            解析后的JSON对象
        """
        # 方法1: 直接解析
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass
        
        # 方法2: 提取```json ... ```中的内容
        json_match = re.search(r'```json\s*(.*?)\s*```', text, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group(1))
            except json.JSONDecodeError:
                pass
        
        # 方法3: 提取``` ... ```中的内容（无json标记）
        code_match = re.search(r'```\s*(.*?)\s*```', text, re.DOTALL)
        if code_match:
            try:
                return json.loads(code_match.group(1))
            except json.JSONDecodeError:
                pass
        
        # 方法4: 提取第一个{...}或[...]中的内容
        json_obj_match = re.search(r'(\{.*\}|\[.*\])', text, re.DOTALL)
        if json_obj_match:
            try:
                return json.loads(json_obj_match.group(1))
            except json.JSONDecodeError:
                pass
        
        # 所有方法都失败，抛出异常
        raise ValueError(f"无法从以下内容中提取JSON:\n{text[:500]}...")


# 全局服务实例
_scheme_service: Optional[SchemeGenerationService] = None

def get_scheme_service() -> SchemeGenerationService:
    """获取方案生成服务单例"""
    global _scheme_service
    if _scheme_service is None:
        _scheme_service = SchemeGenerationService()
    return _scheme_service
