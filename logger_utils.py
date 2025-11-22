"""
Utilitaires de logging pour le bot de trading
"""
import logging
import os
from logging.handlers import RotatingFileHandler
from typing import Optional
from config import TradingConfig


def setup_logger(
    name: str = "TradingBot",
    log_file: Optional[str] = None,
    log_level: str = "INFO"
) -> logging.Logger:
    """
    Configure et retourne un logger avec rotation de fichiers

    Args:
        name: Nom du logger
        log_file: Chemin vers le fichier de log (None pour console uniquement)
        log_level: Niveau de logging (DEBUG, INFO, WARNING, ERROR)

    Returns:
        Logger configuré
    """
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, log_level.upper()))

    # Éviter les doublons de handlers
    if logger.handlers:
        return logger

    # Format des logs
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # Handler console
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # Handler fichier avec rotation
    if log_file:
        # Créer le répertoire logs si nécessaire
        log_dir = os.path.dirname(log_file)
        if log_dir and not os.path.exists(log_dir):
            os.makedirs(log_dir)

        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=TradingConfig.LOG_MAX_BYTES,
            backupCount=TradingConfig.LOG_BACKUP_COUNT,
            encoding='utf-8'
        )
        file_handler.setLevel(getattr(logging, log_level.upper()))
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    return logger


def get_logger(name: str = "TradingBot") -> logging.Logger:
    """
    Récupère un logger existant

    Args:
        name: Nom du logger

    Returns:
        Logger existant ou nouveau logger
    """
    logger = logging.getLogger(name)
    if not logger.handlers:
        return setup_logger(name, TradingConfig.LOG_FILE, TradingConfig.LOG_LEVEL)
    return logger
