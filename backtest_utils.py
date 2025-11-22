"""
Utilitaires de backtesting pour la stratégie de trading
"""
import pandas as pd
import numpy as np
from datetime import datetime
from typing import Dict, List, Tuple, Optional
from config import TradingConfig
from strategy import BTCStrategy
from logger_utils import get_logger


class Trade:
    """Représente un trade dans le backtest"""

    def __init__(
        self,
        entry_time: datetime,
        entry_price: float,
        direction: str,
        lot_size: float,
        sl: float,
        tp: float
    ):
        self.entry_time = entry_time
        self.entry_price = entry_price
        self.direction = direction
        self.lot_size = lot_size
        self.sl = sl
        self.tp = tp
        self.exit_time: Optional[datetime] = None
        self.exit_price: Optional[float] = None
        self.profit: float = 0.0
        self.status: str = "OPEN"  # OPEN, WIN, LOSS

    def close(self, exit_time: datetime, exit_price: float) -> None:
        """Ferme le trade"""
        self.exit_time = exit_time
        self.exit_price = exit_price

        # Calculer le profit
        if self.direction == "BUY":
            self.profit = (exit_price - self.entry_price) * self.lot_size
        else:  # SELL
            self.profit = (self.entry_price - exit_price) * self.lot_size

        self.status = "WIN" if self.profit > 0 else "LOSS"


class Backtester:
    """Moteur de backtesting"""

    def __init__(self, mt5_client=None):
        """
        Initialise le backtester

        Args:
            mt5_client: Client MT5 (optionnel, pour récupérer les données)
        """
        self.mt5_client = mt5_client
        self.strategy = BTCStrategy()
        self.logger = get_logger()
        self.trades: List[Trade] = []

    def get_historical_data(
        self,
        symbol: str,
        timeframe: str,
        start_date: str,
        end_date: str
    ) -> Optional[pd.DataFrame]:
        """
        Récupère les données historiques

        Args:
            symbol: Symbole de trading
            timeframe: Timeframe
            start_date: Date de début (YYYY-MM-DD)
            end_date: Date de fin (YYYY-MM-DD)

        Returns:
            DataFrame avec les données historiques
        """
        if self.mt5_client is None:
            self.logger.error("MT5 client not available for historical data")
            return None

        try:
            # Pour simplifier, on récupère un grand nombre de bougies
            # Dans une vraie implémentation, on utiliserait copy_rates_range
            df = self.mt5_client.get_rates(symbol, timeframe, 10000)

            if df is None:
                return None

            # Filtrer par dates
            df = df.loc[start_date:end_date]

            return df

        except Exception as e:
            self.logger.error(f"Error getting historical data: {e}")
            return None

    def check_sl_tp_hit(
        self,
        trade: Trade,
        high: float,
        low: float
    ) -> Tuple[bool, Optional[float]]:
        """
        Vérifie si le SL ou TP est touché

        Args:
            trade: Trade ouvert
            high: Prix haut de la bougie
            low: Prix bas de la bougie

        Returns:
            Tuple (hit, exit_price)
        """
        if trade.direction == "BUY":
            # Vérifier SL
            if low <= trade.sl:
                return True, trade.sl
            # Vérifier TP
            if high >= trade.tp:
                return True, trade.tp
        else:  # SELL
            # Vérifier SL
            if high >= trade.sl:
                return True, trade.sl
            # Vérifier TP
            if low <= trade.tp:
                return True, trade.tp

        return False, None

    def run_backtest(
        self,
        symbol: str,
        start_date: str,
        end_date: str,
        initial_capital: float
    ) -> Dict:
        """
        Exécute le backtest

        Args:
            symbol: Symbole de trading
            start_date: Date de début
            end_date: Date de fin
            initial_capital: Capital initial

        Returns:
            Dictionnaire avec les résultats du backtest
        """
        self.logger.info(f"Starting backtest from {start_date} to {end_date}")
        self.trades = []

        try:
            # Récupérer les données
            df_h1 = self.get_historical_data(
                symbol,
                TradingConfig.TIMEFRAME_TREND,
                start_date,
                end_date
            )

            df_m15 = self.get_historical_data(
                symbol,
                TradingConfig.TIMEFRAME_ENTRY,
                start_date,
                end_date
            )

            if df_h1 is None or df_m15 is None:
                self.logger.error("Failed to get historical data")
                return {}

            # Ajouter les indicateurs
            df_h1 = self.strategy.add_indicators(df_h1)
            df_m15 = self.strategy.add_indicators(df_m15)

            capital = initial_capital
            open_trade: Optional[Trade] = None
            max_capital = capital
            min_capital = capital
            daily_trades = {}

            # Parcourir les bougies M15
            for i in range(TradingConfig.EMA_SLOW_PERIOD, len(df_m15)):
                current_time = df_m15.index[i]
                current_date = current_time.date()

                # Vérifier si un trade est ouvert
                if open_trade is not None:
                    # Vérifier SL/TP
                    hit, exit_price = self.check_sl_tp_hit(
                        open_trade,
                        df_m15['high'].iloc[i],
                        df_m15['low'].iloc[i]
                    )

                    if hit and exit_price is not None:
                        open_trade.close(current_time, exit_price)
                        self.trades.append(open_trade)
                        capital += open_trade.profit

                        # Mettre à jour les extremums
                        max_capital = max(max_capital, capital)
                        min_capital = min(min_capital, capital)

                        open_trade = None
                        continue

                # Si pas de trade ouvert, chercher un signal
                if open_trade is None:
                    # Vérifier les limites de trades par jour
                    if daily_trades.get(current_date, 0) >= TradingConfig.MAX_TRADES_PER_DAY:
                        continue

                    # Récupérer la fenêtre de données
                    df_h1_window = df_h1[:current_time].tail(TradingConfig.BARS_COUNT)
                    df_m15_window = df_m15[:current_time].tail(TradingConfig.BARS_COUNT)

                    # Générer le signal
                    signal, signal_data = self.strategy.get_signal(
                        df_h1_window,
                        df_m15_window
                    )

                    if signal in ["BUY", "SELL"]:
                        # Calculer SL/TP
                        entry_price = df_m15['close'].iloc[i]
                        atr = signal_data.get('atr', 0)

                        if atr > 0:
                            sl, tp = self.strategy.calculate_sl_tp(
                                signal,
                                entry_price,
                                atr
                            )

                            # Calculer la taille de position
                            risk_amount = capital * TradingConfig.RISK_PERCENT
                            sl_distance = abs(entry_price - sl)

                            if sl_distance > 0:
                                lot_size = risk_amount / sl_distance

                                # Créer le trade
                                open_trade = Trade(
                                    entry_time=current_time,
                                    entry_price=entry_price,
                                    direction=signal,
                                    lot_size=lot_size,
                                    sl=sl,
                                    tp=tp
                                )

                                # Incrémenter le compteur de trades du jour
                                daily_trades[current_date] = daily_trades.get(current_date, 0) + 1

            # Calculer les statistiques
            results = self.calculate_statistics(
                self.trades,
                initial_capital,
                capital,
                max_capital,
                min_capital
            )

            self.logger.info(
                f"Backtest completed - "
                f"Trades: {results['total_trades']}, "
                f"Winrate: {results['winrate']:.2f}%, "
                f"Final Capital: {capital:.2f}"
            )

            return results

        except Exception as e:
            self.logger.error(f"Error running backtest: {e}")
            return {}

    def calculate_statistics(
        self,
        trades: List[Trade],
        initial_capital: float,
        final_capital: float,
        max_capital: float,
        min_capital: float
    ) -> Dict:
        """
        Calcule les statistiques du backtest

        Args:
            trades: Liste des trades
            initial_capital: Capital initial
            final_capital: Capital final
            max_capital: Capital maximum atteint
            min_capital: Capital minimum atteint

        Returns:
            Dictionnaire avec les statistiques
        """
        if not trades:
            return {
                "total_trades": 0,
                "winning_trades": 0,
                "losing_trades": 0,
                "winrate": 0.0,
                "total_profit": 0.0,
                "total_loss": 0.0,
                "net_profit": 0.0,
                "profit_factor": 0.0,
                "max_drawdown": 0.0,
                "return_percent": 0.0,
            }

        winning_trades = [t for t in trades if t.status == "WIN"]
        losing_trades = [t for t in trades if t.status == "LOSS"]

        total_profit = sum(t.profit for t in winning_trades)
        total_loss = abs(sum(t.profit for t in losing_trades))

        profit_factor = total_profit / total_loss if total_loss > 0 else 0

        max_drawdown = ((max_capital - min_capital) / max_capital * 100) if max_capital > 0 else 0

        return {
            "total_trades": len(trades),
            "winning_trades": len(winning_trades),
            "losing_trades": len(losing_trades),
            "winrate": (len(winning_trades) / len(trades) * 100) if trades else 0,
            "total_profit": total_profit,
            "total_loss": total_loss,
            "net_profit": final_capital - initial_capital,
            "profit_factor": profit_factor,
            "max_drawdown": max_drawdown,
            "return_percent": ((final_capital - initial_capital) / initial_capital * 100) if initial_capital > 0 else 0,
        }

    def print_results(self, results: Dict) -> None:
        """
        Affiche les résultats du backtest

        Args:
            results: Résultats du backtest
        """
        print("\n" + "="*50)
        print("BACKTEST RESULTS")
        print("="*50)
        print(f"Total Trades: {results['total_trades']}")
        print(f"Winning Trades: {results['winning_trades']}")
        print(f"Losing Trades: {results['losing_trades']}")
        print(f"Winrate: {results['winrate']:.2f}%")
        print(f"Total Profit: {results['total_profit']:.2f}")
        print(f"Total Loss: {results['total_loss']:.2f}")
        print(f"Net Profit: {results['net_profit']:.2f}")
        print(f"Profit Factor: {results['profit_factor']:.2f}")
        print(f"Max Drawdown: {results['max_drawdown']:.2f}%")
        print(f"Return: {results['return_percent']:.2f}%")
        print("="*50 + "\n")
