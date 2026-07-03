"""
智愿App后端 - FastAPI应用入口
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.v1 import api_router
from app.core.config import settings
from app.api.v1.endpoints.schemes import router as schemes_router

def create_application() -> FastAPI:
    """创建FastAPI应用"""
    application = FastAPI(
        title="智愿App API",
        description="高考志愿填报助手后端API",
        version="1.0.0",
        openapi_url=f"{settings.API_V1_STR}/openapi.json",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # CORS配置 - 允许前端跨域访问
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # 注册API路由 - 直接注册schemes路由
    application.include_router(schemes_router, prefix="/api/v1/schemes")
    
    # 注册其他路由（通过api_router）
    application.include_router(api_router, prefix=settings.API_V1_STR)

    # 健康检查
    @application.get("/health")
    def health_check():
        return {"status": "ok", "message": "智愿App后端服务正常运行"}

    return application

app = create_application()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
