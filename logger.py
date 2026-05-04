# logger.py
import logging
import logging.handlers
from datetime import datetime

def setup_logging():
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)

    # Файловый обработчик с ротацией по дням
    fh = logging.handlers.TimedRotatingFileHandler(
        'app.log', when='midnight', interval=1, backupCount=30, encoding='utf-8'
    )
    fh.setLevel(logging.INFO)
    formatter = logging.Formatter(
        '%(asctime)s [%(levelname)s] %(name)s - %(message)s'
    )
    fh.setFormatter(formatter)

    # Консольный обработчик
    ch = logging.StreamHandler()
    ch.setLevel(logging.DEBUG)
    ch.setFormatter(formatter)

    logger.addHandler(fh)
    logger.addHandler(ch)
    logging.info("Логирование инициализировано")