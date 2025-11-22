# Guide de démarrage rapide - BTCUSD Trading Bot

## Installation en 5 minutes

### 1. Installer les dépendances

```bash
pip install -r requirements.txt
```

### 2. Configurer les identifiants MT5

Créez un fichier `.env` à la racine :

```bash
cp .env.example .env
```

Éditez `.env` et remplissez vos identifiants :

```env
MT5_LOGIN=VotreNuméroDeCompte
MT5_PASSWORD=VotreMotDePasse
MT5_SERVER=NomDuServeur-Demo
MT5_PATH=
```

### 3. Lancer le bot

**Mode trading en direct :**
```bash
python main.py
```

**Mode backtest :**
```bash
python main.py --backtest
```

### 4. Arrêter le bot

Appuyez sur `Ctrl+C`

## Vérification rapide

### Test de connexion

```python
from dotenv import load_dotenv
from mt5_client import MT5Client

load_dotenv()
client = MT5Client()
if client.connect():
    print("✅ Connexion MT5 réussie !")
    print(f"Balance: {client.get_account_balance()}")
    client.disconnect()
else:
    print("❌ Échec de connexion")
```

## Configuration minimale

Les paramètres par défaut sont optimisés pour BTCUSD. Vous pouvez ajuster dans `config.py` :

```python
# Risque par trade (défaut: 0.5%)
RISK_PERCENT = 0.005

# Ratio risque/rendement (défaut: 2:1)
RISK_REWARD_RATIO = 2.0

# Max trades par jour (défaut: 5)
MAX_TRADES_PER_DAY = 5
```

## Commandes utiles

### Voir les logs en temps réel
```bash
tail -f logs/trading_bot.log
```

### Nettoyer les logs
```bash
rm -rf logs/*.log*
```

### Tester la stratégie sur 2024
```bash
# Modifier dans config.py :
# BACKTEST_START_DATE = "2024-01-01"
# BACKTEST_END_DATE = "2024-12-31"

python main.py --backtest
```

## Troubleshooting rapide

| Problème | Solution |
|----------|----------|
| `MT5 initialize() failed` | Vérifiez que MT5 est installé |
| `MT5 login failed` | Vérifiez vos identifiants dans `.env` |
| `Symbol BTCUSD not found` | Ajoutez BTCUSD dans Market Watch MT5 |
| Pas de signal | Normal, la stratégie est sélective |

## Prochaines étapes

1. ✅ Testez sur compte **DÉMO** pendant au moins 1 mois
2. ✅ Analysez les performances dans les logs
3. ✅ Lancez un backtest sur plusieurs années
4. ✅ Ajustez les paramètres si nécessaire
5. ⚠️ **Ne passez en réel qu'après validation complète**

---

Pour plus de détails, consultez [README.md](README.md)
