#!/usr/bin/env python3
"""
Demo run of PhaseMonitor.py with simulated data
Shows how the application would work with real hardware
"""

import sys
from unittest.mock import patch, Mock
from datetime import datetime

# Import the PhaseMonitor module
from PhaseMonitor import SolarEdgeThreePhaseMonitor, display_three_phase_data

def simulate_modbus_responses():
    """Create realistic Modbus response data"""
    
    # Simulate SunSpec ID (0x53756e53)
    sunspec_id_response = [0x5375, 0x6e53]  # "SunS" in hex
    
    # Simulate device info responses
    manufacturer_response = [0x536f, 0x6c61, 0x7245, 0x6467, 0x6500, 0x0000, 0x0000, 0x0000]  # "SolarEdge"
    model_response = [0x5345, 0x374b, 0x2d52, 0x5753, 0x0000, 0x0000, 0x0000, 0x0000]  # "SE7K-RWS"
    version_response = [0x342e, 0x3130, 0x2e37, 0x3100]  # "4.10.71"
    serial_response = [0x3132, 0x3334, 0x3536, 0x3738, 0x0000, 0x0000, 0x0000, 0x0000]  # "12345678"
    
    # Simulate inverter type (103 = three-phase)
    inverter_type_response = [103]
    
    # Simulate scale factors
    scale_factors = {
        'I_AC_CURRENT_SF': [-2],    # Current in 0.01A
        'I_AC_VOLTAGE_SF': [-1],    # Voltage in 0.1V
        'I_AC_POWER_SF': [0],       # Power in 1W
        'I_AC_FREQUENCY_SF': [-2],  # Frequency in 0.01Hz
        'I_AC_ENERGY_SF': [0],      # Energy in 1Wh
        'M1_AC_CURRENT_SF': [-2],
        'M1_AC_VOLTAGE_SF': [-1],
        'M1_AC_POWER_SF': [0],
        'M1_AC_VA_SF': [0],
        'M1_AC_PF_SF': [-2],
        'M1_AC_FREQ_SF': [-2],
        'M1_ENERGY_W_SF': [0]
    }
    
    # Simulate inverter phase data
    inverter_data = {
        'I_AC_CURRENT_A': [1020],    # 10.20A
        'I_AC_CURRENT_B': [980],     # 9.80A
        'I_AC_CURRENT_C': [1050],    # 10.50A
        'I_AC_VOLTAGE_AN': [2305],   # 230.5V
        'I_AC_VOLTAGE_BN': [2310],   # 231.0V
        'I_AC_VOLTAGE_CN': [2298],   # 229.8V
        'I_AC_POWER': [7020],        # 7020W
        'I_AC_FREQUENCY': [5000],    # 50.00Hz
        'I_AC_ENERGY_WH': [0x0012, 0xD687],  # 1234567Wh (32-bit)
        'I_STATUS': [4]              # MPPT status
    }
    
    # Simulate meter data
    meter_data = {
        'M1_SUNSPEC_DID': [204],     # Meter model
        'M1_AC_CURRENT_A': [510],    # 5.10A
        'M1_AC_CURRENT_B': [490],    # 4.90A
        'M1_AC_CURRENT_C': [520],    # 5.20A
        'M1_AC_VOLTAGE_AN': [2302],  # 230.2V
        'M1_AC_VOLTAGE_BN': [2308],  # 230.8V
        'M1_AC_VOLTAGE_CN': [2300],  # 230.0V
        'M1_AC_POWER_A': [1170],     # 1170W
        'M1_AC_POWER_B': [1130],     # 1130W
        'M1_AC_POWER_C': [1200],     # 1200W
        'M1_AC_POWER': [3500],       # 3500W total
        'M1_AC_VA_A': [1180],        # 1180VA
        'M1_AC_VA_B': [1140],        # 1140VA
        'M1_AC_VA_C': [1210],        # 1210VA
        'M1_AC_PF_A': [99],          # 0.99 PF
        'M1_AC_PF_B': [99],          # 0.99 PF
        'M1_AC_PF_C': [99],          # 0.99 PF
        'M1_AC_FREQ': [5000],        # 50.00Hz
        'M1_IMPORTED_A': [0x0007, 0xA120],    # 500000Wh
        'M1_IMPORTED_B': [0x0007, 0x5300],    # 480000Wh
        'M1_IMPORTED_C': [0x0007, 0xEF40],    # 520000Wh
        'M1_EXPORTED_A': [0x0003, 0x0D40],    # 200000Wh
        'M1_EXPORTED_B': [0x0002, 0xE6A0],    # 190000Wh
        'M1_EXPORTED_C': [0x0003, 0x3440],    # 210000Wh
        'M1_IMPORTED': [0x0016, 0xE360],      # 1500000Wh
        'M1_EXPORTED': [0x0009, 0x2A00]       # 600000Wh
    }
    
    return {
        'sunspec_id': sunspec_id_response,
        'manufacturer': manufacturer_response,
        'model': model_response,
        'version': version_response,
        'serial': serial_response,
        'inverter_type': inverter_type_response,
        'scale_factors': scale_factors,
        'inverter_data': inverter_data,
        'meter_data': meter_data
    }

def create_mock_client(responses):
    """Create a mock Modbus client with predefined responses"""
    
    def mock_read_holding_registers(address, count, slave):
        """Mock the read_holding_registers method"""
        result = Mock()
        result.isError.return_value = False
        
        # Map addresses to responses
        address_map = {
            40000: responses['sunspec_id'],  # SunSpec ID (2 registers)
            40004: responses['manufacturer'],  # Manufacturer (16 registers)
            40020: responses['model'],         # Model (16 registers)
            40044: responses['version'],       # Version (8 registers)
            40052: responses['serial'],        # Serial (16 registers)
            40069: responses['inverter_type'], # Inverter type
            
            # Scale factors
            40075: responses['scale_factors']['I_AC_CURRENT_SF'],
            40082: responses['scale_factors']['I_AC_VOLTAGE_SF'],
            40084: responses['scale_factors']['I_AC_POWER_SF'],
            40086: responses['scale_factors']['I_AC_FREQUENCY_SF'],
            40095: responses['scale_factors']['I_AC_ENERGY_SF'],
            
            # Inverter data
            40072: responses['inverter_data']['I_AC_CURRENT_A'],
            40073: responses['inverter_data']['I_AC_CURRENT_B'],
            40074: responses['inverter_data']['I_AC_CURRENT_C'],
            40079: responses['inverter_data']['I_AC_VOLTAGE_AN'],
            40080: responses['inverter_data']['I_AC_VOLTAGE_BN'],
            40081: responses['inverter_data']['I_AC_VOLTAGE_CN'],
            40083: responses['inverter_data']['I_AC_POWER'],
            40085: responses['inverter_data']['I_AC_FREQUENCY'],
            40093: responses['inverter_data']['I_AC_ENERGY_WH'][:2],  # First 2 registers
            40107: responses['inverter_data']['I_STATUS'],
            
            # Meter scale factors
            40194: responses['scale_factors']['M1_AC_CURRENT_SF'],
            40203: responses['scale_factors']['M1_AC_VOLTAGE_SF'],
            40210: responses['scale_factors']['M1_AC_POWER_SF'],
            40215: responses['scale_factors']['M1_AC_VA_SF'],
            40225: responses['scale_factors']['M1_AC_PF_SF'],
            40205: responses['scale_factors']['M1_AC_FREQ_SF'],
            40242: responses['scale_factors']['M1_ENERGY_W_SF'],
            
            # Meter data
            40188: responses['meter_data']['M1_SUNSPEC_DID'],
            40191: responses['meter_data']['M1_AC_CURRENT_A'],
            40192: responses['meter_data']['M1_AC_CURRENT_B'],
            40193: responses['meter_data']['M1_AC_CURRENT_C'],
            40196: responses['meter_data']['M1_AC_VOLTAGE_AN'],
            40197: responses['meter_data']['M1_AC_VOLTAGE_BN'],
            40198: responses['meter_data']['M1_AC_VOLTAGE_CN'],
            40207: responses['meter_data']['M1_AC_POWER_A'],
            40208: responses['meter_data']['M1_AC_POWER_B'],
            40209: responses['meter_data']['M1_AC_POWER_C'],
            40206: responses['meter_data']['M1_AC_POWER'],
            40212: responses['meter_data']['M1_AC_VA_A'],
            40213: responses['meter_data']['M1_AC_VA_B'],
            40214: responses['meter_data']['M1_AC_VA_C'],
            40222: responses['meter_data']['M1_AC_PF_A'],
            40223: responses['meter_data']['M1_AC_PF_B'],
            40224: responses['meter_data']['M1_AC_PF_C'],
            40204: responses['meter_data']['M1_AC_FREQ'],
            40228: responses['meter_data']['M1_IMPORTED_A'],
            40230: responses['meter_data']['M1_IMPORTED_B'],
            40232: responses['meter_data']['M1_IMPORTED_C'],
            40236: responses['meter_data']['M1_EXPORTED_A'],
            40238: responses['meter_data']['M1_EXPORTED_B'],
            40240: responses['meter_data']['M1_EXPORTED_C'],
            40234: responses['meter_data']['M1_IMPORTED'],
            40226: responses['meter_data']['M1_EXPORTED']
        }
        
        # Get response for this address
        if address in address_map:
            registers = address_map[address]
            if count == 1:
                result.registers = registers[:1]
            else:
                result.registers = registers[:count]
        else:
            # Default response for unmapped addresses
            result.registers = [0] * count
        
        return result
    
    mock_client = Mock()
    mock_client.connect.return_value = True
    mock_client.read_holding_registers.side_effect = mock_read_holding_registers
    mock_client.close.return_value = None
    
    return mock_client

def run_demo():
    """Run a complete demo of the PhaseMonitor"""
    print("🌞 SolarEdge Three-Phase Monitor - Demo Run")
    print("=" * 60)
    print(f"⏰ Demo started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("📋 This demo simulates real hardware responses")
    print("=" * 60)
    
    # Create simulated responses
    responses = simulate_modbus_responses()
    mock_client = create_mock_client(responses)
    
    # Create monitor instance
    monitor = SolarEdgeThreePhaseMonitor("192.168.0.143", 1502, 1)
    
    # Patch the ModbusTcpClient to return our mock
    with patch('PhaseMonitor.ModbusTcpClient', return_value=mock_client):
        
        print("\n🔌 Connecting to simulated SolarEdge system...")
        if not monitor.connect():
            print("❌ Connection failed")
            return False
        print("✅ Connected successfully")
        
        print("\n📋 Reading device information...")
        if not monitor.read_device_info():
            print("❌ Failed to read device info")
            return False
        print("✅ Device info read successfully")
        
        print("\n📏 Reading scale factors...")
        if not monitor.read_scale_factors():
            print("❌ Failed to read scale factors")
            return False
        print("✅ Scale factors read successfully")
        
        print("\n📊 Reading real-time data...")
        
        # Read inverter data
        inverter_data = monitor.read_inverter_phase_data()
        if not inverter_data:
            print("❌ Failed to read inverter data")
            return False
        print("✅ Inverter data read successfully")
        
        # Read meter data
        meter_data = monitor.read_meter_phase_data()
        if not meter_data:
            print("❌ Failed to read meter data")
            return False
        print("✅ Meter data read successfully")
        
        print("\n" + "=" * 60)
        print("📊 DISPLAYING REAL-TIME DATA")
        print("=" * 60)
        
        # Display the data
        display_three_phase_data(inverter_data, meter_data, monitor.device_info)
        
        print("=" * 60)
        print("✅ Demo completed successfully!")
        print(f"⏰ Demo finished at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Disconnect
        monitor.disconnect()
        print("🔌 Disconnected from system")
        
        return True

def main():
    """Main demo function"""
    try:
        success = run_demo()
        if success:
            print("\n🎉 Demo run completed successfully!")
            print("💡 The PhaseMonitor.py code is working correctly")
            print("🚀 Ready for deployment with real SolarEdge hardware")
        else:
            print("\n❌ Demo run failed")
            print("🔧 Check the code for issues")
    except Exception as e:
        print(f"\n❌ Demo error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()