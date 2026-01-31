# 🌞 SolarEdge Phase Monitoring - Installation VM

## 🚀 Installation Rapide

1. **Installer les dépendances :**
   ```bash
   ./install.sh
   ```

2. **Configurer l'adresse IP :**
   Éditer `PhaseBalanceLongTerm.py` ligne 12 :
   ```python
   MODBUS_HOST = "192.168.0.143"  # Votre IP SolarEdge
   ```

3. **Démarrer le monitoring :**
   ```bash
   source monitoring_env/bin/activate
   ./start_monitoring.sh start
   ```

4. **Vérifier le statut :**
   ```bash
   ./start_monitoring.sh status
   ```

## 📊 Commandes Utiles

- `./start_monitoring.sh start` - Démarre le monitoring
- `./start_monitoring.sh stop` - Arrête le monitoring  
- `./start_monitoring.sh status` - Statut du monitoring
- `./start_monitoring.sh logs` - Logs en temps réel
- `./start_monitoring.sh analyze` - Analyse des données

## 📁 Fichiers Importants

- `PhaseBalanceLongTerm.py` - Monitoring principal
- `start_monitoring.sh` - Contrôle du service
- `analyze_phase_data.py` - Analyse des données
- `GUIDE_MONITORING.md` - Guide complet

## 🔧 Configuration

Modifiez ces paramètres dans `PhaseBalanceLongTerm.py` si nécessaire :
- `MODBUS_HOST` - IP de votre onduleur SolarEdge
- `UPDATE_INTERVAL` - Intervalle de mesure (défaut: 60s)
- `LOG_INTERVAL` - Intervalle de log (défaut: 300s)
