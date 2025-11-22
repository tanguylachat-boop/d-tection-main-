"""
Stratégie de trading BTCUSD avec indicateurs techniques
"""
import pandas as pd
import numpy as np
from typing import Dict, Tuple, Optional
from config import TradingConfig
from logger_utils import get_logger


class TradingIndicators:
    """Calcul des indicateurs techniques"""

    @staticmethod
    def calculate_ema(data: pd.Series, period: int) -> pd.Series:
        """
        Calcule l'EMA (Exponential Moving Average)

        Args:
            data: Série de prix
            period: Période de l'EMA

        Returns:
            Série avec les valeurs de l'EMA
        """
        return data.ewm(span=period, adjust=False).mean()

    @staticmethod
    def calculate_rsi(data: pd.Series, period: int = 14) -> pd.Series:
        """
        Calcule le RSI (Relative Strength Index)

        Args:
            data: Série de prix
            period: Période du RSI

        Returns:
            Série avec les valeurs du RSI
        """
        delta = data.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()

        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))

        return rsi

    @staticmethod
    def calculate_atr(
        high: pd.Series,
        low: pd.Series,
        close: pd.Series,
        period: int = 14
    ) -> pd.Series:
        """
        Calcule l'ATR (Average True Range)

        Args:
            high: Série des prix hauts
            low: Série des prix bas
            close: Série des prix de clôture
            period: Période de l'ATR

        Returns:
            Série avec les valeurs de l'ATR
        """
        tr1 = high - low
        tr2 = abs(high - close.shift())
        tr3 = abs(low - close.shift())

        true_range = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        atr = true_range.rolling(window=period).mean()

        return atr


class BTCStrategy:
    """Stratégie de trading pour BTCUSD"""

    def __init__(self):
        """Initialise la stratégie"""
        self.logger = get_logger()
        self.indicators = TradingIndicators()

    def add_indicators(
        self,
        df: pd.DataFrame,
        ema_fast: int = 50,
        ema_slow: int = 200,
        rsi_period: int = 14,
        atr_period: int = 14
    ) -> pd.DataFrame:
        """
        Ajoute les indicateurs au DataFrame

        Args:
            df: DataFrame avec OHLC
            ema_fast: Période de l'EMA rapide
            ema_slow: Période de l'EMA lente
            rsi_period: Période du RSI
            atr_period: Période de l'ATR

        Returns:
            DataFrame avec indicateurs ajoutés
        """
        df = df.copy()

        # EMA
        df['ema_fast'] = self.indicators.calculate_ema(df['close'], ema_fast)
        df['ema_slow'] = self.indicators.calculate_ema(df['close'], ema_slow)

        # RSI
        df['rsi'] = self.indicators.calculate_rsi(df['close'], rsi_period)

        # ATR
        df['atr'] = self.indicators.calculate_atr(
            df['high'],
            df['low'],
            df['close'],
            atr_period
        )

        return df

    def get_trend(self, df_h1: pd.DataFrame) -> str:
        """
        Détermine la tendance sur H1

        Args:
            df_h1: DataFrame H1 avec indicateurs

        Returns:
            "BULLISH", "BEARISH" ou "NEUTRAL"
        """
        if df_h1.empty or len(df_h1) < TradingConfig.EMA_SLOW_PERIOD:
            return "NEUTRAL"

        # Dernière valeur
        close = df_h1['close'].iloc[-1]
        ema_200 = df_h1['ema_slow'].iloc[-1]

        if pd.isna(close) or pd.isna(ema_200):
            return "NEUTRAL"

        if close > ema_200:
            return "BULLISH"
        elif close < ema_200:
            return "BEARISH"
        else:
            return "NEUTRAL"

    def check_buy_conditions(self, df_m15: pd.DataFrame, trend: str) -> bool:
        """
        Vérifie les conditions d'achat

        Args:
            df_m15: DataFrame M15 avec indicateurs
            trend: Tendance H1

        Returns:
            True si conditions remplies
        """
        if df_m15.empty or len(df_m15) < TradingConfig.EMA_SLOW_PERIOD:
            return False

        # Tendance doit être haussière
        if trend != "BULLISH":
            return False

        # Dernières valeurs
        close = df_m15['close'].iloc[-1]
        ema_50 = df_m15['ema_fast'].iloc[-1]
        ema_200 = df_m15['ema_slow'].iloc[-1]
        rsi = df_m15['rsi'].iloc[-1]
        atr = df_m15['atr'].iloc[-1]

        # Vérifier les valeurs NaN
        if any(pd.isna(v) for v in [close, ema_50, ema_200, rsi, atr]):
            return False

        # Conditions BUY
        # 1. EMA50 > EMA200
        if ema_50 <= ema_200:
            return False

        # 2. Prix proche de l'EMA50 (distance < ATR * 0.5)
        distance = abs(close - ema_50)
        max_distance = atr * TradingConfig.EMA_DISTANCE_ATR_MULTIPLIER
        if distance >= max_distance:
            return False

        # 3. RSI > 30
        if rsi <= TradingConfig.RSI_OVERSOLD:
            return False

        return True

    def check_sell_conditions(self, df_m15: pd.DataFrame, trend: str) -> bool:
        """
        Vérifie les conditions de vente

        Args:
            df_m15: DataFrame M15 avec indicateurs
            trend: Tendance H1

        Returns:
            True si conditions remplies
        """
        if df_m15.empty or len(df_m15) < TradingConfig.EMA_SLOW_PERIOD:
            return False

        # Tendance doit être baissière
        if trend != "BEARISH":
            return False

        # Dernières valeurs
        close = df_m15['close'].iloc[-1]
        ema_50 = df_m15['ema_fast'].iloc[-1]
        ema_200 = df_m15['ema_slow'].iloc[-1]
        rsi = df_m15['rsi'].iloc[-1]
        atr = df_m15['atr'].iloc[-1]

        # Vérifier les valeurs NaN
        if any(pd.isna(v) for v in [close, ema_50, ema_200, rsi, atr]):
            return False

        # Conditions SELL
        # 1. EMA50 < EMA200
        if ema_50 >= ema_200:
            return False

        # 2. Prix proche de l'EMA50 (distance < ATR * 0.5)
        distance = abs(close - ema_50)
        max_distance = atr * TradingConfig.EMA_DISTANCE_ATR_MULTIPLIER
        if distance >= max_distance:
            return False

        # 3. RSI < 70
        if rsi >= TradingConfig.RSI_OVERBOUGHT:
            return False

        return True

    def get_signal(
        self,
        df_h1: pd.DataFrame,
        df_m15: pd.DataFrame
    ) -> Tuple[str, Dict]:
        """
        Génère un signal de trading

        Args:
            df_h1: DataFrame H1 avec indicateurs
            df_m15: DataFrame M15 avec indicateurs

        Returns:
            Tuple (signal, données) où signal = "BUY", "SELL" ou "NO_TRADE"
        """
        try:
            # Ajouter les indicateurs
            df_h1 = self.add_indicators(
                df_h1,
                TradingConfig.EMA_FAST_PERIOD,
                TradingConfig.EMA_SLOW_PERIOD,
                TradingConfig.RSI_PERIOD,
                TradingConfig.ATR_PERIOD
            )

            df_m15 = self.add_indicators(
                df_m15,
                TradingConfig.EMA_FAST_PERIOD,
                TradingConfig.EMA_SLOW_PERIOD,
                TradingConfig.RSI_PERIOD,
                TradingConfig.ATR_PERIOD
            )

            # Déterminer la tendance
            trend = self.get_trend(df_h1)

            # Préparer les données
            signal_data = {
                "trend": trend,
                "close": df_m15['close'].iloc[-1] if not df_m15.empty else 0,
                "ema_50": df_m15['ema_fast'].iloc[-1] if not df_m15.empty else 0,
                "ema_200": df_m15['ema_slow'].iloc[-1] if not df_m15.empty else 0,
                "rsi": df_m15['rsi'].iloc[-1] if not df_m15.empty else 0,
                "atr": df_m15['atr'].iloc[-1] if not df_m15.empty else 0,
            }

            # Vérifier les conditions
            if self.check_buy_conditions(df_m15, trend):
                self.logger.info(
                    f"BUY signal - Trend: {trend}, "
                    f"Close: {signal_data['close']:.2f}, "
                    f"EMA50: {signal_data['ema_50']:.2f}, "
                    f"RSI: {signal_data['rsi']:.2f}"
                )
                return "BUY", signal_data

            elif self.check_sell_conditions(df_m15, trend):
                self.logger.info(
                    f"SELL signal - Trend: {trend}, "
                    f"Close: {signal_data['close']:.2f}, "
                    f"EMA50: {signal_data['ema_50']:.2f}, "
                    f"RSI: {signal_data['rsi']:.2f}"
                )
                return "SELL", signal_data

            else:
                return "NO_TRADE", signal_data

        except Exception as e:
            self.logger.error(f"Error generating signal: {e}")
            return "NO_TRADE", {}

    def calculate_sl_tp(
        self,
        signal: str,
        entry_price: float,
        atr: float
    ) -> Tuple[float, float]:
        """
        Calcule le Stop Loss et Take Profit

        Args:
            signal: "BUY" ou "SELL"
            entry_price: Prix d'entrée
            atr: Valeur de l'ATR

        Returns:
            Tuple (sl, tp)
        """
        sl_distance = atr * TradingConfig.ATR_MULTIPLIER
        tp_distance = sl_distance * TradingConfig.RISK_REWARD_RATIO

        if signal == "BUY":
            sl = entry_price - sl_distance
            tp = entry_price + tp_distance
        elif signal == "SELL":
            sl = entry_price + sl_distance
            tp = entry_price - tp_distance
        else:
            sl = 0
            tp = 0

        return round(sl, 2), round(tp, 2)
