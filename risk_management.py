"""
Module de gestion du risque pour le trading bot
"""
from datetime import datetime
from typing import Optional, Tuple
from config import TradingConfig
from logger_utils import get_logger
from mt5_client import MT5Client


class RiskManager:
    """Gestionnaire de risque pour le trading"""

    def __init__(self, mt5_client: MT5Client):
        """
        Initialise le gestionnaire de risque

        Args:
            mt5_client: Instance du client MT5
        """
        self.mt5_client = mt5_client
        self.logger = get_logger()

    def calculate_position_size(
        self,
        symbol: str,
        entry_price: float,
        sl_price: float,
        account_balance: Optional[float] = None
    ) -> float:
        """
        Calcule la taille de position selon le risque

        Args:
            symbol: Symbole de trading
            entry_price: Prix d'entrée
            sl_price: Prix du Stop Loss
            account_balance: Balance du compte (None = récupérer automatiquement)

        Returns:
            Taille du lot calculée
        """
        try:
            # Récupérer la balance
            if account_balance is None:
                account_balance = self.mt5_client.get_account_balance()

            if account_balance <= 0:
                self.logger.error("Invalid account balance")
                return 0.0

            # Montant à risquer
            risk_amount = account_balance * TradingConfig.RISK_PERCENT

            # Distance du SL en prix
            sl_distance = abs(entry_price - sl_price)

            if sl_distance <= 0:
                self.logger.error("Invalid SL distance")
                return 0.0

            # Calculer la taille du lot
            lot_size = self.mt5_client.calculate_lot_size(
                symbol,
                sl_distance,
                risk_amount
            )

            self.logger.info(
                f"Position size calculated: {lot_size:.2f} lots "
                f"(Balance: {account_balance:.2f}, Risk: {risk_amount:.2f}, "
                f"SL distance: {sl_distance:.2f})"
            )

            return lot_size

        except Exception as e:
            self.logger.error(f"Error calculating position size: {e}")
            return 0.0

    def check_max_daily_loss(self) -> bool:
        """
        Vérifie si la perte maximale journalière est atteinte

        Returns:
            True si on peut encore trader, False sinon
        """
        try:
            # Récupérer le P/L du jour
            today_pl = self.mt5_client.get_today_profit_loss()
            account_balance = self.mt5_client.get_account_balance()

            if account_balance <= 0:
                return False

            # Calculer le pourcentage de perte
            loss_percent = abs(today_pl / account_balance) if today_pl < 0 else 0

            if loss_percent >= TradingConfig.MAX_DAILY_LOSS_PERCENT:
                self.logger.warning(
                    f"Max daily loss reached: {loss_percent*100:.2f}% "
                    f"(Limit: {TradingConfig.MAX_DAILY_LOSS_PERCENT*100:.2f}%)"
                )
                return False

            return True

        except Exception as e:
            self.logger.error(f"Error checking daily loss: {e}")
            return False

    def check_max_daily_trades(self) -> bool:
        """
        Vérifie si le nombre maximum de trades journaliers est atteint

        Returns:
            True si on peut encore trader, False sinon
        """
        try:
            # Récupérer les deals du jour
            today_deals = self.mt5_client.get_today_deals()

            # Compter les entrées (type 0 = entry)
            entry_deals = [d for d in today_deals if d.entry == 0]

            if len(entry_deals) >= TradingConfig.MAX_TRADES_PER_DAY:
                self.logger.warning(
                    f"Max daily trades reached: {len(entry_deals)} "
                    f"(Limit: {TradingConfig.MAX_TRADES_PER_DAY})"
                )
                return False

            return True

        except Exception as e:
            self.logger.error(f"Error checking daily trades: {e}")
            return False

    def check_trading_hours(self) -> bool:
        """
        Vérifie si on est dans les horaires de trading

        Returns:
            True si on peut trader, False sinon
        """
        try:
            current_hour = datetime.utcnow().hour

            if not (TradingConfig.TRADING_START_HOUR <= current_hour <= TradingConfig.TRADING_END_HOUR):
                self.logger.info(
                    f"Outside trading hours: {current_hour}:00 UTC "
                    f"(Allowed: {TradingConfig.TRADING_START_HOUR}:00 - "
                    f"{TradingConfig.TRADING_END_HOUR}:00)"
                )
                return False

            return True

        except Exception as e:
            self.logger.error(f"Error checking trading hours: {e}")
            return False

    def check_open_positions(self, symbol: str) -> bool:
        """
        Vérifie s'il y a déjà des positions ouvertes

        Returns:
            True si on peut ouvrir une nouvelle position, False sinon
        """
        try:
            open_positions = self.mt5_client.get_open_positions(symbol)

            if len(open_positions) >= TradingConfig.MAX_CONCURRENT_TRADES:
                self.logger.info(
                    f"Max concurrent trades reached: {len(open_positions)} "
                    f"(Limit: {TradingConfig.MAX_CONCURRENT_TRADES})"
                )
                return False

            return True

        except Exception as e:
            self.logger.error(f"Error checking open positions: {e}")
            return False

    def can_trade(self, symbol: str) -> Tuple[bool, str]:
        """
        Vérifie si on peut trader (toutes les conditions)

        Args:
            symbol: Symbole à trader

        Returns:
            Tuple (peut_trader, raison)
        """
        # Vérifier les horaires
        if not self.check_trading_hours():
            return False, "Outside trading hours"

        # Vérifier la perte maximale du jour
        if not self.check_max_daily_loss():
            return False, "Max daily loss reached"

        # Vérifier le nombre de trades du jour
        if not self.check_max_daily_trades():
            return False, "Max daily trades reached"

        # Vérifier les positions ouvertes
        if not self.check_open_positions(symbol):
            return False, "Max concurrent trades reached"

        return True, "OK"

    def validate_trade_parameters(
        self,
        symbol: str,
        lot_size: float,
        sl: float,
        tp: float
    ) -> Tuple[bool, str]:
        """
        Valide les paramètres d'un trade

        Args:
            symbol: Symbole de trading
            lot_size: Taille du lot
            sl: Stop Loss
            tp: Take Profit

        Returns:
            Tuple (valide, raison)
        """
        # Vérifier le lot
        if lot_size <= 0:
            return False, "Invalid lot size"

        # Vérifier SL et TP
        if sl <= 0 or tp <= 0:
            return False, "Invalid SL or TP"

        # Récupérer les infos du symbole
        symbol_info = self.mt5_client.get_symbol_info(symbol)
        if symbol_info is None:
            return False, "Symbol info not available"

        # Vérifier les limites de volume
        if lot_size < symbol_info.volume_min:
            return False, f"Lot size below minimum ({symbol_info.volume_min})"

        if lot_size > symbol_info.volume_max:
            return False, f"Lot size above maximum ({symbol_info.volume_max})"

        return True, "OK"
