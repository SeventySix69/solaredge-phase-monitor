#!/usr/bin/env python3
"""
Analyseur de données de monitoring des phases
Génère des rapports et graphiques à partir des logs
"""

import pandas as pd
import matplotlib.pyplot as plt
import json
from pathlib import Path
from datetime import datetime, timedelta
import statistics

LOG_DIR = Path("phase_balance_logs")

def load_daily_data(date_str=None):
    """Charge les données d'une journée spécifique"""
    if date_str is None:
        date_str = datetime.now().strftime("%Y-%m-%d")
    
    csv_file = LOG_DIR / f"phase_balance_{date_str}.csv"
    
    if not csv_file.exists():
        print(f"❌ Fichier non trouvé: {csv_file}")
        return None
    
    try:
        df = pd.read_csv(csv_file)
        df['datetime'] = pd.to_datetime(df['datetime'])
        return df
    except Exception as e:
        print(f"❌ Erreur lecture CSV: {e}")
        return None

def analyze_daily_patterns(df):
    """Analyse les patterns journaliers"""
    print("📊 ANALYSE DES PATTERNS JOURNALIERS")
    print("=" * 50)
    
    # Grouper par heure
    df['hour'] = df['datetime'].dt.hour
    hourly_stats = df.groupby('hour').agg({
        'phase_a_consumption': ['mean', 'max', 'min'],
        'phase_b_consumption': ['mean', 'max', 'min'],
        'phase_c_consumption': ['mean', 'max', 'min'],
        'imbalance_pct': ['mean', 'max', 'min'],
        'total_consumption': ['mean', 'max', 'min']
    }).round(3)
    
    print("\nConsommation moyenne par heure:")
    for hour in range(24):
        if hour in hourly_stats.index:
            stats = hourly_stats.loc[hour]
            print(f"{hour:2d}h: A={stats[('phase_a_consumption', 'mean')]:.3f} "
                  f"B={stats[('phase_b_consumption', 'mean')]:.3f} "
                  f"C={stats[('phase_c_consumption', 'mean')]:.3f} "
                  f"Déséq={stats[('imbalance_pct', 'mean')]:.1f}%")
    
    # Identifier les heures problématiques
    high_imbalance_hours = hourly_stats[hourly_stats[('imbalance_pct', 'mean')] > 30]
    if not high_imbalance_hours.empty:
        print(f"\n⚠️ Heures avec fort déséquilibre (>30%):")
        for hour in high_imbalance_hours.index:
            imbalance = high_imbalance_hours.loc[hour, ('imbalance_pct', 'mean')]
            print(f"  {hour}h: {imbalance:.1f}%")
    
    return hourly_stats

def generate_recommendations(df):
    """Génère des recommandations d'équilibrage"""
    print("\n🔧 RECOMMANDATIONS D'ÉQUILIBRAGE")
    print("=" * 50)
    
    # Analyse globale
    avg_consumptions = {
        'A': df['phase_a_consumption'].mean(),
        'B': df['phase_b_consumption'].mean(),
        'C': df['phase_c_consumption'].mean()
    }
    
    max_phase = max(avg_consumptions, key=avg_consumptions.get)
    min_phase = min(avg_consumptions, key=avg_consumptions.get)
    
    max_consumption = avg_consumptions[max_phase]
    min_consumption = avg_consumptions[min_phase]
    difference = max_consumption - min_consumption
    
    print(f"Consommation moyenne par phase:")
    for phase, consumption in avg_consumptions.items():
        status = "🔴" if phase == max_phase else "🟢" if phase == min_phase else "🟡"
        print(f"  Phase {phase}: {consumption:.3f} kW {status}")
    
    print(f"\nDéséquilibre: {difference:.3f} kW entre Phase {max_phase} et Phase {min_phase}")
    
    if difference > 0.1:  # Seuil de 100W
        power_to_move = difference / 2
        print(f"\n💡 ACTIONS RECOMMANDÉES:")
        print(f"   Déplacer ~{power_to_move:.3f} kW de la Phase {max_phase} vers la Phase {min_phase}")
        
        # Suggestions d'appareils
        print(f"\n🔌 Appareils suggérés à déplacer:")
        if power_to_move > 2:
            print(f"   • Chauffe-eau électrique (2-3 kW)")
        if power_to_move > 1:
            print(f"   • Lave-linge/lave-vaisselle (1-2 kW)")
        if power_to_move > 0.5:
            print(f"   • Plaques de cuisson (1-3 kW)")
        if power_to_move > 0.2:
            print(f"   • Éclairage/prises (0.2-1 kW)")
        
        # Analyse par période
        df['period'] = df['datetime'].dt.hour.apply(lambda x: 
            'Nuit' if 0 <= x < 6 else
            'Matin' if 6 <= x < 12 else
            'Après-midi' if 12 <= x < 18 else
            'Soir'
        )
        
        print(f"\n📅 Analyse par période:")
        for period in ['Matin', 'Après-midi', 'Soir', 'Nuit']:
            period_data = df[df['period'] == period]
            if not period_data.empty:
                period_imbalance = period_data['imbalance_pct'].mean()
                print(f"   {period}: Déséquilibre moyen {period_imbalance:.1f}%")
    else:
        print(f"\n✅ Phases bien équilibrées (différence < 100W)")

def create_graphs(df, date_str):
    """Crée des graphiques d'analyse"""
    fig, axes = plt.subplots(2, 2, figsize=(15, 10))
    fig.suptitle(f'Analyse Phase Balance - {date_str}', fontsize=16)
    
    # Graphique 1: Consommation par phase dans le temps
    axes[0,0].plot(df['datetime'], df['phase_a_consumption'], label='Phase A', color='red')
    axes[0,0].plot(df['datetime'], df['phase_b_consumption'], label='Phase B', color='blue')
    axes[0,0].plot(df['datetime'], df['phase_c_consumption'], label='Phase C', color='green')
    axes[0,0].set_title('Consommation par Phase')
    axes[0,0].set_ylabel('Consommation (kW)')
    axes[0,0].legend()
    axes[0,0].grid(True)
    
    # Graphique 2: Déséquilibre dans le temps
    axes[0,1].plot(df['datetime'], df['imbalance_pct'], color='orange')
    axes[0,1].axhline(y=20, color='red', linestyle='--', label='Seuil critique')
    axes[0,1].set_title('Déséquilibre des Phases')
    axes[0,1].set_ylabel('Déséquilibre (%)')
    axes[0,1].legend()
    axes[0,1].grid(True)
    
    # Graphique 3: Moyennes par heure
    df['hour'] = df['datetime'].dt.hour
    hourly_avg = df.groupby('hour')[['phase_a_consumption', 'phase_b_consumption', 'phase_c_consumption']].mean()
    
    axes[1,0].bar(hourly_avg.index - 0.2, hourly_avg['phase_a_consumption'], 0.2, label='Phase A', color='red', alpha=0.7)
    axes[1,0].bar(hourly_avg.index, hourly_avg['phase_b_consumption'], 0.2, label='Phase B', color='blue', alpha=0.7)
    axes[1,0].bar(hourly_avg.index + 0.2, hourly_avg['phase_c_consumption'], 0.2, label='Phase C', color='green', alpha=0.7)
    axes[1,0].set_title('Consommation Moyenne par Heure')
    axes[1,0].set_xlabel('Heure')
    axes[1,0].set_ylabel('Consommation (kW)')
    axes[1,0].legend()
    axes[1,0].grid(True)
    
    # Graphique 4: Distribution des déséquilibres
    axes[1,1].hist(df['imbalance_pct'], bins=20, color='orange', alpha=0.7, edgecolor='black')
    axes[1,1].axvline(df['imbalance_pct'].mean(), color='red', linestyle='--', label=f'Moyenne: {df["imbalance_pct"].mean():.1f}%')
    axes[1,1].set_title('Distribution des Déséquilibres')
    axes[1,1].set_xlabel('Déséquilibre (%)')
    axes[1,1].set_ylabel('Fréquence')
    axes[1,1].legend()
    axes[1,1].grid(True)
    
    plt.tight_layout()
    
    # Sauvegarder le graphique
    graph_file = LOG_DIR / f"analysis_{date_str}.png"
    plt.savefig(graph_file, dpi=300, bbox_inches='tight')
    print(f"📊 Graphique sauvé: {graph_file}")
    
    return fig

def main():
    """Fonction principale d'analyse"""
    print("📊 ANALYSEUR DE DONNÉES PHASE BALANCE")
    print("=" * 50)
    
    # Vérifier si le dossier existe
    if not LOG_DIR.exists():
        print(f"❌ Dossier de logs non trouvé: {LOG_DIR}")
        return
    
    # Lister les fichiers disponibles
    csv_files = list(LOG_DIR.glob("phase_balance_*.csv"))
    if not csv_files:
        print("❌ Aucun fichier de données trouvé")
        return
    
    print(f"📁 Fichiers disponibles:")
    for i, file in enumerate(csv_files):
        date_str = file.stem.replace("phase_balance_", "")
        print(f"  {i+1}. {date_str}")
    
    # Analyser le fichier le plus récent par défaut
    latest_file = max(csv_files, key=lambda x: x.stat().st_mtime)
    date_str = latest_file.stem.replace("phase_balance_", "")
    
    print(f"\n🔍 Analyse du fichier: {date_str}")
    
    # Charger les données
    df = load_daily_data(date_str)
    if df is None:
        return
    
    print(f"📊 {len(df)} échantillons chargés")
    print(f"⏰ Période: {df['datetime'].min()} à {df['datetime'].max()}")
    
    # Analyses
    hourly_stats = analyze_daily_patterns(df)
    generate_recommendations(df)
    
    # Créer les graphiques
    try:
        import matplotlib.pyplot as plt
        create_graphs(df, date_str)
        plt.show()
    except ImportError:
        print("\n📊 Pour générer les graphiques, installez matplotlib:")
        print("pip install matplotlib pandas")

if __name__ == "__main__":
    main()