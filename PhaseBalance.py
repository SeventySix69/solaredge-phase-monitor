#!/usr/bin/env python3
"""
SolarEdge Phase Balance Monitor - Affichage simplifié pour équilibrage des phases
"""

import time
import signal
import sys
from datetime import datetime
from pymodbus.client import ModbusTcpClient

# Configuration Modbus
MODBUS_HOST = "192.168.0.143"
MODBUS_PORT = 1502
MODBUS_UNIT_ID = 1

# Registres essentiels pour l'équilibrage
REGISTERS = {
    # Onduleur - Courants par phase
    'I_AC_CURRENT_A': 40072,
    'I_AC_CURRENT_B': 40073,
    'I_AC_CURRENT_C': 40074,
    'I_AC_CURRENT_SF': 40075,
    
    # Onduleur - Tensions par phase
    'I_AC_VOLTAGE_AN': 40079,
    'I_AC_VOLTAGE_BN': 40080,
    'I_AC_VOLTAGE_CN': 40081,
    'I_AC_VOLTAGE_SF': 40082,
    
    # Compteur - Courants par phase
    'M1_AC_CURRENT_A': 40191,
    'M1_AC_CURRENT_B': 40192,
    'M1_AC_CURRENT_C': 40193,
    'M1_AC_CURRENT_SF': 40194,
    
    # Compteur - Tensions par phase
    'M1_AC_VOLTAGE_AN': 40196,
    'M1_AC_VOLTAGE_BN': 40197,
    'M1_AC_VOLTAGE_CN': 40198,
    'M1_AC_VOLTAGE_SF': 40203,
    
    # Compteur - Puissances par phase
    'M1_AC_POWER_A': 40207,
    'M1_AC_POWER_B': 40208,
    'M1_AC_POWER_C': 40209,
    'M1_AC_POWER_SF': 40210,
}

UPDATE_INTERVAL = 5  # Mise à jour plus rapide pour l'équilibrage

class PhaseBalanceMonitor:
    """Moniteur simplifié pour équilibrage des phases"""
    
    def __init__(self, host, port, unit_id):
        self.host = host
        self.port = port
        self.unit_id = unit_id
        self.client = None
        self.scale_factors = {}
    
    def connect(self):
        """Connexion Modbus"""
        self.client = ModbusTcpClient(host=self.host, port=self.port)
        return self.client.connect()
    
    def disconnect(self):
        """Déconnexion"""
        if self.client:
            self.client.close()
    
    def read_register(self, address, count=1):
        """Lecture registre Modbus"""
        try:
            result = self.client.read_holding_registers(
                address=address, 
                count=count, 
                device_id=self.unit_id
            )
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
        """Lecture facteurs d'échelle essentiels"""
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
    
    def read_phase_consumption(self):
        """Lecture consommation par phase"""
        data = {'phases': {}}
        
        # Lecture onduleur (production)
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
        
        # Lecture compteur (réseau)
        meter_current_sf = self.scale_factors.get('M1_AC_CURRENT_SF', 0)
        meter_voltage_sf = self.scale_factors.get('M1_AC_VOLTAGE_SF', 0)
        meter_power_sf = self.scale_factors.get('M1_AC_POWER_SF', 0)
        
        meter_powers = {}
        
        for phase, reg in [('A', 'M1_AC_POWER_A'), ('B', 'M1_AC_POWER_B'), ('C', 'M1_AC_POWER_C')]:
            reg_value = self.read_int16(REGISTERS[reg])
            if reg_value is not None:
                power = self.apply_scale_factor(reg_value, meter_power_sf)
                if power is not None:
                    meter_powers[phase] = power / 1000  # kW
        
        # Calcul consommation réelle par phase (neutralisation de l'export)
        for phase in ['A', 'B', 'C']:
            inv_voltage = inv_voltages.get(phase, 0)
            inv_current = inv_currents.get(phase, 0)
            inv_power = (inv_voltage * inv_current) / 1000  # kW
            
            meter_power = meter_powers.get(phase, 0)
            
            # Neutraliser l'export : si meter_power < 0 (export), on le met à 0
            # Consommation réelle = Production + Import seulement
            grid_import = max(0, meter_power)  # Garde seulement l'import (valeurs positives)
            
            consumption = inv_power + grid_import
            
            data['phases'][phase] = {
                'voltage': inv_voltage,
                'production': inv_power,
                'grid': meter_power,  # Garde la valeur originale pour l'affichage
                'grid_import': grid_import,  # Import seulement
                'consumption': consumption  # Consommation réelle
            }
        
        return data


def display_phase_balance(data):
    """Affichage simplifié pour équilibrage - Consommation réelle seulement"""
    timestamp = datetime.now().strftime("%H:%M:%S")
    
    print(f"\n{'='*75}")
    print(f"{'⚖️  CONSOMMATION RÉELLE PAR PHASE':^75}")
    print(f"{'='*75}")
    print(f"⏰ {timestamp}")
    print(f"{'='*75}")
    
    # Tableau principal
    print(f"{'Phase':<8} {'Tension':<10} {'Production':<12} {'Import':<10} {'CONSOMMATION':<15}")
    print(f"{'':^8} {'(V)':<10} {'(kW)':<12} {'(kW)':<10} {'RÉELLE (kW)':<15}")
    print("-" * 75)
    
    consumptions = []
    total_production = 0
    total_import = 0
    total_consumption = 0
    
    for phase in ['A', 'B', 'C']:
        phase_data = data['phases'].get(phase, {})
        voltage = phase_data.get('voltage', 0)
        production = phase_data.get('production', 0)
        grid_original = phase_data.get('grid', 0)
        grid_import = phase_data.get('grid_import', 0)
        consumption = phase_data.get('consumption', 0)
        
        consumptions.append(consumption)
        total_production += production
        total_import += grid_import
        total_consumption += consumption
        
        # Indicateur de flux réseau (pour info)
        if grid_original > 0.01:
            grid_indicator = "📥"
        elif grid_original < -0.01:
            grid_indicator = "📤"
        else:
            grid_indicator = "⚖️"
        
        print(f"Phase {phase:<2} {voltage:>8.1f}  {production:>10.3f}  {grid_indicator}{grid_import:>8.3f}  {consumption:>13.3f}")
    
    print("-" * 75)
    print(f"{'TOTAL':<8} {'':>10} {total_production:>10.3f}  {'':>10} {total_consumption:>13.3f}")
    
    # Analyse équilibrage sur consommation réelle
    if consumptions and max(consumptions) > 0:
        avg_consumption = sum(consumptions) / len(consumptions)
        max_consumption = max(consumptions)
        min_consumption = min(consumptions)
        max_deviation = max_consumption - min_consumption
        
        if avg_consumption > 0:
            imbalance_pct = (max_deviation / avg_consumption) * 100
        else:
            imbalance_pct = 0
        
        print(f"\n{'📊 ANALYSE ÉQUILIBRAGE (CONSOMMATION RÉELLE)':^75}")
        print("-" * 75)
        print(f"Consommation moyenne:     {avg_consumption:>6.3f} kW")
        print(f"Consommation max (Phase {chr(65 + consumptions.index(max_consumption))}): {max_consumption:>6.3f} kW")
        print(f"Consommation min (Phase {chr(65 + consumptions.index(min_consumption))}): {min_consumption:>6.3f} kW")
        print(f"Écart max:                {max_deviation:>6.3f} kW")
        print(f"Déséquilibre:             {imbalance_pct:>6.1f}%")
        
        # Recommandations basées sur consommation réelle
        print(f"\n{'🔧 RECOMMANDATIONS ÉQUILIBRAGE':^75}")
        print("-" * 75)
        
        if imbalance_pct < 10:
            print("✅ Consommation bien équilibrée - Aucune action nécessaire")
        elif imbalance_pct < 20:
            print("⚠️  Léger déséquilibre de consommation")
            max_phase = chr(65 + consumptions.index(max_consumption))
            min_phase = chr(65 + consumptions.index(min_consumption))
            print(f"💡 Déplacer des appareils de la Phase {max_phase} vers la Phase {min_phase}")
            print(f"📋 Charge à déplacer: ~{max_deviation/2:.3f} kW")
        else:
            print("❌ Déséquilibre important de consommation")
            max_phase = chr(65 + consumptions.index(max_consumption))
            min_phase = chr(65 + consumptions.index(min_consumption))
            print(f"🚨 URGENT: Rééquilibrer les charges")
            print(f"📋 Déplacer de la Phase {max_phase} vers la Phase {min_phase}: {max_deviation/2:.3f} kW")
            
            # Suggestions d'appareils à déplacer
            power_to_move = max_deviation / 2
            print(f"\n💡 Suggestions d'appareils à déplacer (~{power_to_move:.1f} kW):")
            if power_to_move > 2:
                print("   • Chauffe-eau électrique (2-3 kW)")
            if power_to_move > 1:
                print("   • Lave-linge ou lave-vaisselle (1-2 kW)")
            if power_to_move > 0.5:
                print("   • Éclairage LED ou prises (0.5-1 kW)")
    else:
        print(f"\n{'📊 AUCUNE CONSOMMATION DÉTECTÉE':^75}")
        print("-" * 75)
        print("� Installation en mode export pur - Pas de consommation à équilibrer")
    
    print(f"{'='*75}")


def main():
    """Fonction principale"""
    print("⚖️  MONITEUR CONSOMMATION RÉELLE PAR PHASE")
    print("=" * 55)
    print(f"📡 Connexion: {MODBUS_HOST}:{MODBUS_PORT}")
    print(f"🔄 Mise à jour: {UPDATE_INTERVAL}s")
    print("💡 Export neutralisé - Consommation pure seulement")
    print("=" * 55)
    
    monitor = PhaseBalanceMonitor(MODBUS_HOST, MODBUS_PORT, MODBUS_UNIT_ID)
    
    print("\n🔌 Connexion...")
    if not monitor.connect():
        print("❌ Connexion échouée")
        return
    
    print("✅ Connecté")
    
    print("📏 Lecture configuration...")
    if not monitor.read_scale_factors():
        print("❌ Impossible de lire la configuration")
        monitor.disconnect()
        return
    
    print("✅ Configuration OK")
    print("\n🚀 Monitoring démarré - Appuyez sur Ctrl+C pour arrêter")
    
    try:
        while True:
            data = monitor.read_phase_consumption()
            if data:
                display_phase_balance(data)
            
            time.sleep(UPDATE_INTERVAL)
            
    except KeyboardInterrupt:
        print("\n\n🛑 Arrêt du monitoring...")
    except Exception as e:
        print(f"\n❌ Erreur: {e}")
    finally:
        monitor.disconnect()
        print("👋 Monitoring arrêté")


if __name__ == "__main__":
    signal.signal(signal.SIGINT, lambda s, f: sys.exit(0))
    main()