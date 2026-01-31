#!/usr/bin/env python3
"""
SolarEdge Three-Phase Monitor - Monitoring par phase
Conforme aux spécifications SunSpec v3.2 pour installations triphasées
"""

import time
import signal
import sys
from datetime import datetime
from pymodbus.client import ModbusTcpClient

# Configuration Modbus
MODBUS_HOST = "192.168.0.143"  # Adapter à votre configuration
MODBUS_PORT = 1502
MODBUS_UNIT_ID = 1

# Registres SunSpec pour monitoring triphasé (base 0)
SUNSPEC_REGISTERS = {
    # Common Model
    'C_SUNSPEC_ID': 40000,
    'C_MANUFACTURER': 40004,
    'C_MODEL': 40020,
    'C_VERSION': 40044,
    'C_SERIAL_NUMBER': 40052,
    
    # Inverter Model - Type
    'I_SUNSPEC_DID': 40069,       # 103 = triphasé
    
    # Courants par phase (onduleur)
    'I_AC_CURRENT': 40071,        # Courant AC total
    'I_AC_CURRENT_A': 40072,      # Courant phase A
    'I_AC_CURRENT_B': 40073,      # Courant phase B
    'I_AC_CURRENT_C': 40074,      # Courant phase C
    'I_AC_CURRENT_SF': 40075,     # Scale factor
    
    # Tensions par phase (onduleur)
    'I_AC_VOLTAGE_AN': 40079,     # Tension phase A-N
    'I_AC_VOLTAGE_BN': 40080,     # Tension phase B-N
    'I_AC_VOLTAGE_CN': 40081,     # Tension phase C-N
    'I_AC_VOLTAGE_SF': 40082,     # Scale factor
    
    # Puissance onduleur
    'I_AC_POWER': 40083,          # Puissance AC totale
    'I_AC_POWER_SF': 40084,       # Scale factor
    
    # Fréquence
    'I_AC_FREQUENCY': 40085,
    'I_AC_FREQUENCY_SF': 40086,
    
    # Énergie totale
    'I_AC_ENERGY_WH': 40093,      # 32 bits
    'I_AC_ENERGY_WH_SF': 40095,
    
    # Statut
    'I_STATUS': 40107,
    
    # Compteur 1 (Meter 1) - Base address 40122 par défaut
    'M1_SUNSPEC_DID': 40188,
    'M1_SUNSPEC_LENGTH': 40189,
    
    # Courants par phase (compteur)
    'M1_AC_CURRENT': 40190,       # Courant total
    'M1_AC_CURRENT_A': 40191,     # Courant phase A
    'M1_AC_CURRENT_B': 40192,     # Courant phase B
    'M1_AC_CURRENT_C': 40193,     # Courant phase C
    'M1_AC_CURRENT_SF': 40194,    # Scale factor
    
    # Tensions phase-neutre (compteur)
    'M1_AC_VOLTAGE_LN': 40195,    # Tension moyenne
    'M1_AC_VOLTAGE_AN': 40196,    # Tension phase A-N
    'M1_AC_VOLTAGE_BN': 40197,    # Tension phase B-N
    'M1_AC_VOLTAGE_CN': 40198,    # Tension phase C-N
    'M1_AC_VOLTAGE_SF': 40203,    # Scale factor
    
    # Fréquence (compteur)
    'M1_AC_FREQ': 40204,
    'M1_AC_FREQ_SF': 40205,
    
    # Puissance réelle par phase (compteur)
    'M1_AC_POWER': 40206,         # Puissance totale
    'M1_AC_POWER_A': 40207,       # Puissance phase A
    'M1_AC_POWER_B': 40208,       # Puissance phase B
    'M1_AC_POWER_C': 40209,       # Puissance phase C
    'M1_AC_POWER_SF': 40210,      # Scale factor
    
    # Puissance apparente par phase
    'M1_AC_VA': 40211,            # VA total
    'M1_AC_VA_A': 40212,          # VA phase A
    'M1_AC_VA_B': 40213,          # VA phase B
    'M1_AC_VA_C': 40214,          # VA phase C
    'M1_AC_VA_SF': 40215,         # Scale factor
    
    # Facteur de puissance par phase
    'M1_AC_PF': 40221,            # PF moyen
    'M1_AC_PF_A': 40222,          # PF phase A
    'M1_AC_PF_B': 40223,          # PF phase B
    'M1_AC_PF_C': 40224,          # PF phase C
    'M1_AC_PF_SF': 40225,         # Scale factor
    
    # Énergies
    'M1_EXPORTED': 40226,         # Énergie exportée totale (32 bits)
    'M1_EXPORTED_A': 40228,       # Énergie exportée phase A (32 bits)
    'M1_EXPORTED_B': 40230,       # Énergie exportée phase B (32 bits)
    'M1_EXPORTED_C': 40232,       # Énergie exportée phase C (32 bits)
    'M1_IMPORTED': 40234,         # Énergie importée totale (32 bits)
    'M1_IMPORTED_A': 40236,       # Énergie importée phase A (32 bits)
    'M1_IMPORTED_B': 40238,       # Énergie importée phase B (32 bits)
    'M1_IMPORTED_C': 40240,       # Énergie importée phase C (32 bits)
    'M1_ENERGY_W_SF': 40242,      # Scale factor
}

STATUS_CODES = {
    1: "Off",
    2: "Sleeping",
    3: "Starting", 
    4: "MPPT",
    5: "Throttled",
    6: "Shutting Down",
    7: "Fault",
    8: "Standby"
}

UPDATE_INTERVAL = 10  # secondes

class SolarEdgeThreePhaseMonitor:
    """Classe pour monitoring triphasé SunSpec de SolarEdge"""
    
    def __init__(self, host, port, unit_id):
        self.host = host
        self.port = port
        self.unit_id = unit_id
        self.client = None
        self.scale_factors = {}
        self.device_info = {}
    
    def connect(self):
        """Établit la connexion Modbus"""
        self.client = ModbusTcpClient(host=self.host, port=self.port)
        return self.client.connect()
    
    def disconnect(self):
        """Ferme la connexion"""
        if self.client:
            self.client.close()
    
    def read_register(self, address, count=1):
        """Lit un registre Modbus (adresse base 0)"""
        try:
            result = self.client.read_holding_registers(
                address=address, 
                count=count, 
                device_id=self.unit_id
            )
            if result.isError():
                return None
            return result.registers
        except Exception as e:
            print(f"⚠️ Erreur lecture registre {address}: {e}")
            return None
    
    def read_string(self, address, length):
        """Lit une chaîne de caractères"""
        registers = self.read_register(address, length)
        if not registers:
            return ""
        
        chars = []
        for reg in registers:
            chars.append(chr((reg >> 8) & 0xFF))  # High byte
            chars.append(chr(reg & 0xFF))         # Low byte
        
        return ''.join(chars).rstrip('\x00').strip()
    
    def read_uint32(self, address):
        """Lit une valeur 32 bits (Big Endian pour SunSpec)"""
        registers = self.read_register(address, 2)
        if not registers or len(registers) < 2:
            return None
        return (registers[0] << 16) + registers[1]
    
    def read_int16(self, address):
        """Lit un int16 signé"""
        registers = self.read_register(address, 1)
        if not registers:
            return None
        value = registers[0]
        # Convertir en int16 signé
        if value > 32767:
            value = value - 65536
        return value
    
    def apply_scale_factor(self, value, scale_factor):
        """Applique le facteur d'échelle SunSpec"""
        if scale_factor is None or value is None:
            return None
        return value * (10 ** scale_factor)
    
    def read_device_info(self):
        """Lit les informations de base du dispositif"""
        print("📋 Lecture des informations du dispositif...")
        
        # Vérifier l'identifiant SunSpec
        sunspec_id = self.read_uint32(SUNSPEC_REGISTERS['C_SUNSPEC_ID'])
        if sunspec_id is None or sunspec_id != 0x53756e53:
            sunspec_hex = f"{sunspec_id:08X}" if sunspec_id is not None else "None"
            print(f"⚠️ Identifiant SunSpec invalide: {sunspec_hex}")
            return False
        
        # Lire les informations de base
        self.device_info['manufacturer'] = self.read_string(SUNSPEC_REGISTERS['C_MANUFACTURER'], 16)
        self.device_info['model'] = self.read_string(SUNSPEC_REGISTERS['C_MODEL'], 16)
        self.device_info['version'] = self.read_string(SUNSPEC_REGISTERS['C_VERSION'], 8)
        self.device_info['serial'] = self.read_string(SUNSPEC_REGISTERS['C_SERIAL_NUMBER'], 16)
        
        # Vérifier que c'est bien un onduleur triphasé
        inverter_did = self.read_register(SUNSPEC_REGISTERS['I_SUNSPEC_DID'], 1)
        if inverter_did:
            if inverter_did[0] == 103:
                self.device_info['type'] = "Triphasé"
                print(f"  ✅ Configuration triphasée détectée")
            else:
                did_map = {101: "Monophasé", 102: "Biphasé"}
                self.device_info['type'] = did_map.get(inverter_did[0], f"Type {inverter_did[0]}")
                print(f"  ⚠️ Type: {self.device_info['type']} (ce programme est optimisé pour triphasé)")
        
        print(f"  ✅ {self.device_info['manufacturer']} {self.device_info['model']}")
        print(f"  🔢 Série: {self.device_info['serial']}")
        print(f"  💾 Version: {self.device_info['version']}")
        
        return True
    
    def read_scale_factors(self):
        """Lit tous les facteurs d'échelle nécessaires"""
        print("📏 Lecture des facteurs d'échelle...")
        
        scale_registers = {
            # Onduleur
            'I_AC_CURRENT_SF': SUNSPEC_REGISTERS['I_AC_CURRENT_SF'],
            'I_AC_VOLTAGE_SF': SUNSPEC_REGISTERS['I_AC_VOLTAGE_SF'],
            'I_AC_POWER_SF': SUNSPEC_REGISTERS['I_AC_POWER_SF'],
            'I_AC_FREQUENCY_SF': SUNSPEC_REGISTERS['I_AC_FREQUENCY_SF'],
            'I_AC_ENERGY_SF': SUNSPEC_REGISTERS['I_AC_ENERGY_WH_SF'],
            # Compteur
            'M1_AC_CURRENT_SF': SUNSPEC_REGISTERS['M1_AC_CURRENT_SF'],
            'M1_AC_VOLTAGE_SF': SUNSPEC_REGISTERS['M1_AC_VOLTAGE_SF'],
            'M1_AC_POWER_SF': SUNSPEC_REGISTERS['M1_AC_POWER_SF'],
            'M1_AC_VA_SF': SUNSPEC_REGISTERS['M1_AC_VA_SF'],
            'M1_AC_PF_SF': SUNSPEC_REGISTERS['M1_AC_PF_SF'],
            'M1_AC_FREQ_SF': SUNSPEC_REGISTERS['M1_AC_FREQ_SF'],
            'M1_ENERGY_W_SF': SUNSPEC_REGISTERS['M1_ENERGY_W_SF'],
        }
        
        for name, address in scale_registers.items():
            value = self.read_int16(address)
            if value is not None:
                self.scale_factors[name] = value
                print(f"  ✓ {name}: {value}")
        
        return True
    
    def read_inverter_phase_data(self):
        """Lit les données par phase de l'onduleur"""
        data = {'phases': {}}
        
        # Lecture des courants par phase
        current_sf = self.scale_factors.get('I_AC_CURRENT_SF', 0)
        for phase, reg in [('A', 'I_AC_CURRENT_A'), ('B', 'I_AC_CURRENT_B'), ('C', 'I_AC_CURRENT_C')]:
            reg_value = self.read_register(SUNSPEC_REGISTERS[reg], 1)
            if reg_value:
                current = self.apply_scale_factor(reg_value[0], current_sf)
                if current is not None:
                    if phase not in data['phases']:
                        data['phases'][phase] = {}
                    data['phases'][phase]['current'] = current
        
        # Lecture des tensions par phase
        voltage_sf = self.scale_factors.get('I_AC_VOLTAGE_SF', 0)
        for phase, reg in [('A', 'I_AC_VOLTAGE_AN'), ('B', 'I_AC_VOLTAGE_BN'), ('C', 'I_AC_VOLTAGE_CN')]:
            reg_value = self.read_register(SUNSPEC_REGISTERS[reg], 1)
            if reg_value:
                voltage = self.apply_scale_factor(reg_value[0], voltage_sf)
                if voltage is not None:
                    if phase not in data['phases']:
                        data['phases'][phase] = {}
                    data['phases'][phase]['voltage'] = voltage
        
        # Calcul de la puissance par phase (P = U * I pour approximation)
        for phase in ['A', 'B', 'C']:
            if phase in data['phases']:
                voltage = data['phases'][phase].get('voltage', 0)
                current = data['phases'][phase].get('current', 0)
                data['phases'][phase]['power'] = voltage * current / 1000  # en kW
        
        # Puissance totale
        power_reg = self.read_int16(SUNSPEC_REGISTERS['I_AC_POWER'])
        if power_reg is not None:
            power_sf = self.scale_factors.get('I_AC_POWER_SF', 0)
            data['total_power'] = self.apply_scale_factor(power_reg, power_sf) / 1000  # kW
        
        # Fréquence
        freq_reg = self.read_register(SUNSPEC_REGISTERS['I_AC_FREQUENCY'], 1)
        if freq_reg:
            freq_sf = self.scale_factors.get('I_AC_FREQUENCY_SF', 0)
            data['frequency'] = self.apply_scale_factor(freq_reg[0], freq_sf)
        
        # Énergie totale
        energy = self.read_uint32(SUNSPEC_REGISTERS['I_AC_ENERGY_WH'])
        if energy:
            energy_sf = self.scale_factors.get('I_AC_ENERGY_SF', 0)
            data['total_energy'] = self.apply_scale_factor(energy, energy_sf) / 1000  # kWh
        
        # Statut
        status_reg = self.read_register(SUNSPEC_REGISTERS['I_STATUS'], 1)
        if status_reg:
            data['status'] = STATUS_CODES.get(status_reg[0], f"Unknown ({status_reg[0]})")
        
        return data
    
    def read_meter_phase_data(self):
        """Lit les données par phase du compteur"""
        data = {'phases': {}}
        
        # Vérifier si le compteur est présent
        meter_did = self.read_register(SUNSPEC_REGISTERS['M1_SUNSPEC_DID'], 1)
        if not meter_did or meter_did[0] == 0xFFFF:
            return None
        
        # Courants par phase
        current_sf = self.scale_factors.get('M1_AC_CURRENT_SF', 0)
        for phase, reg in [('A', 'M1_AC_CURRENT_A'), ('B', 'M1_AC_CURRENT_B'), ('C', 'M1_AC_CURRENT_C')]:
            reg_value = self.read_register(SUNSPEC_REGISTERS[reg], 1)
            if reg_value:
                current = self.apply_scale_factor(reg_value[0], current_sf)
                if current is not None:
                    if phase not in data['phases']:
                        data['phases'][phase] = {}
                    data['phases'][phase]['current'] = current
        
        # Tensions par phase
        voltage_sf = self.scale_factors.get('M1_AC_VOLTAGE_SF', 0)
        for phase, reg in [('A', 'M1_AC_VOLTAGE_AN'), ('B', 'M1_AC_VOLTAGE_BN'), ('C', 'M1_AC_VOLTAGE_CN')]:
            reg_value = self.read_register(SUNSPEC_REGISTERS[reg], 1)
            if reg_value:
                voltage = self.apply_scale_factor(reg_value[0], voltage_sf)
                if voltage is not None:
                    if phase not in data['phases']:
                        data['phases'][phase] = {}
                    data['phases'][phase]['voltage'] = voltage
        
        # Puissances réelles par phase
        power_sf = self.scale_factors.get('M1_AC_POWER_SF', 0)
        for phase, reg in [('A', 'M1_AC_POWER_A'), ('B', 'M1_AC_POWER_B'), ('C', 'M1_AC_POWER_C')]:
            reg_value = self.read_int16(SUNSPEC_REGISTERS[reg])
            if reg_value is not None:
                power = self.apply_scale_factor(reg_value, power_sf)
                if power is not None:
                    if phase not in data['phases']:
                        data['phases'][phase] = {}
                    data['phases'][phase]['power'] = power / 1000  # kW
        
        # Puissance apparente par phase
        va_sf = self.scale_factors.get('M1_AC_VA_SF', 0)
        for phase, reg in [('A', 'M1_AC_VA_A'), ('B', 'M1_AC_VA_B'), ('C', 'M1_AC_VA_C')]:
            reg_value = self.read_int16(SUNSPEC_REGISTERS[reg])
            if reg_value is not None:
                va = self.apply_scale_factor(reg_value, va_sf)
                if va is not None:
                    if phase not in data['phases']:
                        data['phases'][phase] = {}
                    data['phases'][phase]['apparent_power'] = va / 1000  # kVA
        
        # Facteur de puissance par phase
        pf_sf = self.scale_factors.get('M1_AC_PF_SF', 0)
        for phase, reg in [('A', 'M1_AC_PF_A'), ('B', 'M1_AC_PF_B'), ('C', 'M1_AC_PF_C')]:
            reg_value = self.read_int16(SUNSPEC_REGISTERS[reg])
            if reg_value is not None:
                pf = self.apply_scale_factor(reg_value, pf_sf)
                if pf is not None:
                    if phase not in data['phases']:
                        data['phases'][phase] = {}
                    data['phases'][phase]['power_factor'] = pf
        
        # Puissance totale
        total_power = self.read_int16(SUNSPEC_REGISTERS['M1_AC_POWER'])
        if total_power is not None:
            data['total_power'] = self.apply_scale_factor(total_power, power_sf) / 1000  # kW
        
        # Énergies par phase
        energy_sf = self.scale_factors.get('M1_ENERGY_W_SF', 0)
        
        # Énergie importée par phase
        for phase, reg in [('A', 'M1_IMPORTED_A'), ('B', 'M1_IMPORTED_B'), ('C', 'M1_IMPORTED_C')]:
            energy = self.read_uint32(SUNSPEC_REGISTERS[reg])
            if energy:
                energy_kwh = self.apply_scale_factor(energy, energy_sf) / 1000  # kWh
                if energy_kwh is not None:
                    if phase not in data['phases']:
                        data['phases'][phase] = {}
                    data['phases'][phase]['energy_import'] = energy_kwh
        
        # Énergie exportée par phase
        for phase, reg in [('A', 'M1_EXPORTED_A'), ('B', 'M1_EXPORTED_B'), ('C', 'M1_EXPORTED_C')]:
            energy = self.read_uint32(SUNSPEC_REGISTERS[reg])
            if energy:
                energy_kwh = self.apply_scale_factor(energy, energy_sf) / 1000  # kWh
                if energy_kwh is not None:
                    if phase not in data['phases']:
                        data['phases'][phase] = {}
                    data['phases'][phase]['energy_export'] = energy_kwh
        
        # Énergies totales
        total_imported = self.read_uint32(SUNSPEC_REGISTERS['M1_IMPORTED'])
        if total_imported:
            data['total_energy_import'] = self.apply_scale_factor(total_imported, energy_sf) / 1000
        
        total_exported = self.read_uint32(SUNSPEC_REGISTERS['M1_EXPORTED'])
        if total_exported:
            data['total_energy_export'] = self.apply_scale_factor(total_exported, energy_sf) / 1000
        
        # Fréquence
        freq_reg = self.read_register(SUNSPEC_REGISTERS['M1_AC_FREQ'], 1)
        if freq_reg:
            freq_sf = self.scale_factors.get('M1_AC_FREQ_SF', 0)
            data['frequency'] = self.apply_scale_factor(freq_reg[0], freq_sf)
        
        return data


def display_three_phase_data(inverter_data, meter_data, device_info):
    """Affiche les données par phase de manière formatée"""
    timestamp = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    
    print("\n" + "="*90)
    print(f"{'🌞 SOLAREDGE THREE-PHASE MONITOR':^90}")
    print("="*90)
    print(f"⏰ {timestamp:<40} 📡 {device_info.get('model', 'Unknown')}")
    print(f"📋 Type: {device_info.get('type', 'Unknown'):<35} 🔄 Statut: {inverter_data.get('status', 'Unknown')}")
    print("="*90)
    
    # Section Production (Onduleur)
    print("\n🔆 PRODUCTION (Onduleur)")
    print("-"*90)
    print(f"{'Phase':<8} {'Tension (V)':>12} {'Courant (A)':>12} {'Puissance (kW)':>15}")
    print("-"*90)
    
    for phase in ['A', 'B', 'C']:
        phase_data = inverter_data.get('phases', {}).get(phase, {})
        voltage = phase_data.get('voltage', 0)
        current = phase_data.get('current', 0)
        power = phase_data.get('power', 0)
        print(f"Phase {phase:<2} {voltage:>12.1f} {current:>12.2f} {power:>15.3f}")
    
    total_power_inv = inverter_data.get('total_power', 0)
    print("-"*90)
    print(f"{'TOTAL':<8} {' ':>12} {' ':>12} {total_power_inv:>15.3f}")
    print(f"\n⚡ Énergie produite totale: {inverter_data.get('total_energy', 0):.1f} kWh")
    print(f"📊 Fréquence: {inverter_data.get('frequency', 0):.2f} Hz")
    
    # Section Réseau (Compteur)
    if meter_data:
        print("\n" + "="*90)
        print("🔌 RÉSEAU (Compteur)")
        print("-"*90)
        print(f"{'Phase':<8} {'Tension (V)':>12} {'Courant (A)':>12} {'Puissance (kW)':>15} {'PF':>8} {'P.App (kVA)':>13}")
        print("-"*90)
        
        for phase in ['A', 'B', 'C']:
            phase_data = meter_data.get('phases', {}).get(phase, {})
            voltage = phase_data.get('voltage', 0)
            current = phase_data.get('current', 0)
            power = phase_data.get('power', 0)
            pf = phase_data.get('power_factor', 0)
            va = phase_data.get('apparent_power', 0)
            
            # Indicateur de flux
            if power > 0.01:
                indicator = "📥"  # Import
            elif power < -0.01:
                indicator = "📤"  # Export
            else:
                indicator = "⚖️"  # Équilibre
            
            print(f"{indicator} Phase {phase:<1} {voltage:>12.1f} {current:>12.2f} {power:>15.3f} {pf:>8.2f} {va:>13.3f}")
        
        total_power_meter = meter_data.get('total_power', 0)
        print("-"*90)
        print(f"{'TOTAL':<8} {' ':>12} {' ':>12} {total_power_meter:>15.3f}")
        
        # Bilan énergétique
        print("\n📊 BILAN ÉNERGÉTIQUE PAR PHASE")
        print("-"*90)
        print(f"{'Phase':<8} {'Import (kWh)':>15} {'Export (kWh)':>15} {'Bilan (kWh)':>15}")
        print("-"*90)
        
        for phase in ['A', 'B', 'C']:
            phase_data = meter_data.get('phases', {}).get(phase, {})
            imported = phase_data.get('energy_import', 0)
            exported = phase_data.get('energy_export', 0)
            balance = imported - exported
            print(f"Phase {phase:<2} {imported:>15.1f} {exported:>15.1f} {balance:>15.1f}")
        
        total_import = meter_data.get('total_energy_import', 0)
        total_export = meter_data.get('total_energy_export', 0)
        total_balance = total_import - total_export
        print("-"*90)
        print(f"{'TOTAL':<8} {total_import:>15.1f} {total_export:>15.1f} {total_balance:>15.1f}")
        
        # Calcul de la consommation instantanée par phase
        print("\n🏠 CONSOMMATION PAR PHASE (Production + Réseau)")
        print("-"*90)
        print(f"{'Phase':<8} {'Production (kW)':>17} {'Réseau (kW)':>14} {'Consommation (kW)':>19}")
        print("-"*90)
        
        for phase in ['A', 'B', 'C']:
            inv_power = inverter_data.get('phases', {}).get(phase, {}).get('power', 0)
            meter_power = meter_data.get('phases', {}).get(phase, {}).get('power', 0)
            consumption = inv_power + meter_power
            print(f"Phase {phase:<2} {inv_power:>17.3f} {meter_power:>14.3f} {consumption:>19.3f}")
        
        total_consumption = total_power_inv + total_power_meter
        print("-"*90)
        print(f"{'TOTAL':<8} {total_power_inv:>17.3f} {total_power_meter:>14.3f} {total_consumption:>19.3f}")
        
        # Équilibrage des phases
        print("\n⚖️ ÉQUILIBRAGE DES PHASES")
        print("-"*90)
        consumptions = []
        for phase in ['A', 'B', 'C']:
            inv_power = inverter_data.get('phases', {}).get(phase, {}).get('power', 0)
            meter_power = meter_data.get('phases', {}).get(phase, {}).get('power', 0)
            consumptions.append(inv_power + meter_power)
        
        if consumptions:
            avg_consumption = sum(consumptions) / len(consumptions)
            max_deviation = max([abs(c - avg_consumption) for c in consumptions])
            
            if avg_consumption > 0:
                imbalance_pct = (max_deviation / avg_consumption) * 100
            else:
                imbalance_pct = 0
            
            print(f"Consommation moyenne par phase: {avg_consumption:.3f} kW")
            print(f"Écart maximum: {max_deviation:.3f} kW")
            print(f"Déséquilibre: {imbalance_pct:.1f}%")
            
            if imbalance_pct < 10:
                print("✅ Phases bien équilibrées")
            elif imbalance_pct < 20:
                print("⚠️ Léger déséquilibre")
            else:
                print("❌ Déséquilibre important - vérifier la répartition des charges")
    
    print("\n" + "="*90 + "\n")


def main():
    """Fonction principale"""
    print("="*90)
    print(f"{'🌞 SOLAREDGE THREE-PHASE MONITOR':^90}")
    print("="*90)
    print(f"📡 Modbus TCP: {MODBUS_HOST}:{MODBUS_PORT}")
    print(f"🆔 Unit ID: {MODBUS_UNIT_ID}")
    print(f"📋 Conforme SunSpec Alliance v3.2")
    print(f"🔄 Intervalle de mise à jour: {UPDATE_INTERVAL}s")
    print("="*90)
    
    # Initialisation
    monitor = SolarEdgeThreePhaseMonitor(MODBUS_HOST, MODBUS_PORT, MODBUS_UNIT_ID)
    
    print("\n🔌 Connexion au système SolarEdge...")
    if not monitor.connect():
        print("❌ Impossible de se connecter via Modbus")
        print("   Vérifiez:")
        print("   - L'adresse IP et le port")
        print("   - Que le Modbus TCP est activé sur l'onduleur")
        print("   - La connexion réseau")
        return
    
    print("✅ Connexion Modbus établie")
    
    # Lecture des informations de base
    if not monitor.read_device_info():
        print("❌ Impossible de lire les informations du dispositif")
        print("   Vérifiez que l'onduleur supporte SunSpec")
        monitor.disconnect()
        return
    
    # Lecture des facteurs d'échelle
    if not monitor.read_scale_factors():
        print("❌ Impossible de lire les facteurs d'échelle")
        monitor.disconnect()
        return
    
    print("\n🚀 Monitoring démarré. Appuyez sur Ctrl+C pour arrêter.")
    print("-"*90)
    
    try:
        while True:
            # Lecture des données
            inverter_data = monitor.read_inverter_phase_data()
            meter_data = monitor.read_meter_phase_data()
            
            # Affichage
            display_three_phase_data(inverter_data, meter_data, monitor.device_info)
            
            # Attente avant la prochaine lecture
            time.sleep(UPDATE_INTERVAL)
            
    except KeyboardInterrupt:
        print("\n🛑 Arrêt du monitoring...")
    except Exception as e:
        print(f"\n❌ Erreur: {e}")
        import traceback
        traceback.print_exc()
    finally:
        monitor.disconnect()
        print("👋 Monitoring arrêté - Connexion fermée")


if __name__ == "__main__":
    # Gestion propre de Ctrl+C
    signal.signal(signal.SIGINT, lambda s, f: sys.exit(0))
    main()