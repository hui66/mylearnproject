from loguru import logger
import sys
import os

# 计算日志目录：d:\mylearnproject\logs
BASE_DIR = os.path.dirname(os.path.dirname(__file__))
LOG_DIR = os.path.join(BASE_DIR, "logs")
os.makedirs(LOG_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOG_DIR, "app.log")

# 清除默认 sink，避免重复输出
logger.remove()

# 控制台输出
logger.add(
    sys.stdout,
    level="INFO",
    enqueue=True,          # 异步安全
    backtrace=True,        # 展示完整回溯
    diagnose=False,        # 避免过长的诊断信息
    format="<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | <level>{level}</level> | "
           "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
)

# 文件输出：每天归档（00:00 切分），并压缩为 zip
logger.add(
    LOG_FILE,
    level="INFO",
    rotation="00:00",      # 每天零点归档
    compression="zip",     # 归档文件压缩
    enqueue=True,
    backtrace=True,
    diagnose=False,
    format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {level} | {name}:{function}:{line} - {message}",
)

# 暴露 logger 供外部使用
__all__ = ["logger"]