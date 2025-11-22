# BTCUSD Trading Bot for MetaTrader 5

Bot de trading algorithmique professionnel pour BTCUSD sur MT5, utilisant une stratégie basée sur les EMA, RSI et ATR.

## 📋 Table des matières

- [Caractéristiques](#caractéristiques)
- [Architecture](#architecture)
- [Stratégie de trading](#stratégie-de-trading)
- [Gestion du risque](#gestion-du-risque)
- [Installation](#installation)
- [Configuration](#configuration)
- [Utilisation](#utilisation)
- [Backtesting](#backtesting)
- [Structure du projet](#structure-du-projet)
- [Logs](#logs)
- [Avertissements](#avertissements)

## ✨ Caractéristiques

- **Trading automatisé** : Connexion à MT5, analyse de marché et exécution automatique
- **Multi-timeframes** : Analyse H1 pour la tendance, M15 pour les entrées
- **Indicateurs techniques** : EMA50, EMA200, RSI14, ATR14 (calculs manuels)
- **Gestion du risque avancée** :
  - Risque de 0.5% par trade
  - Ratio risque/rendement de 2:1
  - Stop Loss basé sur l'ATR
  - Limite de trades quotidiens (5 max)
  - Limite de perte quotidienne (3% max)
- **Logging complet** : Toutes les actions sont enregistrées avec rotation de fichiers
- **Backtesting** : Test de la stratégie sur données historiques
- **Code professionnel** : Type hints, docstrings, architecture modulaire

## 🏗️ Architecture

```
.
├── main.py               # Point d'entrée principal
├── config.py             # Configuration centralisée
├── mt5_client.py         # Client MT5 (connexion, ordres, données)
├── strategy.py           # Logique de trading et indicateurs
├── risk_management.py    # Gestion du risque
├── trade_manager.py      # Gestionnaire de trades
├── logger_utils.py       # Utilitaires de logging
├── backtest_utils.py     # Backtesting
├── requirements.txt      # Dépendances Python
└── logs/                 # Fichiers de logs (auto-créé)
```

## 📊 Stratégie de trading

### Analyse de tendance (H1)

- **Marché haussier** : `close > EMA200` → Chercher uniquement des BUY
- **Marché baissier** : `close < EMA200` → Chercher uniquement des SELL

### Conditions d'entrée (M15)

#### Signal BUY
1. Tendance H1 haussière
2. `EMA50 > EMA200`
3. Prix proche de l'EMA50 (distance < ATR × 0.5)
4. `RSI > 30`

#### Signal SELL
1. Tendance H1 baissière
2. `EMA50 < EMA200`
3. Prix proche de l'EMA50 (distance < ATR × 0.5)
4. `RSI < 70`

### Stop Loss & Take Profit

- **SL** : `ATR × 2`
- **TP** : `SL × 2` (ratio 2:1)

## 🛡️ Gestion du risque

### Paramètres de risque

| Paramètre | Valeur |
|-----------|--------|
| Risque par trade | 0.5% du capital |
| Ratio Risque/Rendement | 2:1 |
| Multiplicateur ATR (SL) | 2.0 |
| Max trades simultanés | 1 |
| Max trades/jour | 5 |
| Max perte/jour | 3% |
| Horaires de trading | 00:00 - 23:00 UTC |

### Calcul de position

Le lot est calculé automatiquement selon :
```
Lot = (Capital × Risque%) / (Distance SL × Valeur du point)
```

## 🚀 Installation

### Prérequis

- Python 3.8+
- MetaTrader 5 installé
- Compte démo MT5 configuré

### Étapes

1. **Cloner le projet**
```bash
git clone <repository-url>
cd btcusd-trading-bot
```

2. **Installer les dépendances**
```bash
pip install -r requirements.txt
```

3. **Créer un fichier `.env`**
```bash
touch .env
```

## ⚙️ Configuration

### Variables d'environnement (.env)

Créez un fichier `.env` à la racine du projet avec vos identifiants MT5 :

```env
MT5_LOGIN=12345678
MT5_PASSWORD=VotreMotDePasse
MT5_SERVER=NomDuServeur-Demo
MT5_PATH=/chemin/vers/terminal64.exe
```

**Exemple pour Windows :**
```env
MT5_LOGIN=12345678
MT5_PASSWORD=MySecurePassword
MT5_SERVER=MetaQuotes-Demo
MT5_PATH=C:\Program Files\MetaTrader 5\terminal64.exe
```

**Exemple pour Linux/Mac (via Wine) :**
```env
MT5_LOGIN=12345678
MT5_PASSWORD=MySecurePassword
MT5_SERVER=MetaQuotes-Demo
MT5_PATH=
```

### Paramètres personnalisables (config.py)

Vous pouvez modifier les paramètres dans `config.py` :

```python
# Symbole
SYMBOL = "BTCUSD"

# Risque
RISK_PERCENT = 0.005  # 0.5%
ATR_MULTIPLIER = 2.0
RISK_REWARD_RATIO = 2.0

# Limites
MAX_TRADES_PER_DAY = 5
MAX_DAILY_LOSS_PERCENT = 0.03  # 3%

# Horaires (UTC)
TRADING_START_HOUR = 0
TRADING_END_HOUR = 23
```

## 💻 Utilisation

### Mode trading en direct

```bash
python main.py
```

Le bot va :
1. Se connecter à MT5
2. Afficher la configuration et le statut du compte
3. Entrer dans la boucle principale (toutes les 60 secondes) :
   - Récupérer les données H1 et M15
   - Calculer les indicateurs
   - Générer un signal
   - Vérifier les conditions de risque
   - Exécuter un trade si applicable
4. Logger toutes les actions

### Arrêter le bot

Appuyez sur `Ctrl+C` pour arrêter le bot proprement.

## 📈 Backtesting

### Exécuter un backtest

```bash
python main.py --backtest
```

### Configurer le backtest

Modifiez les paramètres dans `config.py` :

```python
BACKTEST_START_DATE = "2024-01-01"
BACKTEST_END_DATE = "2024-12-31"
BACKTEST_INITIAL_CAPITAL = 10000.0
```

### Résultats du backtest

Le backtest affiche :
- Nombre total de trades
- Nombre de trades gagnants/perdants
- Winrate (%)
- Profit total / Perte totale
- Profit net
- Profit factor
- Drawdown maximum
- Rendement (%)

**Exemple de sortie :**
```
==================================================
BACKTEST RESULTS
==================================================
Total Trades: 45
Winning Trades: 28
Losing Trades: 17
Winrate: 62.22%
Total Profit: 1250.50
Total Loss: 650.25
Net Profit: 600.25
Profit Factor: 1.92
Max Drawdown: 8.45%
Return: 6.00%
==================================================
```

## 📁 Structure du projet

### Modules principaux

#### `config.py`
Configuration centralisée de tous les paramètres du bot.

#### `mt5_client.py`
Interface avec MetaTrader 5 :
- Connexion/déconnexion
- Récupération de données OHLC
- Ouverture/fermeture d'ordres
- Informations de compte
- Calcul de lot size

#### `strategy.py`
Logique de trading :
- Calcul des indicateurs (EMA, RSI, ATR)
- Détection de tendance
- Génération de signaux
- Calcul SL/TP

#### `risk_management.py`
Gestion du risque :
- Calcul de position size
- Vérification des limites (trades/jour, perte/jour)
- Validation des horaires de trading
- Validation des paramètres de trade

#### `trade_manager.py`
Orchestration des trades :
- Traitement des signaux
- Exécution des trades
- Statut du portefeuille

#### `logger_utils.py`
Système de logging avec rotation de fichiers.

#### `backtest_utils.py`
Moteur de backtesting :
- Récupération de données historiques
- Simulation barre-par-barre
- Calcul de statistiques

## 📝 Logs

Les logs sont enregistrés dans `logs/trading_bot.log` avec rotation automatique.

### Niveaux de log

- **INFO** : Actions normales du bot
- **WARNING** : Avertissements (limites atteintes, etc.)
- **ERROR** : Erreurs (échec de connexion, erreurs de trade)

### Exemple de logs

```
2024-11-22 10:30:45 - TradingBot - INFO - Connected to MT5 - Account: 12345678, Balance: 10000.0
2024-11-22 10:30:46 - TradingBot - INFO - Portfolio Status - Balance: 10000.00, Equity: 10000.00
2024-11-22 10:31:00 - TradingBot - INFO - BUY signal - Trend: BULLISH, Close: 97500.00, RSI: 45.23
2024-11-22 10:31:01 - TradingBot - INFO - Opening BUY trade: Entry=97500.00, SL=97300.00, TP=97900.00
2024-11-22 10:31:02 - TradingBot - INFO - Trade opened successfully: Ticket=123456789
```

## ⚠️ Avertissements

### Risques

- **Trading à risque** : Le trading comporte des risques de perte en capital
- **Compte démo recommandé** : Testez toujours sur compte démo avant de passer en réel
- **Pas de garantie** : Aucune stratégie ne garantit des profits
- **Surveillance requise** : Surveillez le bot régulièrement

### Sécurité

- **Ne partagez jamais** vos identifiants MT5
- **Utilisez des mots de passe forts**
- **Gardez le fichier `.env` privé** (ajoutez-le au `.gitignore`)

### Limitations

- **Connexion MT5 requise** : Le bot nécessite une connexion active à MT5
- **Données de marché** : Assurez-vous que le symbole BTCUSD est disponible sur votre serveur
- **Spread** : Les spreads peuvent affecter les performances
- **Slippage** : Le prix d'exécution peut différer du prix théorique

## 🔧 Dépannage

### Problème de connexion MT5

**Erreur** : `MT5 initialize() failed`

**Solutions** :
1. Vérifiez que MT5 est installé et accessible
2. Sur Windows, spécifiez le chemin complet dans `MT5_PATH`
3. Sur Linux/Mac, installez MT5 via Wine

### Échec d'authentification

**Erreur** : `MT5 login failed`

**Solutions** :
1. Vérifiez vos identifiants dans le fichier `.env`
2. Assurez-vous que le serveur est correct
3. Vérifiez que votre compte démo est actif

### Symbole non trouvé

**Erreur** : `Symbol BTCUSD not found`

**Solutions** :
1. Vérifiez que BTCUSD est disponible sur votre broker
2. Ajoutez le symbole dans Market Watch sur MT5
3. Certains brokers utilisent `BTCUSD.m` ou d'autres variations

### Pas de données historiques

**Erreur** : `Failed to get rates`

**Solutions** :
1. Assurez-vous que MT5 a téléchargé l'historique
2. Synchronisez l'historique dans MT5
3. Vérifiez votre connexion internet

## 📄 Licence

Ce projet est fourni à des fins éducatives. Utilisez-le à vos propres risques.

## 🤝 Support

Pour toute question ou problème :
1. Vérifiez les logs dans `logs/trading_bot.log`
2. Consultez la documentation MT5
3. Testez d'abord sur compte démo

---

**Disclaimer** : Ce bot est fourni tel quel, sans garantie. Le trading comporte des risques significatifs de perte en capital. Utilisez uniquement des fonds que vous pouvez vous permettre de perdre.
