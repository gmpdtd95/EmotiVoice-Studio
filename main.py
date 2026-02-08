import os
import yaml
from src.utils.logger import setup_logging

# 1. 优先初始化日志 (在其他模块导入前)
CONFIG_PATH = "config/settings.yaml"
setup_logging(CONFIG_PATH)

from src.ui.app_window import create_ui
import logging

# 2. 基础检查
DIRS = ["config", "logs", "outputs", "src/core", "src/ui", "src/utils"]
for d in DIRS:
    if not os.path.exists(d): os.makedirs(d)

logger = logging.getLogger("Main")

# 3. 读取配置
if not os.path.exists(CONFIG_PATH):
    logger.error("❌ 配置文件丢失，请确保 config/settings.yaml 存在")
    exit(1)

with open(CONFIG_PATH, "r", encoding="utf-8") as f:
    CONFIG = yaml.safe_load(f)

# 4. 启动应用
if __name__ == "__main__":
    logger.info("Starting EmotiVoice Studio...")
    app = create_ui(CONFIG)
    app.queue().launch(
        server_name="0.0.0.0",
        server_port=CONFIG['system']['port'],
        share=CONFIG['system']['share'],
        inbrowser=True,
        allowed_paths=[CONFIG['paths']['output_dir'], "."]
    )