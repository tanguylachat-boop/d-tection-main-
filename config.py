"""
Configuration centrale du bot de trading MT5 BTCUSD
"""
import os
from typing import Dict, Any


class TradingConfig:
    """Configuration du bot de trading"""

    # ===========================
    # CONNEXION MT5
    # ===========================
    MT5_LOGIN = int(os.getenv("MT5_LOGIN", "0"))
    MT5_PASSWORD = os.getenv("MT5_PASSWORD", "")
    MT5_SERVER = os.getenv("MT5_SERVER", "")
    MT5_PATH = os.getenv("MT5_PATH", "")  # Chemin vers terminal MT5 (Windows)

    # ===========================
    # SYMBOLE & TIMEFRAMES
    # ===========================
    SYMBOL = "BTCUSD"
    TIMEFRAME_TREND = "H1"  # Pour la tendance
    TIMEFRAME_ENTRY = "M15"  # Pour les entrées

    # Mapping des timeframes MT5
    TIMEFRAME_MAP = {
        "M1": 1,
        "M5": 5,
        "M15": 15,
        "M30": 30,
        "H1": 16385,  # MT5_TIMEFRAME_H1
        "H4": 16388,  # MT5_TIMEFRAME_H4
        "D1": 16408,  # MT5_TIMEFRAME_D1
    }

    # ===========================
    # INDICATEURS
    # ===========================
    EMA_FAST_PERIOD = 50
    EMA_SLOW_PERIOD = 200
    RSI_PERIOD = 14
    ATR_PERIOD = 14

    # Nombre de bougies à récupérer
    BARS_COUNT = 500

    # ===========================
    # GESTION DU RISQUE
    # ===========================
    RISK_PERCENT = 0.005  # 0.5% du capital par trade
    ATR_MULTIPLIER = 2.0  # SL = ATR * multiplier
    RISK_REWARD_RATIO = 2.0  # TP = SL * RR

    # ===========================
    # LIMITES DE TRADING
    # ===========================
    MAX_TRADES_PER_DAY = 5
    MAX_DAILY_LOSS_PERCENT = 0.03  # 3% de perte maximale par jour
    MAX_CONCURRENT_TRADES = 1  # 1 trade simultané maximum

    # ===========================
    # HORAIRES DE TRADING (UTC)
    # ===========================
    TRADING_START_HOUR = 0  # 00:00 UTC
    TRADING_END_HOUR = 23  # 23:00 UTC

    # ===========================
    # STRATÉGIE
    # ===========================
    # Distance maximale par rapport à l'EMA50 pour entrée (en ATR)
    EMA_DISTANCE_ATR_MULTIPLIER = 0.5

    # Seuils RSI
    RSI_OVERSOLD = 30
    RSI_OVERBOUGHT = 70

    # ===========================
    # BOT SETTINGS
    # ===========================
    LOOP_INTERVAL = 60  # Pause entre chaque itération (secondes)
    MAGIC_NUMBER = 234567  # Identifiant unique pour les trades du bot

    # ===========================
    # LOGGING
    # ===========================
    LOG_LEVEL = "INFO"  # DEBUG, INFO, WARNING, ERROR
    LOG_FILE = "logs/trading_bot.log"
    LOG_MAX_BYTES = 10 * 1024 * 1024  # 10 MB
    LOG_BACKUP_COUNT = 5

    # ===========================
    # BACKTEST
    # ===========================
    BACKTEST_START_DATE = "2024-01-01"
    BACKTEST_END_DATE = "2024-12-31"
    BACKTEST_INITIAL_CAPITAL = 10000.0

    @classmethod
    def validate(cls) -> bool:
        """Valide la configuration"""
        if cls.MT5_LOGIN == 0 or not cls.MT5_PASSWORD or not cls.MT5_SERVER:
            return False
        if cls.RISK_PERCENT <= 0 or cls.RISK_PERCENT > 0.1:
            return False
        if cls.MAX_DAILY_LOSS_PERCENT <= 0 or cls.MAX_DAILY_LOSS_PERCENT > 0.2:
            return False
        return True

    @classmethod
    def get_config_dict(cls) -> Dict[str, Any]:
        """Retourne la configuration sous forme de dictionnaire"""
        return {
            "symbol": cls.SYMBOL,
            "timeframe_trend": cls.TIMEFRAME_TREND,
            "timeframe_entry": cls.TIMEFRAME_ENTRY,
            "risk_percent": cls.RISK_PERCENT,
            "atr_multiplier": cls.ATR_MULTIPLIER,
            "risk_reward_ratio": cls.RISK_REWARD_RATIO,
            "max_trades_per_day": cls.MAX_TRADES_PER_DAY,
            "max_daily_loss_percent": cls.MAX_DAILY_LOSS_PERCENT,
            "max_concurrent_trades": cls.MAX_CONCURRENT_TRADES,
        }
