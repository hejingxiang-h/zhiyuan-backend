"""方案生成的提示词模板"""
from typing import Dict, List, Any


# 系统提示词
SYSTEM_PROMPT = """你是一位专业的高考志愿填报顾问，拥有多年的志愿填报指导经验。
你需要根据用户提供的分数、排名、省份、选科等信息，为其生成合理的志愿填报方案。

重要要求：
1. 你必须返回一个合法的JSON格式，不要包含任何解释性文字
2. 所有数据必须真实、准确，符合当年的录取情况
3. 方案必须包含"冲刺"、"稳妥"、"保底"三个梯度的院校
4. 每个梯度至少推荐3-5个院校
5. 必须考虑用户的分数、排名、省份、选科要求
6. 推荐的院校和专业必须有合理的录取概率评估"""


# 方案生成提示词模板
SCHEME_GENERATION_PROMPT = """请为以下考生生成高考志愿填报方案：

## 考生信息
- 高考分数：{score}分
- 全省排名：第{rank}名
- 所在省份：{province}
- 选科组合：{subject_type}
- 偏好地区：{preferred_regions}
- 偏好院校类型：{preferred_uni_types}
- 偏好专业：{preferred_majors}

## 生成要求
请根据考生的分数和排名，生成"冲刺"、"稳妥"、"保底"三个梯度的志愿填报方案。

请严格按照以下JSON格式返回，不要返回其他内容：

```json
{{
  "overview": {{
    "total_count": 15,
    "chong_count": 5,
    "wen_count": 5,
    "bao_count": 5,
    "estimated_admission_probability": 85
  }},
  "schemes": [
    {{
      "id": "1",
      "tier": "chong",
      "probability": 30,
      "school": {{
        "id": "sch001",
        "name": "清华大学",
        "code": "10001",
        "type": "985",
        "location": "北京",
        "features": ["985", "211", "双一流", "强基计划"],
        "plan_2024": 50,
        "min_rank_2023": 100,
        "min_rank_2022": 120,
        "min_rank_2021": 110
      }},
      "major": {{
        "id": "maj001",
        "name": "计算机科学与技术",
        "code": "080901",
        "category": "工学",
        "duration": 4,
        "degree": "工学学士",
        "plan_2024": 10,
        "min_rank_2023": 150,
        "min_rank_2022": 180,
        "min_rank_2021": 160,
        "就业方向": ["软件工程师", "算法工程师", "系统架构师"]
      }},
      "reason": "你的分数略低于该校近三年录取最低排名，但差距不大，可以尝试冲刺。"
    }}
  ]
}}
```

注意：
1. 所有院校和专业的录取排名数据必须真实合理
2. 冲刺梯度：录取概率20-40%，对应排名比考生高10-30%
3. 稳妥梯度：录取概率50-75%，对应排名与考生相当或略低
4. 保底梯度：录取概率80-95%，对应排名比考生低20-40%
5. 必须包含完整的overview和至少10个scheme条目
6. 只返回JSON，不要有任何其他文字说明"""


def build_scheme_generation_prompt(user_profile: Dict[str, Any]) -> str:
    """
    构建方案生成提示词
    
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
        完整的提示词
    """
    # 格式化可选参数
    preferred_regions = user_profile.get("preferred_regions", "无特别偏好")
    if isinstance(preferred_regions, list):
        preferred_regions = "、".join(preferred_regions)
    
    preferred_uni_types = user_profile.get("preferred_uni_types", "无特别偏好")
    if isinstance(preferred_uni_types, list):
        preferred_uni_types = "、".join(preferred_uni_types)
    
    preferred_majors = user_profile.get("preferred_majors", "无特别偏好")
    if isinstance(preferred_majors, list):
        preferred_majors = "、".join(preferred_majors)
    
    # 构建提示词
    prompt = SCHEME_GENERATION_PROMPT.format(
        score=user_profile.get("score", 0),
        rank=user_profile.get("rank", 0),
        province=user_profile.get("province", "未知"),
        subject_type=user_profile.get("subject_type", "未知"),
        preferred_regions=preferred_regions,
        preferred_uni_types=preferred_uni_types,
        preferred_majors=preferred_majors
    )
    
    return prompt


def build_messages_for_scheme_generation(user_profile: Dict[str, Any]) -> List[Dict[str, str]]:
    """
    构建用于方案生成的消息列表
    
    Args:
        user_profile: 用户档案信息
    
    Returns:
        消息列表，可直接传递给DeepSeek API
    """
    prompt = build_scheme_generation_prompt(user_profile)
    
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": prompt}
    ]
    
    return messages


# 方案校验提示词模板
VALIDATION_PROMPT = """请校验以下高考志愿填报方案是否合理：

## 考生信息
- 高考分数：{score}分
- 全省排名：第{rank}名
- 所在省份：{province}
- 选科组合：{subject_type}

## 志愿方案
{schemes}

## 校验要求
请检查以下方面：
1. 梯度是否合理（冲刺、稳妥、保底）
2. 录取概率评估是否准确
3. 院校和专业选择是否匹配考生情况
4. 是否有明显的风险点

请严格按照以下JSON格式返回：

```json
{{
  "overall_score": 85,
  "rating": "B+",
  "summary": "方案整体合理，梯度设置恰当",
  "warnings": [
    {{
      "id": "1",
      "level": "warning",
      "title": "冲刺院校过多",
      "content": "建议减少冲刺院校数量，增加稳妥院校"
    }}
  ],
  "suggestions": [
    {{
      "id": "1",
      "type": "adjust_tier",
      "title": "调整志愿梯度",
      "content": "建议将XX大学从冲刺调整到稳妥梯度"
    }}
  ]
}}
```

只返回JSON，不要有任何其他文字说明。"""


def build_validation_prompt(
    user_profile: Dict[str, Any],
    schemes: List[Dict[str, Any]]
) -> str:
    """
    构建方案校验提示词
    
    Args:
        user_profile: 用户档案信息
        schemes: 志愿方案列表
    
    Returns:
        完整的提示词
    """
    # 格式化方案列表
    schemes_text = ""
    for i, scheme in enumerate(schemes, 1):
        school_name = scheme.get("school", {}).get("name", "未知院校")
        major_name = scheme.get("major", {}).get("name", "未知专业")
        tier = scheme.get("tier", "未知")
        probability = scheme.get("probability", 0)
        
        schemes_text += f"{i}. 【{tier}】{school_name} - {major_name}（录取概率：{probability}%）\n"
    
    prompt = VALIDATION_PROMPT.format(
        score=user_profile.get("score", 0),
        rank=user_profile.get("rank", 0),
        province=user_profile.get("province", "未知"),
        subject_type=user_profile.get("subject_type", "未知"),
        schemes=schemes_text
    )
    
    return prompt
