# 📊 Guide Monitoring Long Terme des Phases SolarEdge

## 🎯 Objectif

Ce système de monitoring permet de surveiller l'équilibrage des phases de votre installation SolarEdge sur plusieurs jours/semaines pour :

- ✅ **Identifier les patterns de consommation** par phase
- ✅ **Détecter les déséquilibres récurrents** 
- ✅ **Optimiser la répartition des charges**
- ✅ **Valider l'efficacité des corrections**

## 🚀 Démarrage Rapide

### 1. Lancer le monitoring
```bash
./start_monitoring.sh start
```

### 2. Vérifier le statut
```bash
./start_monitoring.sh status
```

### 3. Voir les logs en temps réel
```bash
./start_monitoring.sh logs
```

### 4. Analyser les données
```bash
./start_monitoring.sh analyze
```

### 5. Arrêter le monitoring
```bash
./start_monitoring.sh stop
```

## 📁 Structure des Données

### Fichiers générés :
- `phase_balance_logs/phase_balance_YYYY-MM-DD.csv` - Données détaillées
- `phase_balance_logs/daily_stats_YYYY-MM-DD.json` - Statistiques journalières
- `monitoring.log` - Logs du processus
- `monitoring.pid` - PID du processus

### Données collectées (toutes les minutes) :
- **Tensions** par phase
- **Production** par phase (onduleur)
- **Import réseau** par phase (export neutralisé)
- **Consommation réelle** par phase
- **Statistiques d'équilibrage**

## 📊 Analyse des Données

### Métriques clés :
- **Déséquilibre (%)** : Écart entre phases / consommation moyenne
- **Consommation moyenne** par phase
- **Patterns horaires** de consommation
- **Tendances journalières**

### Seuils d'alerte :
- **< 10%** : ✅ Bien équilibré
- **10-20%** : ⚠️ Surveillance recommandée  
- **> 20%** : ❌ Action requise

## 🔧 Recommandations d'Usage

### Durée de monitoring recommandée :
- **Minimum 7 jours** - Identifier les patterns hebdomadaires
- **Idéal 2-4 semaines** - Capturer toutes les variations
- **Après modifications** - Valider l'efficacité (1-2 semaines)

### Périodes importantes à surveiller :
- **Heures de pointe** (18h-22h) - Consommation maximale
- **Week-end vs semaine** - Patterns différents
- **Saisons** - Chauffage/climatisation

### Actions correctives typiques :
1. **Déplacer des prises/éclairages** (0.1-0.5 kW)
2. **Rééquilibrer les circuits** (0.5-2 kW)
3. **Déplacer gros appareils** (2-5 kW)

## 📈 Interprétation des Résultats

### Exemple d'analyse :
```
Phase A: 2.5 kW moyenne (surchargée)
Phase B: 1.8 kW moyenne (équilibrée)  
Phase C: 1.2 kW moyenne (sous-utilisée)

Action: Déplacer 0.65 kW de A vers C
```

### Patterns typiques :
- **Matin** : Démarrage progressif
- **Midi** : Production solaire maximale
- **Soir** : Pic de consommation
- **Nuit** : Consommation de base

## 🛠️ Maintenance

### Vérifications régulières :
- **Espace disque** - Les logs s'accumulent
- **Connexion réseau** - Vérifier la stabilité
- **Sauvegarde** - Archiver les données importantes

### Nettoyage automatique :
Les logs sont automatiquement limités, mais vous pouvez :
```bash
# Archiver les anciens logs
tar -czf archive_$(date +%Y%m).tar.gz phase_balance_logs/*.csv

# Supprimer les logs > 30 jours
find phase_balance_logs -name "*.csv" -mtime +30 -delete
```

## 🔍 Dépannage

### Problèmes courants :

**Monitoring s'arrête :**
```bash
./start_monitoring.sh restart
```

**Pas de données :**
- Vérifier la connexion réseau à l'onduleur
- Vérifier l'IP dans `PhaseBalanceLongTerm.py`

**Déséquilibre constant :**
- Analyser les patterns horaires
- Identifier les gros consommateurs
- Planifier les modifications électriques

## 📊 Exemple de Rapport

```
📊 ANALYSE 7 JOURS - Phase Balance

Consommation moyenne:
  Phase A: 2.34 kW (🔴 +18% vs moyenne)
  Phase B: 1.98 kW (🟡 Équilibrée)  
  Phase C: 1.67 kW (🟢 -15% vs moyenne)

Déséquilibre moyen: 23.4%
Heures critiques: 19h-21h (35% déséquilibre)

RECOMMANDATIONS:
✅ Déplacer 0.33 kW de Phase A vers Phase C
✅ Focus sur les appareils du soir (19h-21h)
✅ Vérifier: éclairage, TV, électroménager
```

## 🎯 Objectifs d'Optimisation

### Cibles recommandées :
- **Déséquilibre < 15%** en moyenne
- **Pics < 25%** aux heures de pointe
- **Utilisation équilibrée** des 3 phases

### Bénéfices attendus :
- ✅ **Réduction des pertes** dans le neutre
- ✅ **Meilleure efficacité** énergétique
- ✅ **Conformité** aux normes électriques
- ✅ **Optimisation** de l'installation

---

**💡 Conseil :** Commencez par 1 semaine de monitoring pour identifier les patterns, puis effectuez les corrections et surveillez l'amélioration sur 2 semaines supplémentaires.