#!/usr/bin/env python3
"""
SolarEdge Phase Balance Long-Term Monitor
Monitoring sur plusieurs jours avec logging et analyse statistique
"""

import time
import signal
import sys
import json
import csv
import os
from datetime import datetime, timedelta
from pathlib import Path
from pymodbus.client import ModbusTcpClient
import statistics

# Configuration Modbus
MODBUS_HOST = "192.168.0.143"
MODBUS_PORT = 1502
MODBUS_UNIT_ID = 1

# Configuration monitoring
UPDATE_INTERVAL = 60  # 1 minute pour monitoring long terme
LOG_INTERVAL = 300    # 5 minutes pour les logs détaillés
SUMMARY_INTERVAL = 3600  # 1 heure pour les résumés

# Dossiers de logs
LOG_DIR = Path("phase_balance_logs")
LOG_DIR.mkdir(exist_ok=True)

# Registres essentiels
REGISTERS = {
    'I_AC_CURRENT_A': 40072, 'I_AC_CURRENT_B': 40073, 'I_AC_CURRENT_C': 40074, 'I_AC_CURRENT_SF': 40075,
    'I_AC_VOLTAGE_AN': 40079, 'I_AC_VOLTAGE_BN': 40080, 'I_AC_VOLTAGE_CN': 40081, 'I_AC_VOLTAGE_SF': 40082,
    'M1_AC_CURRENT_A': 40191, 'M1_AC_CURRENT_B': 40192, 'M1_AC_CURRENT_C': 40193, 'M1_AC_CURRENT_SF': 40194,
    'M1_AC_VOLTAGE_AN': 40196, 'M1_AC_VOLTAGE_BN': 40197, 'M1_AC_VOLTAGE_CN': 40198, 'M1_AC_VOLTAGE_SF': 40203,
    'M1_AC_POWER_A': 40207, 'M1_AC_POWER_B': 40208, 'M1_AC_POWER_C': 40209, 'M1_AC_POWER_SF': 40210,
}

class PhaseBalanceLongTermMonitor:
    """Moniteur long terme avec logging et statistiques"""
    
    def __init__(self, host, port, unit_id):
        self.host = host
        self.port = port
        self.unit_id = unit_id
        self.client = None
        self.scale_factors = {}
        
        # Stockage des données
        self.data_buffer = []
        self.daily_stats = {}
        self.hourly_stats = {}
        
        # Fichiers de log
        today = datetime.now().strftime("%Y-%m-%d")
        self.csv_file = LOG_DIR / f"phase_balance_{today}.csv"
        self.stats_file = LOG_DIR / f"daily_stats_{today}.json"
        self.summary_file = LOG_DIR / "monitoring_summary.json"
        
        # Initialiser les fichiers CSV
        self.init_csv_log()
        
        # Dernières heures de log
        self.last_log_time = 0
        self.last_summary_time = 0
        self.start_time = time.time()
    
    def init_csv_log(self):
        """Initialise le fichier CSV avec les en-têtes"""
        if not self.csv_file.exists():
            with open(self.csv_file, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow([
                    'timestamp', 'datetime',
                    'phase_a_voltage', 'phase_b_voltage', 'phase_c_voltage',
                    'phase_a_production', 'phase_b_production', 'phase_c_production',
                    'phase_a_import', 'phase_b_import', 'phase_c_import',
                    'phase_a_consumption', 'phase_b_consumption', 'phase_c_consumption',
                    'total_production', 'total_import', 'total_consumption',
                    'avg_consumption', 'max_consumption', 'min_consumption',
                    'imbalance_pct', 'max_deviation'
                ])
    
    def connect(self):
        """Connexion Modbus avec retry"""
        max_retries = 3
        for attempt in range(max_retries):
            try:
                self.client = ModbusTcpClient(host=self.host, port=self.port)
                if self.client.connect():
                    return True
                time.sleep(2)
            except Exception as e:
                print(f"Tentative {attempt + 1}/{max_retries} échouée: {e}")
                time.sleep(5)
        return False
    
    def disconnect(self):
        """Déconnexion"""
        if self.client:
            self.client.close()
    
    def read_register(self, address, count=1):
        """Lecture registre avec gestion d'erreur"""
        try:
            result = self.client.read_holding_registers(address=address, count=count, device_id=self.unit_id)
            if result.isError():
                return None
            return result.registers
        except:
            return None
    
    def read_int16(self, address):
        """Lecture int16 signé"""
        registers = self.read_register(address, 1)
        if not registers:
            return None
        value = registers[0]
        if value > 32767:
            value = value - 65536
        return value
    
    def apply_scale_factor(self, value, scale_factor):
        """Application facteur d'échelle"""
        if scale_factor is None or value is None:
            return None
        return value * (10 ** scale_factor)
    
    def read_scale_factors(self):
        """Lecture facteurs d'échelle"""
        scale_registers = {
            'I_AC_CURRENT_SF': REGISTERS['I_AC_CURRENT_SF'],
            'I_AC_VOLTAGE_SF': REGISTERS['I_AC_VOLTAGE_SF'],
            'M1_AC_CURRENT_SF': REGISTERS['M1_AC_CURRENT_SF'],
            'M1_AC_VOLTAGE_SF': REGISTERS['M1_AC_VOLTAGE_SF'],
            'M1_AC_POWER_SF': REGISTERS['M1_AC_POWER_SF'],
        }
        
        for name, address in scale_registers.items():
            value = self.read_int16(address)
            if value is not None:
                self.scale_factors[name] = value
        
        return len(self.scale_factors) > 0
    
    def read_phase_data(self):
        """Lecture données complètes par phase"""
        data = {'timestamp': time.time(), 'datetime': datetime.now().isoformat(), 'phases': {}}
        
        # Lecture onduleur
        inv_current_sf = self.scale_factors.get('I_AC_CURRENT_SF', 0)
        inv_voltage_sf = self.scale_factors.get('I_AC_VOLTAGE_SF', 0)
        
        inv_currents = {}
        inv_voltages = {}
        
        for phase, reg in [('A', 'I_AC_CURRENT_A'), ('B', 'I_AC_CURRENT_B'), ('C', 'I_AC_CURRENT_C')]:
            reg_value = self.read_register(REGISTERS[reg], 1)
            if reg_value:
                current = self.apply_scale_factor(reg_value[0], inv_current_sf)
                if current is not None:
                    inv_currents[phase] = current
        
        for phase, reg in [('A', 'I_AC_VOLTAGE_AN'), ('B', 'I_AC_VOLTAGE_BN'), ('C', 'I_AC_VOLTAGE_CN')]:
            reg_value = self.read_register(REGISTERS[reg], 1)
            if reg_value:
                voltage = self.apply_scale_factor(reg_value[0], inv_voltage_sf)
                if voltage is not None:
                    inv_voltages[phase] = voltage
        
        # Lecture compteur
        meter_power_sf = self.scale_factors.get('M1_AC_POWER_SF', 0)
        meter_powers = {}
        
        for phase, reg in [('A', 'M1_AC_POWER_A'), ('B', 'M1_AC_POWER_B'), ('C', 'M1_AC_POWER_C')]:
            reg_value = self.read_int16(REGISTERS[reg])
            if reg_value is not None:
                power = self.apply_scale_factor(reg_value, meter_power_sf)
                if power is not None:
                    meter_powers[phase] = power / 1000  # kW
        
        # Calcul consommation réelle par phase
        consumptions = []
        total_production = 0
        total_import = 0
        total_consumption = 0
        
        for phase in ['A', 'B', 'C']:
            voltage = inv_voltages.get(phase, 0)
            current = inv_currents.get(phase, 0)
            production = (voltage * current) / 1000  # kW
            
            meter_power = meter_powers.get(phase, 0)
            grid_import = max(0, meter_power)  # Neutraliser export
            
            consumption = production + grid_import
            consumptions.append(consumption)
            
            total_production += production
            total_import += grid_import
            total_consumption += consumption
            
            data['phases'][phase] = {
                'voltage': voltage,
                'production': production,
                'import': grid_import,
                'consumption': consumption
            }
        
        # Statistiques d'équilibrage
        if consumptions and max(consumptions) > 0:
            avg_consumption = statistics.mean(consumptions)
            max_consumption = max(consumptions)
            min_consumption = min(consumptions)
            max_deviation = max_consumption - min_consumption
            imbalance_pct = (max_deviation / avg_consumption) * 100 if avg_consumption > 0 else 0
        else:
            avg_consumption = max_consumption = min_consumption = max_deviation = imbalance_pct = 0
        
        data.update({
            'total_production': total_production,
            'total_import': total_import,
            'total_consumption': total_consumption,
            'avg_consumption': avg_consumption,
            'max_consumption': max_consumption,
            'min_consumption': min_consumption,
            'max_deviation': max_deviation,
            'imbalance_pct': imbalance_pct
        })
        
        return data
    
    def log_to_csv(self, data):
        """Enregistre les données dans le CSV"""
        with open(self.csv_file, 'a', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([
                data['timestamp'], data['datetime'],
                data['phases']['A']['voltage'], data['phases']['B']['voltage'], data['phases']['C']['voltage'],
                data['phases']['A']['production'], data['phases']['B']['production'], data['phases']['C']['production'],
                data['phases']['A']['import'], data['phases']['B']['import'], data['phases']['C']['import'],
                data['phases']['A']['consumption'], data['phases']['B']['consumption'], data['phases']['C']['consumption'],
                data['total_production'], data['total_import'], data['total_consumption'],
                data['avg_consumption'], data['max_consumption'], data['min_consumption'],
                data['imbalance_pct'], data['max_deviation']
            ])
    
    def update_statistics(self, data):
        """Met à jour les statistiques horaires et journalières"""
        now = datetime.now()
        hour_key = now.strftime("%Y-%m-%d_%H")
        day_key = now.strftime("%Y-%m-%d")
        
        # Statistiques horaires
        if hour_key not in self.hourly_stats:
            self.hourly_stats[hour_key] = {
                'samples': 0,
                'phases': {'A': [], 'B': [], 'C': []},
                'imbalance': [],
                'total_consumption': []
            }
        
        hour_stats = self.hourly_stats[hour_key]
        hour_stats['samples'] += 1
        hour_stats['imbalance'].append(data['imbalance_pct'])
        hour_stats['total_consumption'].append(data['total_consumption'])
        
        for phase in ['A', 'B', 'C']:
            hour_stats['phases'][phase].append(data['phases'][phase]['consumption'])
        
        # Statistiques journalières
        if day_key not in self.daily_stats:
            self.daily_stats[day_key] = {
                'samples': 0,
                'phases': {'A': [], 'B': [], 'C': []},
                'imbalance': [],
                'total_consumption': [],
                'start_time': data['datetime'],
                'end_time': data['datetime']
            }
        
        day_stats = self.daily_stats[day_key]
        day_stats['samples'] += 1
        day_stats['end_time'] = data['datetime']
        day_stats['imbalance'].append(data['imbalance_pct'])
        day_stats['total_consumption'].append(data['total_consumption'])
        
        for phase in ['A', 'B', 'C']:
            day_stats['phases'][phase].append(data['phases'][phase]['consumption'])
    
    def save_daily_stats(self):
        """Sauvegarde les statistiques journalières"""
        stats_summary = {}
        
        for day, stats in self.daily_stats.items():
            if stats['samples'] > 0:
                phase_stats = {}
                for phase in ['A', 'B', 'C']:
                    if stats['phases'][phase]:
                        phase_stats[phase] = {
                            'avg': statistics.mean(stats['phases'][phase]),
                            'max': max(stats['phases'][phase]),
                            'min': min(stats['phases'][phase]),
                            'median': statistics.median(stats['phases'][phase])
                        }
                
                stats_summary[day] = {
                    'samples': stats['samples'],
                    'duration_hours': stats['samples'] * UPDATE_INTERVAL / 3600,
                    'start_time': stats['start_time'],
                    'end_time': stats['end_time'],
                    'phases': phase_stats,
                    'imbalance': {
                        'avg': statistics.mean(stats['imbalance']),
                        'max': max(stats['imbalance']),
                        'min': min(stats['imbalance'])
                    },
                    'total_consumption': {
                        'avg': statistics.mean(stats['total_consumption']),
                        'max': max(stats['total_consumption']),
                        'min': min(stats['total_consumption'])
                    }
                }
        
        with open(self.stats_file, 'w') as f:
            json.dump(stats_summary, f, indent=2)
    
    def display_live_data(self, data):
        """Affichage en temps réel simplifié"""
        timestamp = datetime.fromtimestamp(data['timestamp']).strftime("%H:%M:%S")
        
        print(f"\r⏰ {timestamp} | ", end="")
        for phase in ['A', 'B', 'C']:
            consumption = data['phases'][phase]['consumption']
            print(f"Phase {phase}: {consumption:.3f}kW | ", end="")
        
        print(f"Déséq: {data['imbalance_pct']:.1f}% | Total: {data['total_consumption']:.3f}kW", end="", flush=True)
    
    def display_summary(self):
        """Affiche un résumé périodique"""
        runtime = time.time() - self.start_time
        runtime_hours = runtime / 3600
        
        print(f"\n{'='*80}")
        print(f"📊 RÉSUMÉ MONITORING - {runtime_hours:.1f}h de fonctionnement")
        print(f"{'='*80}")
        
        if self.data_buffer:
            recent_data = self.data_buffer[-min(60, len(self.data_buffer)):]  # Dernière heure
            
            avg_imbalance = statistics.mean([d['imbalance_pct'] for d in recent_data])
            avg_total = statistics.mean([d['total_consumption'] for d in recent_data])
            
            print(f"Dernière heure:")
            print(f"  Déséquilibre moyen: {avg_imbalance:.1f}%")
            print(f"  Consommation moyenne: {avg_total:.3f} kW")
            
            for phase in ['A', 'B', 'C']:
                phase_consumptions = [d['phases'][phase]['consumption'] for d in recent_data]
                avg_phase = statistics.mean(phase_consumptions)
                print(f"  Phase {phase}: {avg_phase:.3f} kW")
        
        print(f"📁 Logs sauvés: {self.csv_file}")
        print(f"{'='*80}")


def main():
    """Fonction principale pour monitoring long terme"""
    print("📊 SOLAREDGE PHASE BALANCE - MONITORING LONG TERME")
    print("=" * 60)
    print(f"📡 Connexion: {MODBUS_HOST}:{MODBUS_PORT}")
    print(f"🔄 Intervalle: {UPDATE_INTERVAL}s")
    print(f"📁 Logs: {LOG_DIR}")
    print(f"💡 Monitoring optimisé pour plusieurs jours")
    print("=" * 60)
    
    monitor = PhaseBalanceLongTermMonitor(MODBUS_HOST, MODBUS_PORT, MODBUS_UNIT_ID)
    
    print("\n🔌 Connexion...")
    if not monitor.connect():
        print("❌ Connexion échouée")
        return
    
    print("✅ Connecté")
    
    print("📏 Configuration...")
    if not monitor.read_scale_factors():
        print("❌ Configuration échouée")
        monitor.disconnect()
        return
    
    print("✅ Configuration OK")
    print(f"\n🚀 Monitoring démarré - Ctrl+C pour arrêter")
    print("📊 Affichage temps réel:")
    
    try:
        while True:
            current_time = time.time()
            
            # Lecture des données
            data = monitor.read_phase_data()
            if data:
                # Affichage temps réel
                monitor.display_live_data(data)
                
                # Stockage en mémoire
                monitor.data_buffer.append(data)
                monitor.update_statistics(data)
                
                # Log détaillé périodique
                if current_time - monitor.last_log_time >= LOG_INTERVAL:
                    monitor.log_to_csv(data)
                    monitor.last_log_time = current_time
                
                # Résumé périodique
                if current_time - monitor.last_summary_time >= SUMMARY_INTERVAL:
                    monitor.display_summary()
                    monitor.save_daily_stats()
                    monitor.last_summary_time = current_time
                
                # Nettoyage du buffer (garder 24h)
                if len(monitor.data_buffer) > 1440:  # 24h à 1min d'intervalle
                    monitor.data_buffer = monitor.data_buffer[-1440:]
            
            time.sleep(UPDATE_INTERVAL)
            
    except KeyboardInterrupt:
        print(f"\n\n🛑 Arrêt du monitoring...")
        
        # Sauvegarde finale
        monitor.save_daily_stats()
        
        # Résumé final
        if monitor.data_buffer:
            print(f"\n📊 RÉSUMÉ FINAL:")
            print(f"Échantillons collectés: {len(monitor.data_buffer)}")
            print(f"Durée totale: {(time.time() - monitor.start_time) / 3600:.1f}h")
            
            total_imbalance = [d['imbalance_pct'] for d in monitor.data_buffer]
            if total_imbalance:
                print(f"Déséquilibre moyen: {statistics.mean(total_imbalance):.1f}%")
                print(f"Déséquilibre max: {max(total_imbalance):.1f}%")
        
        print(f"📁 Données sauvées dans: {LOG_DIR}")
        
    except Exception as e:
        print(f"\n❌ Erreur: {e}")
        monitor.save_daily_stats()
    finally:
        monitor.disconnect()
        print("👋 Monitoring arrêté")


if __name__ == "__main__":
    signal.signal(signal.SIGINT, lambda s, f: sys.exit(0))
    main()