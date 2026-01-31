#!/usr/bin/env python3
"""
Script de diagnostic Modbus pour SolarEdge
Teste différentes configurations et adresses
"""

from pymodbus.client import ModbusTcpClient
import time

def test_modbus_connection(host, port, unit_id):
    """Test la connexion Modbus de base"""
    print(f"🔍 Test de connexion Modbus vers {host}:{port}")
    
    client = ModbusTcpClient(host=host, port=port)
    
    try:
        if client.connect():
            print("✅ Connexion Modbus réussie")
            
            # Test de lecture de quelques registres de base
            test_addresses = [1, 40000, 40001, 40002, 40003, 40004, 40069, 40070]
            
            for addr in test_addresses:
                try:
                    result = client.read_holding_registers(address=addr, count=1, device_id=unit_id)
                    if not result.isError():
                        print(f"  ✅ Registre {addr}: {result.registers[0]} (0x{result.registers[0]:04X})")
                    else:
                        print(f"  ❌ Registre {addr}: Erreur - {result}")
                except Exception as e:
                    print(f"  ❌ Registre {addr}: Exception - {e}")
            
            # Test spécifique SunSpec ID
            print(f"\n🔍 Test SunSpec ID (registres 40000-40001):")
            try:
                result = client.read_holding_registers(address=40000, count=2, device_id=unit_id)
                if not result.isError():
                    sunspec_id = (result.registers[0] << 16) + result.registers[1]
                    print(f"  📋 SunSpec ID: 0x{sunspec_id:08X}")
                    if sunspec_id == 0x53756e53:
                        print("  ✅ SunSpec ID valide!")
                    else:
                        print("  ⚠️ SunSpec ID invalide")
                        # Essayer l'ordre inverse (Little Endian)
                        sunspec_id_le = (result.registers[1] << 16) + result.registers[0]
                        print(f"  📋 SunSpec ID (Little Endian): 0x{sunspec_id_le:08X}")
                        if sunspec_id_le == 0x53756e53:
                            print("  ✅ SunSpec ID valide en Little Endian!")
                else:
                    print(f"  ❌ Erreur lecture SunSpec ID: {result}")
            except Exception as e:
                print(f"  ❌ Exception SunSpec ID: {e}")
            
            client.close()
            return True
        else:
            print("❌ Impossible de se connecter")
            return False
    except Exception as e:
        print(f"❌ Erreur de connexion: {e}")
        return False

def test_different_unit_ids(host, port):
    """Test différents Unit IDs"""
    print(f"\n🔍 Test de différents Unit IDs:")
    
    for unit_id in [1, 2, 3, 126, 247]:
        print(f"\n  📋 Test Unit ID {unit_id}:")
        client = ModbusTcpClient(host=host, port=port)
        
        try:
            if client.connect():
                # Test lecture registre 40000
                result = client.read_holding_registers(address=40000, count=2, device_id=unit_id)
                if not result.isError():
                    value = (result.registers[0] << 16) + result.registers[1]
                    print(f"    ✅ Unit ID {unit_id}: Registre 40000-40001 = 0x{value:08X}")
                    if value == 0x53756e53:
                        print(f"    🎉 SunSpec trouvé avec Unit ID {unit_id}!")
                else:
                    print(f"    ❌ Unit ID {unit_id}: {result}")
                client.close()
            else:
                print(f"    ❌ Unit ID {unit_id}: Connexion échouée")
        except Exception as e:
            print(f"    ❌ Unit ID {unit_id}: {e}")

def scan_registers(host, port, unit_id, start_addr=1, end_addr=100):
    """Scanner une plage de registres"""
    print(f"\n🔍 Scan des registres {start_addr} à {end_addr}:")
    
    client = ModbusTcpClient(host=host, port=port)
    
    if client.connect():
        found_registers = []
        
        for addr in range(start_addr, end_addr + 1):
            try:
                result = client.read_holding_registers(address=addr, count=1, device_id=unit_id)
                if not result.isError():
                    found_registers.append((addr, result.registers[0]))
                    if len(found_registers) <= 20:  # Limiter l'affichage
                        print(f"  ✅ Registre {addr}: {result.registers[0]} (0x{result.registers[0]:04X})")
            except:
                pass
        
        print(f"\n📊 Trouvé {len(found_registers)} registres lisibles sur {end_addr - start_addr + 1}")
        client.close()
        return found_registers
    else:
        print("❌ Impossible de se connecter pour le scan")
        return []

def main():
    """Fonction principale de diagnostic"""
    host = "192.168.0.143"
    port = 1502
    unit_id = 1
    
    print("🔧 DIAGNOSTIC MODBUS SOLAREDGE")
    print("=" * 50)
    print(f"📡 Cible: {host}:{port}")
    print(f"🆔 Unit ID par défaut: {unit_id}")
    print("=" * 50)
    
    # Test de base
    if test_modbus_connection(host, port, unit_id):
        print("\n" + "=" * 50)
        
        # Test différents Unit IDs
        test_different_unit_ids(host, port)
        
        print("\n" + "=" * 50)
        
        # Scan des premiers registres
        scan_registers(host, port, unit_id, 1, 50)
        
        print("\n" + "=" * 50)
        
        # Scan autour de la zone SunSpec
        print("🔍 Scan zone SunSpec (39990-40010):")
        scan_registers(host, port, unit_id, 39990, 40010)
        
    else:
        print("\n❌ Diagnostic arrêté - connexion impossible")
    
    print("\n🏁 Diagnostic terminé")

if __name__ == "__main__":
    main()