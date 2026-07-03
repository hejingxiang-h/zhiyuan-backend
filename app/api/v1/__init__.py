"""
API v1 路由汇总
"""
from fastapi import APIRouter

from app.api.v1.endpoints import rank, schemes, validation, users

api_router = APIRouter()

# 注册各模块路由
api_router.include_router(rank.router, prefix="/rank", tags=["排名查询"])
api_router.include_router(schemes.router, prefix="/schemes", tags=["志愿方案（测试数据）"])
api_router.include_router(validation.router, prefix="/validation", tags=["方案校验（测试数据）"])
api_router.include_router(users.router, prefix="/users", tags=["用户资料"])
