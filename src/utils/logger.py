import logging
import os
import sys
import time
import yaml

# 全局 Logger 缓存
_SETUP_DONE = False

def setup_logging(config_path="config/settings.yaml"):
    """
    初始化全局日志配置。
    应在程序启动的最开始调用。
    """
    global _SETUP_DONE
    if _SETUP_DONE:
        return
    
    # 1. 读取配置中的日志等级
    log_level_str = "INFO"
    log_dir = "logs"
    
    if os.path.exists(config_path):
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                cfg = yaml.safe_load(f)
                log_level_str = cfg.get('system', {}).get('log_level', 'INFO')
                log_dir = cfg.get('paths', {}).get('log_dir', 'logs')
        except Exception:
            pass # 容错，使用默认值

    # 2. 确保目录存在
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)

    # 3. 转换等级
    level = getattr(logging, log_level_str.upper(), logging.INFO)

    # 4. 配置根 Logger
    # 强制重置根 logger 的 handlers，防止被其他库劫持
    root_logger = logging.getLogger()
    root_logger.setLevel(level)
    
    # 清空现有的 handlers
    if root_logger.handlers:
        for handler in root_logger.handlers:
            root_logger.removeHandler(handler)

    # 格式
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # Handler 1: 控制台
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)

    # Handler 2: 文件
    log_filename = f"run_{time.strftime('%Y%m%d')}.log"
    file_handler = logging.FileHandler(
        os.path.join(log_dir, log_filename), 
        encoding='utf-8'
    )
    file_handler.setLevel(level)
    file_handler.setFormatter(formatter)
    root_logger.addHandler(file_handler)

    # 5. 抑制第三方库的嘈杂日志
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("multipart").setLevel(logging.WARNING)
    
    _SETUP_DONE = True
    logging.info(f"Logging initialized. Level: {log_level_str}")

def get_logger(name):
    return logging.getLogger(name)