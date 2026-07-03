"""
日志模块 - 实时控制台输出 + 定时写入文件
支持按日期和大小自动轮转，记录所有API请求和错误
"""
import logging
import os
import time
from datetime import datetime
from logging.handlers import TimedRotatingFileHandler, RotatingFileHandler
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
import json

# ========== 日志目录 ==========
LOG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs")
os.makedirs(LOG_DIR, exist_ok=True)

# ========== 日志级别 ==========
# DEBUG: 详细调试信息
# INFO: 常规运行信息
# WARNING: 警告信息
# ERROR: 错误信息
# CRITICAL: 严重错误
LOG_LEVEL = logging.DEBUG

# ========== 日志格式 ==========
CONSOLE_FORMAT = (
    "%(asctime)s "
    "[%(levelname)s] "
    "%(name)s - %(message)s"
)
FILE_FORMAT = (
    "%(asctime)s "
    "[%(levelname)-8s] "
    "%(filename)s:%(lineno)d - "
    "%(message)s"
)
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

# ========== 颜色映射（控制台） ==========
class ColorFormatter(logging.Formatter):
    """带颜色的控制台日志格式化器"""
    COLORS = {
        logging.DEBUG:    "\033[36m",   # 青色
        logging.INFO:     "\033[32m",   # 绿色
        logging.WARNING:  "\033[33m",   # 黄色
        logging.ERROR:    "\033[31m",   # 红色
        logging.CRITICAL: "\033[41m",   # 红底白字
    }
    RESET = "\033[0m"

    def format(self, record):
        color = self.COLORS.get(record.levelno, "")
        msg = super().format(record)
        return f"{color}{msg}{self.RESET}"

# ========== 全局 logger 缓存 ==========
_loggers = {}

def get_logger(name: str = "zhiyuan") -> logging.Logger:
    """获取指定名称的 logger（单例）"""
    if name in _loggers:
        return _loggers[name]

    logger = logging.getLogger(name)
    logger.setLevel(LOG_LEVEL)
    logger.propagate = False  # 防止重复输出

    # -------- 控制台 Handler --------
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.DEBUG)
    console_formatter = ColorFormatter(CONSOLE_FORMAT, datefmt=DATE_FORMAT)
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)

    # -------- 按日期轮转的文件 Handler --------
    # 每天凌晨轮转，保留 30 天
    daily_handler = TimedRotatingFileHandler(
        filename=os.path.join(LOG_DIR, "zhiyuan.log"),
        when="midnight",
        interval=1,
        backupCount=30,
        encoding="utf-8",
    )
    daily_handler.suffix = "%Y-%m-%d"  # 后缀格式
    daily_handler.setLevel(logging.INFO)
    daily_formatter = logging.Formatter(FILE_FORMAT, datefmt=DATE_FORMAT)
    daily_handler.setFormatter(daily_formatter)
    logger.addHandler(daily_handler)

    # -------- 按大小轮转的文件 Handler（错误日志） --------
    # 单个文件最大 10MB，最多保留 10 个
    error_handler = RotatingFileHandler(
        filename=os.path.join(LOG_DIR, "error.log"),
        maxBytes=10 * 1024 * 1024,  # 10MB
        backupCount=10,
        encoding="utf-8",
    )
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(daily_formatter)
    logger.addHandler(error_handler)

    _loggers[name] = logger
    return logger

# ========== 请求日志中间件 ==========
class RequestLogMiddleware(BaseHTTPMiddleware):
    """记录每个 HTTP 请求的详细信息"""

    def __init__(self, app):
        super().__init__(app)
        self.logger = get_logger("zhiyuan.request")

    async def dispatch(self, request: Request, call_next):
        start_time = time.time()

        # 读取请求体（如有需要）
        client_ip = request.client.host if request.client else "unknown"
        method = request.method
        path = request.url.path
        query = str(request.query_params) if request.query_params else ""

        # 执行请求
        try:
            response: Response = await call_next(request)
            status_code = response.status_code
            elapsed = (time.time() - start_time) * 1000  # 毫秒

            # 根据状态码决定日志级别
            if status_code >= 500:
                log_level = logging.ERROR
            elif status_code >= 400:
                log_level = logging.WARNING
            else:
                log_level = logging.INFO

            self.logger.log(
                log_level,
                f'{client_ip} "{method} {path}{"?" + query if query else ""}" '
                f'{status_code} {elapsed:.1f}ms'
            )
            return response

        except Exception as e:
            elapsed = (time.time() - start_time) * 1000
            self.logger.error(
                f'{client_ip} "{method} {path}" ERROR {elapsed:.1f}ms - {type(e).__name__}: {e}',
                exc_info=True  # 自动记录完整堆栈
            )
            raise

# ========== 便捷函数 ==========
_main_logger = get_logger("zhiyuan")

def debug(msg, *args, **kwargs):
    _main_logger.debug(msg, *args, **kwargs, stacklevel=2)

def info(msg, *args, **kwargs):
    _main_logger.info(msg, *args, **kwargs, stacklevel=2)

def warning(msg, *args, **kwargs):
    _main_logger.warning(msg, *args, **kwargs, stacklevel=2)

def error(msg, *args, **kwargs):
    _main_logger.error(msg, *args, **kwargs, stacklevel=2, exc_info=True)

def critical(msg, *args, **kwargs):
    _main_logger.critical(msg, *args, **kwargs, stacklevel=2, exc_info=True)

# ========== 数据库操作日志 ==========
def log_db(operation: str, table: str, detail: str = ""):
    """记录数据库操作"""
    _main_logger.debug(f"[DB] {operation} {table} {detail}".strip())

# ========== AI 调用日志 ==========
def log_ai(prompt_length: int, response_length: int, elapsed: float, success: bool):
    """记录 AI 调用"""
    status = "SUCCESS" if success else "FAILED"
    _main_logger.info(
        f"[AI] {status} prompt={prompt_length}chars "
        f"response={response_length}chars {elapsed:.1f}s"
    )
