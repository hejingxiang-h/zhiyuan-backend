"""
方案校验 API
"""
from fastapi import APIRouter
from typing import Dict, Any

from app.schemas.zhiyuan import (
    SchemeValidateResponse,
    ResponseBase,
)

router = APIRouter()


# 测试数据 - 方案校验结果
TEST_CHECKS_DATA = {
    "checks": [
        {
            "id": "1",
            "title": "滑档风险检查",
            "description": "已配置3个保底志愿",
            "status": "pass"
        },
        {
            "id": "2",
            "title": "退档风险检查",
            "description": "专业志愿均符合录取要求",
            "status": "pass"
        },
        {
            "id": "3",
            "title": "排序冲突检查",
            "description": "3个冲刺志愿排序可优化",
            "status": "warning"
        },
        {
            "id": "4",
            "title": "梯度合理性检查",
            "description": "冲稳保比例科学合理",
            "status": "pass"
        },
        {
            "id": "5",
            "title": "历年分数对比",
            "description": "近三年录取数据验证通过",
            "status": "pass"
        }
    ]
}


@router.post("/validate", response_model=ResponseBase)
async def validate_scheme(scheme_id: str = None) -> Dict[str, Any]:
    """
    校验志愿方案
    
    - **scheme_id**: 方案ID（可选，不传则校验当前方案）
    """
    return {
        "code": 0,
        "message": "success",
        "data": TEST_CHECKS_DATA,
        "meta": {
            "timestamp": "2026-06-28T12:00:00Z"
        }
    }
