#!/bin/bash

echo "Script de démarrage pour monitoring long terme des phases. Peut tourner en arrière-plan pendant plusieurs jours"


# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG_FILE="$SCRIPT_DIR/monitoring.log"
PID_FILE="$SCRIPT_DIR/monitoring.pid"

# Fonction d'aide
show_help() {
    echo "🔧 SOLAREDGE PHASE MONITORING - Contrôle"
    echo "Usage: $0 [start|stop|status|restart|logs]"
    echo ""
    echo "Commandes:"
    echo "  start   - Démarre le monitoring en arrière-plan"
    echo "  stop    - Arrête le monitoring"
    echo "  status  - Affiche le statut"
    echo "  restart - Redémarre le monitoring"
    echo "  logs    - Affiche les logs en temps réel"
    echo "  analyze - Lance l'analyse des données"
}

# Fonction de démarrage
start_monitoring() {
    if [ -f "$PID_FILE" ] && kill -0 $(cat "$PID_FILE") 2>/dev/null; then
        echo "⚠️ Monitoring déjà en cours (PID: $(cat $PID_FILE))"
        return 1
    fi
    
    echo "🚀 Démarrage du monitoring..."
    
    # Activer l'environnement virtuel et démarrer
    cd "$SCRIPT_DIR"
    source monitoring_env/bin/activate
    
    nohup python3 PhaseBalanceLongTerm.py > "$LOG_FILE" 2>&1 &
    echo $! > "$PID_FILE"
    
    sleep 2
    
    if kill -0 $(cat "$PID_FILE") 2>/dev/null; then
        echo "✅ Monitoring démarré (PID: $(cat $PID_FILE))"
        echo "📁 Logs: $LOG_FILE"
        echo "📊 Données: $SCRIPT_DIR/phase_balance_logs/"
    else
        echo "❌ Échec du démarrage"
        rm -f "$PID_FILE"
        return 1
    fi
}

# Fonction d'arrêt
stop_monitoring() {
    if [ ! -f "$PID_FILE" ]; then
        echo "⚠️ Monitoring non démarré"
        return 1
    fi
    
    PID=$(cat "$PID_FILE")
    
    if kill -0 "$PID" 2>/dev/null; then
        echo "🛑 Arrêt du monitoring (PID: $PID)..."
        kill -TERM "$PID"
        
        # Attendre l'arrêt propre
        for i in {1..10}; do
            if ! kill -0 "$PID" 2>/dev/null; then
                break
            fi
            sleep 1
        done
        
        # Forcer l'arrêt si nécessaire
        if kill -0 "$PID" 2>/dev/null; then
            echo "⚠️ Arrêt forcé..."
            kill -KILL "$PID"
        fi
        
        rm -f "$PID_FILE"
        echo "✅ Monitoring arrêté"
    else
        echo "⚠️ Processus non trouvé, nettoyage du PID"
        rm -f "$PID_FILE"
    fi
}

# Fonction de statut
show_status() {
    if [ -f "$PID_FILE" ] && kill -0 $(cat "$PID_FILE") 2>/dev/null; then
        PID=$(cat "$PID_FILE")
        RUNTIME=$(ps -o etime= -p "$PID" | tr -d ' ')
        echo "✅ Monitoring actif (PID: $PID, Durée: $RUNTIME)"
        
        # Afficher les dernières données
        if [ -f "$LOG_FILE" ]; then
            echo "📊 Dernières données:"
            tail -3 "$LOG_FILE" | grep "Phase A:" | tail -1
        fi
        
        # Statistiques des fichiers de log
        LOG_DIR="$SCRIPT_DIR/phase_balance_logs"
        if [ -d "$LOG_DIR" ]; then
            CSV_COUNT=$(ls "$LOG_DIR"/*.csv 2>/dev/null | wc -l)
            echo "📁 Fichiers de données: $CSV_COUNT"
            
            if [ $CSV_COUNT -gt 0 ]; then
                LATEST_CSV=$(ls -t "$LOG_DIR"/*.csv | head -1)
                SAMPLE_COUNT=$(tail -n +2 "$LATEST_CSV" | wc -l)
                echo "📊 Échantillons aujourd'hui: $SAMPLE_COUNT"
            fi
        fi
    else
        echo "❌ Monitoring inactif"
        if [ -f "$PID_FILE" ]; then
            rm -f "$PID_FILE"
        fi
    fi
}

# Fonction d'affichage des logs
show_logs() {
    if [ -f "$LOG_FILE" ]; then
        echo "📊 Logs en temps réel (Ctrl+C pour quitter):"
        tail -f "$LOG_FILE"
    else
        echo "❌ Fichier de log non trouvé: $LOG_FILE"
    fi
}

# Fonction d'analyse
run_analysis() {
    echo "📊 Lancement de l'analyse des données..."
    cd "$SCRIPT_DIR"
    source monitoring_env/bin/activate
    python3 analyze_phase_data.py
}

# Traitement des arguments
case "${1:-help}" in
    start)
        start_monitoring
        ;;
    stop)
        stop_monitoring
        ;;
    status)
        show_status
        ;;
    restart)
        stop_monitoring
        sleep 2
        start_monitoring
        ;;
    logs)
        show_logs
        ;;
    analyze)
        run_analysis
        ;;
    help|--help|-h)
        show_help
        ;;
    *)
        echo "❌ Commande inconnue: $1"
        show_help
        exit 1
        ;;
esac
