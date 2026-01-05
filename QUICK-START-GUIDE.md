# 🚀 GUIDE DE DÉMARRAGE RAPIDE
## Agent IA Devis - LX Studio

---

## ⏱️ Temps d'installation : 30 minutes

---

## ÉTAPE 1 : PRÉREQUIS (10 min)

### 1.1 Créer un compte OpenAI
1. Allez sur https://platform.openai.com/signup
2. Créez un compte et ajoutez un moyen de paiement
3. Générez une API Key : https://platform.openai.com/api-keys
4. **Copiez et sauvegardez** cette clé (ex: `sk-proj-...`)

**Budget estimé** : ~30€/mois pour 100 devis

---

### 1.2 Configurer Gmail
1. Créez un compte Gmail dédié (ex: `devis@votre-entreprise.fr`)
2. Activez l'authentification à 2 facteurs
3. Créez un "App Password" :
   - Paramètres → Sécurité → Validation en deux étapes → Mots de passe des applications
   - Sélectionnez "Autre" et nommez-le "n8n"
   - **Copiez le mot de passe** (16 caractères)

---

### 1.3 Créer le Google Sheet de tracking
1. Créez un nouveau Google Sheet
2. Nommez-le : **"LX Studio - Tracking Devis"**
3. Renommez la première feuille en : **"Devis_Tracking"**
4. Créez les colonnes suivantes (ligne 1) :

| A | B | C | D | E | F | G | H | I | J | K | L |
|---|---|---|---|---|---|---|---|---|---|---|---|
| quote_number | date_created | client_name | company | email | phone | amount_ttc | status | last_contact | followup_count | score | notes |

5. **Copiez l'ID du Google Sheet** depuis l'URL :
   ```
   https://docs.google.com/spreadsheets/d/[COPIEZ_CETTE_PARTIE]/edit
   ```

---

## ÉTAPE 2 : INSTALLATION N8N (5 min)

### Option A : Cloud n8n (recommandé pour débuter)
1. Créez un compte sur https://n8n.io/cloud
2. Choisissez le plan Starter (19€/mois)
3. Connectez-vous à votre instance

### Option B : Auto-hébergé (Docker)
```bash
docker run -d --name n8n \
  -p 5678:5678 \
  -v ~/.n8n:/home/node/.n8n \
  n8nio/n8n
```
Puis accédez à http://localhost:5678

---

## ÉTAPE 3 : CONFIGURATION DES CREDENTIALS (10 min)

### 3.1 OpenAI
1. Dans n8n, allez dans **Settings → Credentials**
2. Cliquez sur **"New Credential"**
3. Cherchez et sélectionnez **"OpenAI"**
4. Collez votre API Key
5. Nommez-la : **"OpenAI Account"**
6. Cliquez sur **"Save"**

---

### 3.2 Gmail
1. **New Credential** → **"Gmail OAuth2 API"**
2. Pour simplifier, utilisez **"Service Account"** :
   - Allez sur https://console.cloud.google.com/
   - Créez un projet → Activez Gmail API
   - Créez un Service Account
   - Téléchargez le fichier JSON
   - Collez le contenu dans n8n
3. Nommez : **"Gmail Account"**
4. **Save**

**Alternative rapide** : Utilisez "SMTP" à la place de Gmail OAuth2
- Host : `smtp.gmail.com`
- Port : `587`
- User : votre email Gmail
- Password : le App Password créé à l'étape 1.2

---

### 3.3 Google Sheets
1. **New Credential** → **"Google Sheets OAuth2 API"**
2. Même procédure que Gmail (Service Account recommandé)
3. Nommez : **"Google Sheets Account"**
4. **Save**

---

### 3.4 Variables d'environnement
1. Dans n8n, allez dans **Settings → Variables**
2. Ajoutez :
   - **Nom** : `GOOGLE_SHEETS_ID`
   - **Valeur** : L'ID copié à l'étape 1.3
   - **Type** : `String`

---

## ÉTAPE 4 : IMPORT DU WORKFLOW (2 min)

1. Dans n8n, cliquez sur **"+ Workflow"**
2. En haut à droite, cliquez sur **"⋮"** → **"Import from File"**
3. Sélectionnez le fichier : **`n8n-workflow-lxstudio-devis-ia.json`**
4. Le workflow apparaît avec tous les nodes

---

## ÉTAPE 5 : CONFIGURATION DES NODES (5 min)

### 5.1 Vérifier les credentials
Parcourez chaque node et vérifiez que les credentials sont bien assignées :
- Tous les nodes **"OpenAI"** → OpenAI Account
- Tous les nodes **"Gmail"** → Gmail Account
- Tous les nodes **"Google Sheets"** → Google Sheets Account

### 5.2 Configurer l'email interne (optionnel)
Si vous voulez recevoir des notifications, cherchez les nodes qui envoient à `equipe@lxstudio.fr` et remplacez par votre email.

---

## ÉTAPE 6 : PREMIER TEST (3 min)

### 6.1 Activer le workflow
1. En haut à droite, basculez le switch sur **"Active"**
2. Le workflow est maintenant en écoute

### 6.2 Tester avec le Manual Trigger
1. Cliquez sur le node **"Webhook Trigger"**
2. Cliquez sur **"Execute Node"**
3. Dans l'onglet **"Test"**, collez ces données :

```json
{
  "client_name": "Marie Durand",
  "client_email": "votre-email-test@gmail.com",
  "client_phone": "+33612345678",
  "company_name": "Durand Services",
  "project_description": "Création d'un site web vitrine pour présenter nos services de plomberie. Nous voulons quelque chose de moderne et facile à mettre à jour.",
  "services_requested": "Design, développement, hébergement",
  "budget_range": "2000-3500€",
  "deadline": "2 mois"
}
```

4. Remplacez `votre-email-test@gmail.com` par votre vraie adresse
5. Cliquez sur **"Execute"**
6. Regardez l'exécution se dérouler node par node
7. **Vérifiez votre boîte mail** : vous devriez recevoir le devis !

---

## ÉTAPE 7 : UTILISATION EN PRODUCTION

### 7.1 Récupérer l'URL du webhook
1. Cliquez sur le node **"Webhook Trigger"**
2. Copiez l'URL de production (ex: `https://votre-instance.app.n8n.cloud/webhook/quote-automation`)

### 7.2 Intégrer sur votre site
Créez un formulaire sur votre site qui envoie les données au webhook :

```html
<form id="quote-form">
  <input name="client_name" placeholder="Nom complet" required>
  <input name="client_email" type="email" placeholder="Email" required>
  <input name="client_phone" placeholder="Téléphone">
  <input name="company_name" placeholder="Société">
  <textarea name="project_description" placeholder="Décrivez votre projet" required></textarea>
  <input name="services_requested" placeholder="Services souhaités">
  <input name="budget_range" placeholder="Budget (ex: 3000-5000€)">
  <input name="deadline" placeholder="Délai souhaité">
  <button type="submit">Demander un devis</button>
</form>

<script>
document.getElementById('quote-form').addEventListener('submit', async (e) => {
  e.preventDefault();
  const formData = new FormData(e.target);
  const data = Object.fromEntries(formData);

  await fetch('VOTRE_URL_WEBHOOK_ICI', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': 'Bearer VOTRE_CLE_API'  // Optionnel : sécurité
    },
    body: JSON.stringify(data)
  });

  alert('Votre demande a été envoyée ! Vous recevrez un devis sous peu.');
  e.target.reset();
});
</script>
```

---

## 📊 TABLEAU DE BORD

Votre Google Sheet est maintenant votre tableau de bord en temps réel :

| Colonne | Signification |
|---------|---------------|
| **quote_number** | Numéro unique du devis (LXS-20250105-123) |
| **status** | envoyé / relance_1 / relance_2 / perdu / signé |
| **score** | chaud / tiède / froid |
| **followup_count** | Nombre de relances effectuées |

**Conseil** : Créez des filtres et graphiques pour suivre vos KPIs !

---

## ⚙️ PERSONNALISATION

### Modifier les tarifs
Dans le node **"Génération Devis IA"**, éditez le prompt système pour ajuster :
- Taux horaire de base : `60€/h` → votre tarif
- Coefficients de complexité
- Conditions de paiement

### Modifier les délais de relance
- **J+3** : Node "Wait 3 Jours" → changez en `2` ou `4` jours
- Idem pour les autres relances (à ajouter selon la doc complète)

### Changer le ton des emails
Éditez les prompts dans les nodes **"Génération Email IA"** et **"Génération Relance X"**.

---

## 🔐 SÉCURITÉ

### Protéger votre webhook
1. Dans le node **"Webhook Trigger"**, activez **"Header Auth"**
2. Ajoutez un header personnalisé :
   - Name : `X-API-Key`
   - Value : Générez un token aléatoire (ex: `lxstudio_A9k3Jm2Pq8`)
3. Dans vos appels au webhook, ajoutez :
   ```javascript
   headers: { 'X-API-Key': 'lxstudio_A9k3Jm2Pq8' }
   ```

---

## 🐛 DÉPANNAGE

### "L'IA ne répond pas"
- Vérifiez votre crédit OpenAI : https://platform.openai.com/usage
- Vérifiez que la clé API est valide

### "Les emails ne partent pas"
- Vérifiez Gmail App Password
- Testez avec un SMTP classique d'abord
- Vérifiez les quotas Gmail (500 emails/jour)

### "Le Google Sheet ne se remplit pas"
- Vérifiez que le nom de la feuille est exactement **"Devis_Tracking"**
- Vérifiez que les colonnes sont bien nommées (sensible à la casse)
- Vérifiez les permissions du Service Account

### "Le workflow s'arrête sur un node"
- Cliquez sur le node en erreur
- Lisez le message d'erreur dans l'onglet **"Error"**
- Vérifiez les credentials associées

---

## 📈 PROCHAINES ÉTAPES

### Extensions recommandées (dans l'ordre)
1. **Génération PDF** : Installer un node PDF pour avoir de vrais devis PDF
2. **Relances 2 et 3** : Ajouter les nodes J+7 et J+14 (voir doc complète)
3. **Signature électronique** : Intégrer Yousign ou DocuSign
4. **Notifications Slack** : Être alerté en temps réel des leads chauds
5. **CRM Sync** : Connecter à votre CRM existant

### Formation recommandée
- Regardez les tutoriels n8n : https://academy.n8n.io/
- Apprenez les expressions n8n : https://docs.n8n.io/code/expressions/

---

## 💡 CONSEILS PRO

### Testez en BOUCLE
Avant de mettre en production, testez 10 scénarios différents :
- Budget trop bas
- Demande floue
- Projet complexe
- Email invalide
- Etc.

### Surveillez les exécutions
Dans n8n → **Executions**, vous voyez tous les workflows exécutés. Vérifiez régulièrement qu'il n'y a pas d'erreurs.

### Optimisez vos prompts
Après 1 mois, analysez les devis générés :
- Les prix sont-ils cohérents ?
- Le ton est-il adapté ?
- Les clients posent-ils souvent les mêmes questions ?

Ajustez les prompts en conséquence.

---

## 🆘 SUPPORT

### Documentation complète
Consultez **`n8n-workflow-conception.md`** pour :
- Architecture détaillée
- Tous les prompts
- Extensions avancées
- Logique business

### Ressources
- Documentation n8n : https://docs.n8n.io/
- Forum n8n : https://community.n8n.io/
- OpenAI API : https://platform.openai.com/docs

---

## ✅ CHECKLIST FINALE

Avant de déclarer "C'est prêt !" :

- [ ] OpenAI API Key configurée et testée
- [ ] Gmail / SMTP fonctionnel (email de test reçu)
- [ ] Google Sheet créé avec bonnes colonnes
- [ ] Workflow importé dans n8n
- [ ] Toutes les credentials assignées
- [ ] Test manuel réussi (email reçu)
- [ ] Webhook sécurisé (Header Auth)
- [ ] Formulaire site web connecté au webhook
- [ ] Test bout-en-bout depuis le formulaire
- [ ] Tableau de bord Google Sheet fonctionnel
- [ ] Plan de surveillance des exécutions défini

---

🎉 **Félicitations ! Votre Agent IA Devis est opérationnel.**

Vous allez maintenant pouvoir :
- Répondre aux demandes de devis en **< 1 heure**
- Ne plus jamais oublier de relancer un prospect
- Avoir une **vision claire** de votre pipeline de ventes
- **Convertir plus** grâce au suivi systématique

**Prochaine étape** : Analysez vos KPIs après 1 mois et optimisez !

---

*Guide créé par Claude (Sonnet 4.5) pour LX Studio*
*Version 1.0 - Janvier 2025*
