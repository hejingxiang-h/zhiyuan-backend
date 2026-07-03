"""
独立运行的后端服务器 - 用户认证版（含完整日志）
直接运行此文件，不依赖uvicorn命令行
"""
import sys
import os

# 提前设置 stdout/stderr 编码为 utf-8，避免 Windows 控制台乱码
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import sqlite3
import hashlib
import jwt
from datetime import datetime, timedelta
from dotenv import load_dotenv

# ========== 日志模块 ==========
from logger import (
    get_logger, info, error, warning, debug, log_db,
    RequestLogMiddleware,
)

load_dotenv()

# ========== 日志器 ==========
logger = get_logger("zhiyuan")
auth_logger = get_logger("zhiyuan.auth")
db_logger = get_logger("zhiyuan.db")

# ========== FastAPI 应用 ==========
app = FastAPI(
    title="智愿App API",
    description="高考志愿填报助手 - 用户认证版（含完整日志）",
    version="1.0.0",
)

# 注册请求日志中间件（必须尽早注册）
app.add_middleware(RequestLogMiddleware)

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ========== 注册排名查询路由 ==========
from app.api.v1.endpoints.rank import router as rank_router
app.include_router(rank_router, prefix="/api/v1/rank")

# ========== 注册志愿方案路由 ==========
from app.api.v1.endpoints.schemes import router as schemes_router
app.include_router(schemes_router, prefix="/api/v1/schemes")

# ========== 配置 ==========
SECRET_KEY = os.getenv("SECRET_KEY", "test-secret-key")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "zhiyuan.db")

info(f"配置文件加载完成  DB_PATH={DB_PATH}")

# ========== 数据模型 ==========
class UserRegister(BaseModel):
    username: str
    password: str
    email: str
    phone: Optional[str] = None

class UserLogin(BaseModel):
    username: str
    password: str

class ScoreInfo(BaseModel):
    score: int
    province: str
    subject: str  # "物理" or "历史"
    rank: Optional[int] = None

# ========== 工具函数 ==========
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()
    try:
        # 用户表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                phone TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        # 用户成绩表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_scores (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                score INTEGER NOT NULL,
                province TEXT NOT NULL,
                subject TEXT NOT NULL,
                rank INTEGER,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)
        conn.commit()
        log_db("CREATE", "users/user_scores", "tables ensured")
        info("数据库初始化成功")
    except Exception as e:
        error(f"数据库初始化失败: {e}")
        raise
    finally:
        conn.close()

def hash_pwd(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()

def create_token(user_id: int, username: str) -> str:
    payload = {
        "user_id": user_id,
        "sub": username,
        "exp": datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
        "iat": datetime.utcnow()
    }
    token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
    auth_logger.debug(f"Token created for user_id={user_id} username={username}")
    return token

def verify_token(token: str):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        auth_logger.warning("Token 已过期")
        raise HTTPException(status_code=401, detail="Token已过期")
    except jwt.InvalidTokenError:
        auth_logger.warning("Token 无效")
        raise HTTPException(status_code=401, detail="Token无效")

# ========== API 端点 ==========

@app.get("/")
def root():
    info("GET / 被访问")
    return {"msg": "服务器正常运行", "version": "1.0.0"}

@app.get("/health")
def health():
    return {"status": "ok", "timestamp": datetime.now().isoformat()}

# -------- 认证相关 --------

@app.post("/api/v1/auth/register")
def register(user: UserRegister, request: Request):
    client_ip = request.client.host if request.client else "unknown"
    auth_logger.info(f"[{client_ip}] 注册请求 username={user.username} email={user.email}")
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO users (username, password_hash, email, phone) VALUES (?, ?, ?, ?)",
            (user.username, hash_pwd(user.password), user.email, user.phone)
        )
        user_id = cursor.lastrowid
        conn.commit()
        log_db("INSERT", "users", f"id={user_id} username={user.username}")
        auth_logger.info(f"[{client_ip}] 注册成功 user_id={user_id}")
        return {"code": 0, "msg": "注册成功", "data": {"user_id": user_id}}
    except sqlite3.IntegrityError as e:
        error(f"注册失败 IntegrityError: {e}")
        raise HTTPException(status_code=400, detail="用户名或邮箱已存在")
    finally:
        conn.close()

@app.post("/api/v1/auth/login")
def login(user: UserLogin, request: Request):
    client_ip = request.client.host if request.client else "unknown"
    auth_logger.info(f"[{client_ip}] 登录请求 username={user.username}")
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, username, password_hash FROM users WHERE username = ?",
        (user.username,)
    )
    row = cursor.fetchone()
    conn.close()

    if not row or row[2] != hash_pwd(user.password):
        auth_logger.warning(f"[{client_ip}] 登录失败 username={user.username} 密码错误")
        raise HTTPException(status_code=401, detail="用户名或密码错误")

    token = create_token(row[0], row[1])
    auth_logger.info(f"[{client_ip}] 登录成功 user_id={row[0]}")
    return {"access_token": token, "token_type": "bearer"}

@app.get("/api/v1/user/profile")
def get_profile(request: Request, token: str = None):
    client_ip = request.client.host if request.client else "unknown"
    auth_logger.debug(f"[{client_ip}] 获取用户信息")
    if not token:
        auth_logger.warning(f"[{client_ip}] 未提供 Token")
        raise HTTPException(status_code=401, detail="未提供Token")

    payload = verify_token(token)
    user_id = payload.get("user_id")
    username = payload.get("sub")
    auth_logger.debug(f"[{client_ip}] 用户信息查询成功 user_id={user_id}")
    return {"code": 0, "data": {"user_id": user_id, "username": username}}

# -------- 成绩信息 --------

@app.post("/api/v1/user/score")
def save_score(score_info: ScoreInfo, request: Request, token: str = None):
    """保存用户成绩信息（SQLite: 先删后插）"""
    client_ip = request.client.host if request.client else "unknown"
    payload = verify_token(token)
    user_id = payload.get("user_id")

    conn = get_db()
    cursor = conn.cursor()
    try:
        # SQLite 不支持 ON CONFLICT，使用先删后插的方式
        cursor.execute("DELETE FROM user_scores WHERE user_id = ?", (user_id,))
        cursor.execute(
            "INSERT INTO user_scores (user_id, score, province, subject, rank) VALUES (?, ?, ?, ?, ?)",
            (user_id, score_info.score, score_info.province, score_info.subject, score_info.rank)
        )
        conn.commit()
        log_db("UPSERT", "user_scores", f"user_id={user_id} score={score_info.score}")
        info(f"[{client_ip}] 成绩保存成功 user_id={user_id}")
        return {"code": 0, "msg": "成绩保存成功"}
    except Exception as e:
        error(f"成绩保存失败: {e}")
        raise HTTPException(status_code=500, detail="保存失败")
    finally:
        conn.close()

@app.get("/api/v1/user/score")
def get_score(request: Request, token: str = None):
    """获取用户成绩信息"""
    payload = verify_token(token)
    user_id = payload.get("user_id")

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT score, province, subject, rank, updated_at FROM user_scores WHERE user_id = ?",
        (user_id,)
    )
    row = cursor.fetchone()
    conn.close()

    if not row:
        return {"code": 0, "data": None}

    return {
        "code": 0,
        "data": {
            "score": row[0],
            "province": row[1],
            "subject": row[2],
            "rank": row[3],
            "updated_at": row[4]
        }
    }

# ========== 启动事件 ==========
@app.on_event("startup")
def startup():
    info("=" * 60)
    info("智愿App后端服务器 启动中...")
    info("=" * 60)
    init_db()
    info(f"数据库路径: {DB_PATH}")
    log_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs")
    info(f"日志目录: {log_dir}")
    info("所有API请求将自动记录到日志文件")
    info("=" * 60)
    info("服务器启动成功！")

@app.on_event("shutdown")
def shutdown():
    info("服务器正在关闭...")
    info("日志系统已停止")

# ========== 入口 ==========
if __name__ == "__main__":
    import uvicorn
    info("启动 uvicorn 服务器 host=0.0.0.0 port=8003")
    uvicorn.run(app, host="0.0.0.0", port=8003, log_level="info")
