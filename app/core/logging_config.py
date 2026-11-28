import logging
from pathlib import Path
from app.core.config import LOG_LEVEL
def setup_logging():
    Path("logs").mkdir(exist_ok=True)
    fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
    logging.basicConfig(level=getattr(logging,LOG_LEVEL.upper(),logging.INFO),format=fmt,
        handlers=[logging.StreamHandler(),logging.FileHandler("logs/run.log",encoding="utf-8")],force=True)
