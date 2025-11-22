"""
Client MT5 pour la connexion et les opérations de trading
"""
import MetaTrader5 as mt5
import pandas as pd
from datetime import datetime
from typing import Optional, List, Dict, Any, Tuple
from config import TradingConfig
from logger_utils import get_logger


class MT5Client:
    """Client pour interagir avec MetaTrader 5"""

    def __init__(self):
        """Initialise le client MT5"""
        self.logger = get_logger()
        self.connected = False
        self.account_info = None

    def connect(self) -> bool:
        """
        Établit la connexion à MT5

        Returns:
            True si la connexion est réussie, False sinon
        """
        try:
            # Initialiser MT5
            if TradingConfig.MT5_PATH:
                if not mt5.initialize(path=TradingConfig.MT5_PATH):
                    self.logger.error(f"MT5 initialize() failed: {mt5.last_error()}")
                    return False
            else:
                if not mt5.initialize():
                    self.logger.error(f"MT5 initialize() failed: {mt5.last_error()}")
                    return False

            # Se connecter au compte
            authorized = mt5.login(
                login=TradingConfig.MT5_LOGIN,
                password=TradingConfig.MT5_PASSWORD,
                server=TradingConfig.MT5_SERVER
            )

            if not authorized:
                self.logger.error(f"MT5 login failed: {mt5.last_error()}")
                mt5.shutdown()
                return False

            # Récupérer les infos du compte
            self.account_info = mt5.account_info()
            if self.account_info is None:
                self.logger.error("Failed to get account info")
                mt5.shutdown()
                return False

            self.connected = True
            self.logger.info(
                f"Connected to MT5 - Account: {self.account_info.login}, "
                f"Balance: {self.account_info.balance}, "
                f"Server: {self.account_info.server}"
            )
            return True

        except Exception as e:
            self.logger.error(f"Connection error: {e}")
            return False

    def disconnect(self) -> None:
        """Ferme la connexion à MT5"""
        if self.connected:
            mt5.shutdown()
            self.connected = False
            self.logger.info("Disconnected from MT5")

    def get_rates(
        self,
        symbol: str,
        timeframe: str,
        count: int = 500
    ) -> Optional[pd.DataFrame]:
        """
        Récupère les données OHLC

        Args:
            symbol: Symbole de trading
            timeframe: Timeframe (ex: "H1", "M15")
            count: Nombre de bougies

        Returns:
            DataFrame avec les données OHLC ou None
        """
        if not self.connected:
            self.logger.error("Not connected to MT5")
            return None

        try:
            # Convertir le timeframe
            mt5_timeframe = TradingConfig.TIMEFRAME_MAP.get(timeframe)
            if mt5_timeframe is None:
                self.logger.error(f"Invalid timeframe: {timeframe}")
                return None

            # Récupérer les données
            rates = mt5.copy_rates_from_pos(symbol, mt5_timeframe, 0, count)

            if rates is None or len(rates) == 0:
                self.logger.error(f"Failed to get rates for {symbol} {timeframe}")
                return None

            # Convertir en DataFrame
            df = pd.DataFrame(rates)
            df['time'] = pd.to_datetime(df['time'], unit='s')
            df.set_index('time', inplace=True)

            return df[['open', 'high', 'low', 'close', 'tick_volume']]

        except Exception as e:
            self.logger.error(f"Error getting rates: {e}")
            return None

    def get_symbol_info(self, symbol: str) -> Optional[Any]:
        """
        Récupère les informations d'un symbole

        Args:
            symbol: Symbole de trading

        Returns:
            Informations du symbole ou None
        """
        if not self.connected:
            self.logger.error("Not connected to MT5")
            return None

        try:
            symbol_info = mt5.symbol_info(symbol)
            if symbol_info is None:
                self.logger.error(f"Symbol {symbol} not found")
                return None

            # Sélectionner le symbole dans Market Watch
            if not symbol_info.visible:
                if not mt5.symbol_select(symbol, True):
                    self.logger.error(f"Failed to select {symbol}")
                    return None

            return symbol_info

        except Exception as e:
            self.logger.error(f"Error getting symbol info: {e}")
            return None

    def get_account_balance(self) -> float:
        """
        Récupère le solde du compte

        Returns:
            Solde du compte
        """
        if not self.connected:
            return 0.0

        account_info = mt5.account_info()
        if account_info is None:
            return 0.0

        return account_info.balance

    def get_account_equity(self) -> float:
        """
        Récupère l'équité du compte

        Returns:
            Équité du compte
        """
        if not self.connected:
            return 0.0

        account_info = mt5.account_info()
        if account_info is None:
            return 0.0

        return account_info.equity

    def calculate_lot_size(
        self,
        symbol: str,
        sl_points: float,
        risk_amount: float
    ) -> float:
        """
        Calcule la taille du lot selon le risque

        Args:
            symbol: Symbole de trading
            sl_points: Distance du SL en points
            risk_amount: Montant à risquer en devise du compte

        Returns:
            Taille du lot
        """
        try:
            symbol_info = self.get_symbol_info(symbol)
            if symbol_info is None:
                return 0.0

            # Valeur d'un point
            point_value = symbol_info.trade_contract_size * symbol_info.point

            # Calcul du lot
            if sl_points > 0 and point_value > 0:
                lot_size = risk_amount / (sl_points * point_value)

                # Arrondir au volume minimum
                lot_step = symbol_info.volume_step
                lot_size = round(lot_size / lot_step) * lot_step

                # Vérifier les limites
                lot_size = max(symbol_info.volume_min, min(lot_size, symbol_info.volume_max))

                return lot_size

            return 0.0

        except Exception as e:
            self.logger.error(f"Error calculating lot size: {e}")
            return 0.0

    def open_order(
        self,
        symbol: str,
        order_type: str,
        lot: float,
        sl: float,
        tp: float,
        comment: str = ""
    ) -> Optional[int]:
        """
        Ouvre un ordre au marché

        Args:
            symbol: Symbole de trading
            order_type: "BUY" ou "SELL"
            lot: Taille du lot
            sl: Stop Loss
            tp: Take Profit
            comment: Commentaire

        Returns:
            Ticket de l'ordre ou None
        """
        if not self.connected:
            self.logger.error("Not connected to MT5")
            return None

        try:
            symbol_info = self.get_symbol_info(symbol)
            if symbol_info is None:
                return None

            # Préparer la requête
            if order_type == "BUY":
                order_type_mt5 = mt5.ORDER_TYPE_BUY
                price = mt5.symbol_info_tick(symbol).ask
            elif order_type == "SELL":
                order_type_mt5 = mt5.ORDER_TYPE_SELL
                price = mt5.symbol_info_tick(symbol).bid
            else:
                self.logger.error(f"Invalid order type: {order_type}")
                return None

            request = {
                "action": mt5.TRADE_ACTION_DEAL,
                "symbol": symbol,
                "volume": lot,
                "type": order_type_mt5,
                "price": price,
                "sl": sl,
                "tp": tp,
                "magic": TradingConfig.MAGIC_NUMBER,
                "comment": comment,
                "type_time": mt5.ORDER_TIME_GTC,
                "type_filling": mt5.ORDER_FILLING_IOC,
            }

            # Envoyer l'ordre
            result = mt5.order_send(request)

            if result is None:
                self.logger.error(f"Order send failed: {mt5.last_error()}")
                return None

            if result.retcode != mt5.TRADE_RETCODE_DONE:
                self.logger.error(
                    f"Order failed: retcode={result.retcode}, "
                    f"comment={result.comment}"
                )
                return None

            self.logger.info(
                f"Order opened: {order_type} {lot} {symbol} @ {price}, "
                f"SL={sl}, TP={tp}, Ticket={result.order}"
            )
            return result.order

        except Exception as e:
            self.logger.error(f"Error opening order: {e}")
            return None

    def get_open_positions(self, symbol: Optional[str] = None) -> List[Any]:
        """
        Récupère les positions ouvertes

        Args:
            symbol: Filtre par symbole (optionnel)

        Returns:
            Liste des positions ouvertes
        """
        if not self.connected:
            return []

        try:
            if symbol:
                positions = mt5.positions_get(symbol=symbol)
            else:
                positions = mt5.positions_get()

            if positions is None:
                return []

            # Filtrer par magic number
            return [
                pos for pos in positions
                if pos.magic == TradingConfig.MAGIC_NUMBER
            ]

        except Exception as e:
            self.logger.error(f"Error getting positions: {e}")
            return []

    def get_today_deals(self) -> List[Any]:
        """
        Récupère les deals du jour

        Returns:
            Liste des deals du jour
        """
        if not self.connected:
            return []

        try:
            from_date = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
            to_date = datetime.now()

            deals = mt5.history_deals_get(from_date, to_date)

            if deals is None:
                return []

            # Filtrer par magic number
            return [
                deal for deal in deals
                if deal.magic == TradingConfig.MAGIC_NUMBER
            ]

        except Exception as e:
            self.logger.error(f"Error getting today's deals: {e}")
            return []

    def get_today_profit_loss(self) -> float:
        """
        Calcule le profit/perte du jour

        Returns:
            Profit/perte total du jour
        """
        deals = self.get_today_deals()
        total_pl = sum(deal.profit for deal in deals)
        return total_pl

    def close_position(self, ticket: int) -> bool:
        """
        Ferme une position

        Args:
            ticket: Ticket de la position

        Returns:
            True si fermée avec succès
        """
        if not self.connected:
            return False

        try:
            position = mt5.positions_get(ticket=ticket)
            if not position:
                self.logger.error(f"Position {ticket} not found")
                return False

            position = position[0]

            # Déterminer le type d'ordre de fermeture
            if position.type == mt5.ORDER_TYPE_BUY:
                order_type = mt5.ORDER_TYPE_SELL
                price = mt5.symbol_info_tick(position.symbol).bid
            else:
                order_type = mt5.ORDER_TYPE_BUY
                price = mt5.symbol_info_tick(position.symbol).ask

            request = {
                "action": mt5.TRADE_ACTION_DEAL,
                "symbol": position.symbol,
                "volume": position.volume,
                "type": order_type,
                "position": ticket,
                "price": price,
                "magic": TradingConfig.MAGIC_NUMBER,
                "comment": "Close by bot",
                "type_time": mt5.ORDER_TIME_GTC,
                "type_filling": mt5.ORDER_FILLING_IOC,
            }

            result = mt5.order_send(request)

            if result is None or result.retcode != mt5.TRADE_RETCODE_DONE:
                self.logger.error(f"Failed to close position {ticket}")
                return False

            self.logger.info(f"Position {ticket} closed")
            return True

        except Exception as e:
            self.logger.error(f"Error closing position: {e}")
            return False
