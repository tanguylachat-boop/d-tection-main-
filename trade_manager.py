"""
Gestionnaire de trades pour le bot de trading
"""
from typing import Optional, Dict, Any
from config import TradingConfig
from logger_utils import get_logger
from mt5_client import MT5Client
from risk_management import RiskManager
from strategy import BTCStrategy


class TradeManager:
    """Gestionnaire de trades"""

    def __init__(
        self,
        mt5_client: MT5Client,
        risk_manager: RiskManager,
        strategy: BTCStrategy
    ):
        """
        Initialise le gestionnaire de trades

        Args:
            mt5_client: Instance du client MT5
            risk_manager: Instance du gestionnaire de risque
            strategy: Instance de la stratégie
        """
        self.mt5_client = mt5_client
        self.risk_manager = risk_manager
        self.strategy = strategy
        self.logger = get_logger()

    def execute_trade(
        self,
        signal: str,
        signal_data: Dict[str, Any]
    ) -> Optional[int]:
        """
        Exécute un trade selon le signal

        Args:
            signal: "BUY" ou "SELL"
            signal_data: Données du signal (close, atr, etc.)

        Returns:
            Ticket du trade ou None
        """
        if signal not in ["BUY", "SELL"]:
            self.logger.error(f"Invalid signal: {signal}")
            return None

        try:
            symbol = TradingConfig.SYMBOL
            entry_price = signal_data.get('close', 0)
            atr = signal_data.get('atr', 0)

            if entry_price <= 0 or atr <= 0:
                self.logger.error("Invalid entry price or ATR")
                return None

            # Calculer SL et TP
            sl, tp = self.strategy.calculate_sl_tp(signal, entry_price, atr)

            if sl <= 0 or tp <= 0:
                self.logger.error("Invalid SL or TP calculated")
                return None

            # Calculer la taille de position
            lot_size = self.risk_manager.calculate_position_size(
                symbol,
                entry_price,
                sl
            )

            if lot_size <= 0:
                self.logger.error("Invalid lot size calculated")
                return None

            # Valider les paramètres
            valid, reason = self.risk_manager.validate_trade_parameters(
                symbol,
                lot_size,
                sl,
                tp
            )

            if not valid:
                self.logger.error(f"Trade validation failed: {reason}")
                return None

            # Ouvrir le trade
            self.logger.info(
                f"Opening {signal} trade: "
                f"Entry={entry_price:.2f}, SL={sl:.2f}, TP={tp:.2f}, "
                f"Lot={lot_size:.2f}"
            )

            ticket = self.mt5_client.open_order(
                symbol=symbol,
                order_type=signal,
                lot=lot_size,
                sl=sl,
                tp=tp,
                comment=f"Bot {signal}"
            )

            if ticket:
                self.logger.info(f"Trade opened successfully: Ticket={ticket}")
                return ticket
            else:
                self.logger.error("Failed to open trade")
                return None

        except Exception as e:
            self.logger.error(f"Error executing trade: {e}")
            return None

    def process_signal(self, symbol: str) -> bool:
        """
        Traite le signal de trading complet

        Args:
            symbol: Symbole à trader

        Returns:
            True si un trade a été ouvert
        """
        try:
            # Vérifier si on peut trader
            can_trade, reason = self.risk_manager.can_trade(symbol)
            if not can_trade:
                self.logger.info(f"Cannot trade: {reason}")
                return False

            # Récupérer les données
            self.logger.info(f"Fetching market data for {symbol}...")

            df_h1 = self.mt5_client.get_rates(
                symbol,
                TradingConfig.TIMEFRAME_TREND,
                TradingConfig.BARS_COUNT
            )

            df_m15 = self.mt5_client.get_rates(
                symbol,
                TradingConfig.TIMEFRAME_ENTRY,
                TradingConfig.BARS_COUNT
            )

            if df_h1 is None or df_m15 is None:
                self.logger.error("Failed to get market data")
                return False

            # Générer le signal
            signal, signal_data = self.strategy.get_signal(df_h1, df_m15)

            if signal == "NO_TRADE":
                self.logger.info("No trading signal")
                return False

            # Exécuter le trade
            ticket = self.execute_trade(signal, signal_data)

            return ticket is not None

        except Exception as e:
            self.logger.error(f"Error processing signal: {e}")
            return False

    def get_portfolio_status(self) -> Dict[str, Any]:
        """
        Récupère le statut du portefeuille

        Returns:
            Dictionnaire avec les informations du compte
        """
        try:
            balance = self.mt5_client.get_account_balance()
            equity = self.mt5_client.get_account_equity()
            today_pl = self.mt5_client.get_today_profit_loss()
            open_positions = self.mt5_client.get_open_positions()
            today_deals = self.mt5_client.get_today_deals()

            status = {
                "balance": balance,
                "equity": equity,
                "today_pl": today_pl,
                "today_pl_percent": (today_pl / balance * 100) if balance > 0 else 0,
                "open_positions": len(open_positions),
                "today_trades": len([d for d in today_deals if d.entry == 0]),
            }

            return status

        except Exception as e:
            self.logger.error(f"Error getting portfolio status: {e}")
            return {}

    def log_status(self) -> None:
        """Log le statut du portefeuille"""
        status = self.get_portfolio_status()

        if status:
            self.logger.info(
                f"Portfolio Status - "
                f"Balance: {status['balance']:.2f}, "
                f"Equity: {status['equity']:.2f}, "
                f"Today P/L: {status['today_pl']:.2f} ({status['today_pl_percent']:.2f}%), "
                f"Open Positions: {status['open_positions']}, "
                f"Today Trades: {status['today_trades']}/{TradingConfig.MAX_TRADES_PER_DAY}"
            )
