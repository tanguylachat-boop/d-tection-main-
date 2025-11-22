"""
Bot de trading MT5 pour BTCUSD
Point d'entrée principal

Usage:
    python main.py              # Mode trading en direct
    python main.py --backtest   # Mode backtest
"""
import sys
import time
import argparse
from datetime import datetime
from dotenv import load_dotenv

from config import TradingConfig
from logger_utils import setup_logger
from mt5_client import MT5Client
from strategy import BTCStrategy
from risk_management import RiskManager
from trade_manager import TradeManager
from backtest_utils import Backtester


def run_trading_bot():
    """Exécute le bot de trading en direct"""
    # Charger les variables d'environnement
    load_dotenv()

    # Initialiser le logger
    logger = setup_logger(
        name="TradingBot",
        log_file=TradingConfig.LOG_FILE,
        log_level=TradingConfig.LOG_LEVEL
    )

    logger.info("="*60)
    logger.info("BTCUSD TRADING BOT - STARTING")
    logger.info("="*60)

    # Valider la configuration
    if not TradingConfig.validate():
        logger.error("Invalid configuration. Please check your MT5 credentials.")
        logger.error("Set environment variables: MT5_LOGIN, MT5_PASSWORD, MT5_SERVER")
        return

    # Afficher la configuration
    logger.info("Configuration:")
    config_dict = TradingConfig.get_config_dict()
    for key, value in config_dict.items():
        logger.info(f"  {key}: {value}")

    # Initialiser les composants
    mt5_client = MT5Client()
    strategy = BTCStrategy()
    risk_manager = RiskManager(mt5_client)
    trade_manager = TradeManager(mt5_client, risk_manager, strategy)

    # Connexion à MT5
    logger.info("Connecting to MT5...")
    if not mt5_client.connect():
        logger.error("Failed to connect to MT5. Exiting.")
        return

    try:
        logger.info("Bot started successfully. Running main loop...")
        iteration = 0

        while True:
            iteration += 1
            logger.info(f"\n--- Iteration {iteration} - {datetime.now()} ---")

            try:
                # Afficher le statut du portefeuille
                trade_manager.log_status()

                # Traiter le signal de trading
                trade_opened = trade_manager.process_signal(TradingConfig.SYMBOL)

                if trade_opened:
                    logger.info("Trade successfully opened")
                else:
                    logger.info("No trade opened this iteration")

            except Exception as e:
                logger.error(f"Error in trading iteration: {e}")

            # Attendre avant la prochaine itération
            logger.info(f"Sleeping for {TradingConfig.LOOP_INTERVAL} seconds...")
            time.sleep(TradingConfig.LOOP_INTERVAL)

    except KeyboardInterrupt:
        logger.info("\nBot stopped by user (Ctrl+C)")

    except Exception as e:
        logger.error(f"Critical error in main loop: {e}")

    finally:
        # Déconnexion
        logger.info("Disconnecting from MT5...")
        mt5_client.disconnect()
        logger.info("Bot stopped.")
        logger.info("="*60)


def run_backtest():
    """Exécute un backtest de la stratégie"""
    # Charger les variables d'environnement
    load_dotenv()

    # Initialiser le logger
    logger = setup_logger(
        name="Backtester",
        log_file="logs/backtest.log",
        log_level="INFO"
    )

    logger.info("="*60)
    logger.info("BTCUSD STRATEGY BACKTEST")
    logger.info("="*60)

    # Initialiser MT5 pour récupérer les données
    mt5_client = MT5Client()

    logger.info("Connecting to MT5 for historical data...")
    if not mt5_client.connect():
        logger.error("Failed to connect to MT5. Cannot run backtest.")
        return

    try:
        # Créer le backtester
        backtester = Backtester(mt5_client)

        # Paramètres du backtest
        symbol = TradingConfig.SYMBOL
        start_date = TradingConfig.BACKTEST_START_DATE
        end_date = TradingConfig.BACKTEST_END_DATE
        initial_capital = TradingConfig.BACKTEST_INITIAL_CAPITAL

        logger.info(f"Running backtest on {symbol}")
        logger.info(f"Period: {start_date} to {end_date}")
        logger.info(f"Initial capital: ${initial_capital:,.2f}")

        # Exécuter le backtest
        results = backtester.run_backtest(
            symbol,
            start_date,
            end_date,
            initial_capital
        )

        if results:
            # Afficher les résultats
            backtester.print_results(results)
        else:
            logger.error("Backtest failed to produce results")

    except Exception as e:
        logger.error(f"Error during backtest: {e}")

    finally:
        mt5_client.disconnect()
        logger.info("="*60)


def main():
    """Point d'entrée principal"""
    parser = argparse.ArgumentParser(
        description="BTCUSD Trading Bot for MetaTrader 5"
    )
    parser.add_argument(
        '--backtest',
        action='store_true',
        help='Run backtest mode instead of live trading'
    )

    args = parser.parse_args()

    if args.backtest:
        run_backtest()
    else:
        run_trading_bot()


if __name__ == "__main__":
    main()
