#!/bin/bash
echo "🔧 Installation du système de monitoring SolarEdge"
echo "=================================================="

# Vérifier Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 non trouvé. Installez Python3 d'abord."
    exit 1
fi

echo "✅ Python3 trouvé"

# Créer l'environnement virtuel
echo "📦 Création de l'environnement virtuel..."
python3 -m venv monitoring_env

# Activer l'environnement
source monitoring_env/bin/activate

# Installer les dépendances
echo "📥 Installation des dépendances..."
pip install --upgrade pip
pip install -r requirements.txt

echo "✅ Installation terminée!"
echo ""
echo "🚀 Pour démarrer le monitoring:"
echo "   source monitoring_env/bin/activate"
echo "   ./start_monitoring.sh start"
echo ""
echo "📖 Consultez GUIDE_MONITORING.md pour plus d'infos"
