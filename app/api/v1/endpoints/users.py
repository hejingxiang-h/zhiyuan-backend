"""
用户资料 API
"""
from fastapi import APIRouter
from typing import Dict, Any

from app.schemas.zhiyuan import (
    ProfileResponse,
    ResponseBase,
)

router = APIRouter()


# 测试数据 - 用户资料
TEST_PROFILE_DATA = {
    "profile": {
        "name": "小然同学",
        "cohort": "2026届",
        "province": "广东省",
        "subject_category": "物理类",
        "stats": {
            "saved_schemes": 3,
            "export_count": 2,
            "max_utilization": 92
        }
    },
    "saved_schemes": [
        {
            "id": 1,
            "date": "2026-06-28 14:30",
            "desc": "保守策略 · 工科优先",
            "count": 96,
            "score_utilization": 92,
            "rating": "good"
        },
        {
            "id": 2,
            "date": "2026-06-28 09:15",
            "desc": "均衡策略 · 综合偏好",
            "count": 96,
            "score_utilization": 88,
            "rating": "medium"
        },
        {
            "id": 3,
            "date": "2026-06-27 20:42",
            "desc": "激进策略 · 冲稳为主",
            "count": 96,
            "score_utilization": 78,
            "rating": "low"
        }
    ],
    "export_records": [
        {
            "id": 1,
            "name": "志愿方案·保守策略",
            "date": "2026-06-28 15:00",
            "size": "2.4MB",
            "format": "pdf"
        },
        {
            "id": 2,
            "name": "志愿方案·保守策略(长图)",
            "date": "2026-06-28 15:05",
            "size": "3.1MB",
            "format": "image"
        }
    ],
    "menu_items": [
        {
            "key": "feedback",
            "label": "意见反馈",
            "extra": "帮助我们做得更好",
            "icon": "chat"
        },
        {
            "key": "settings",
            "label": "设置",
            "extra": "偏好与隐私",
            "icon": "setting"
        },
        {
            "key": "about",
            "label": "关于智愿",
            "extra": "v1.0.0",
            "icon": "info"
        }
    ]
}


@router.get("/profile", response_model=ResponseBase)
async def get_profile() -> Dict[str, Any]:
    """
    获取用户资料
    """
    return {
        "code": 0,
        "message": "success",
        "data": TEST_PROFILE_DATA,
        "meta": {
            "timestamp": "2026-06-28T12:00:00Z"
        }
    }
