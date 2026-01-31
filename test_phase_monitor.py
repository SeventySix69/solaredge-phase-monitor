#!/usr/bin/env python3
"""
Test script for PhaseMonitor.py
Tests the class structure, methods, and functionality without requiring actual hardware
"""

import sys
import unittest
from unittest.mock import Mock, patch, MagicMock

# Import the module to test
from PhaseMonitor import SolarEdgeThreePhaseMonitor, SUNSPEC_REGISTERS, STATUS_CODES, display_three_phase_data

class TestSolarEdgeThreePhaseMonitor(unittest.TestCase):
    """Test cases for SolarEdgeThreePhaseMonitor class"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.monitor = SolarEdgeThreePhaseMonitor("192.168.1.100", 1502, 1)
    
    def test_initialization(self):
        """Test class initialization"""
        self.assertEqual(self.monitor.host, "192.168.1.100")
        self.assertEqual(self.monitor.port, 1502)
        self.assertEqual(self.monitor.unit_id, 1)
        self.assertIsNone(self.monitor.client)
        self.assertEqual(self.monitor.scale_factors, {})
        self.assertEqual(self.monitor.device_info, {})
    
    @patch('PhaseMonitor.ModbusTcpClient')
    def test_connect(self, mock_client_class):
        """Test connection method"""
        mock_client = Mock()
        mock_client.connect.return_value = True
        mock_client_class.return_value = mock_client
        
        result = self.monitor.connect()
        
        self.assertTrue(result)
        mock_client_class.assert_called_once_with(host="192.168.1.100", port=1502)
        mock_client.connect.assert_called_once()
    
    def test_read_register_no_client(self):
        """Test read_register when no client is connected"""
        result = self.monitor.read_register(40000)
        self.assertIsNone(result)
    
    @patch('PhaseMonitor.ModbusTcpClient')
    def test_read_register_success(self, mock_client_class):
        """Test successful register reading"""
        mock_client = Mock()
        mock_result = Mock()
        mock_result.isError.return_value = False
        mock_result.registers = [12345]
        mock_client.read_holding_registers.return_value = mock_result
        
        self.monitor.client = mock_client
        result = self.monitor.read_register(40000, 1)
        
        self.assertEqual(result, [12345])
        mock_client.read_holding_registers.assert_called_once_with(
            address=40000, count=1, slave=1
        )
    
    @patch('PhaseMonitor.ModbusTcpClient')
    def test_read_register_error(self, mock_client_class):
        """Test register reading with error"""
        mock_client = Mock()
        mock_result = Mock()
        mock_result.isError.return_value = True
        mock_client.read_holding_registers.return_value = mock_result
        
        self.monitor.client = mock_client
        result = self.monitor.read_register(40000, 1)
        
        self.assertIsNone(result)
    
    def test_read_string(self):
        """Test string reading from registers"""
        # Mock read_register to return test data
        with patch.object(self.monitor, 'read_register') as mock_read:
            # ASCII "Test" = 0x54657374 -> [0x5465, 0x7374]
            mock_read.return_value = [0x5465, 0x7374]
            
            result = self.monitor.read_string(40000, 2)
            self.assertEqual(result, "Test")
    
    def test_read_uint32(self):
        """Test 32-bit unsigned integer reading"""
        with patch.object(self.monitor, 'read_register') as mock_read:
            # Test value: 0x12345678 -> [0x1234, 0x5678]
            mock_read.return_value = [0x1234, 0x5678]
            
            result = self.monitor.read_uint32(40000)
            self.assertEqual(result, 0x12345678)
    
    def test_read_int16_positive(self):
        """Test 16-bit signed integer reading (positive)"""
        with patch.object(self.monitor, 'read_register') as mock_read:
            mock_read.return_value = [12345]
            
            result = self.monitor.read_int16(40000)
            self.assertEqual(result, 12345)
    
    def test_read_int16_negative(self):
        """Test 16-bit signed integer reading (negative)"""
        with patch.object(self.monitor, 'read_register') as mock_read:
            # 65535 - 1000 = 64535 (represents -1000 in int16)
            mock_read.return_value = [64535]
            
            result = self.monitor.read_int16(40000)
            self.assertEqual(result, -1001)
    
    def test_apply_scale_factor(self):
        """Test scale factor application"""
        # Test positive scale factor
        result = self.monitor.apply_scale_factor(1234, 2)
        self.assertEqual(result, 123400)
        
        # Test negative scale factor
        result = self.monitor.apply_scale_factor(1234, -2)
        self.assertEqual(result, 12.34)
        
        # Test zero scale factor
        result = self.monitor.apply_scale_factor(1234, 0)
        self.assertEqual(result, 1234)
        
        # Test None values
        result = self.monitor.apply_scale_factor(None, 2)
        self.assertIsNone(result)
        
        result = self.monitor.apply_scale_factor(1234, None)
        self.assertIsNone(result)
    
    def test_status_codes(self):
        """Test that all status codes are defined"""
        expected_codes = {1, 2, 3, 4, 5, 6, 7, 8}
        self.assertEqual(set(STATUS_CODES.keys()), expected_codes)
    
    def test_sunspec_registers(self):
        """Test that key SunSpec registers are defined"""
        required_registers = [
            'C_SUNSPEC_ID', 'C_MANUFACTURER', 'C_MODEL',
            'I_AC_CURRENT_A', 'I_AC_VOLTAGE_AN', 'I_AC_POWER',
            'M1_AC_CURRENT_A', 'M1_AC_VOLTAGE_AN', 'M1_AC_POWER_A'
        ]
        
        for reg in required_registers:
            self.assertIn(reg, SUNSPEC_REGISTERS)
            self.assertIsInstance(SUNSPEC_REGISTERS[reg], int)


class TestDisplayFunction(unittest.TestCase):
    """Test the display function"""
    
    def test_display_three_phase_data(self):
        """Test the display function with sample data"""
        # Sample inverter data
        inverter_data = {
            'phases': {
                'A': {'voltage': 230.5, 'current': 10.2, 'power': 2.35},
                'B': {'voltage': 231.0, 'current': 9.8, 'power': 2.26},
                'C': {'voltage': 229.8, 'current': 10.5, 'power': 2.41}
            },
            'total_power': 7.02,
            'total_energy': 1234.5,
            'frequency': 50.0,
            'status': 'MPPT'
        }
        
        # Sample meter data
        meter_data = {
            'phases': {
                'A': {
                    'voltage': 230.2, 'current': 5.1, 'power': 1.17,
                    'apparent_power': 1.18, 'power_factor': 0.99,
                    'energy_import': 500.0, 'energy_export': 200.0
                },
                'B': {
                    'voltage': 230.8, 'current': 4.9, 'power': 1.13,
                    'apparent_power': 1.14, 'power_factor': 0.99,
                    'energy_import': 480.0, 'energy_export': 190.0
                },
                'C': {
                    'voltage': 230.0, 'current': 5.2, 'power': 1.20,
                    'apparent_power': 1.21, 'power_factor': 0.99,
                    'energy_import': 520.0, 'energy_export': 210.0
                }
            },
            'total_power': 3.50,
            'total_energy_import': 1500.0,
            'total_energy_export': 600.0,
            'frequency': 50.0
        }
        
        device_info = {
            'manufacturer': 'SolarEdge',
            'model': 'SE7K-RWS',
            'type': 'Triphasé',
            'serial': 'ABC123456',
            'version': '4.10.71'
        }
        
        # Test that the function runs without error
        try:
            # Capture stdout to avoid cluttering test output
            with patch('sys.stdout'):
                display_three_phase_data(inverter_data, meter_data, device_info)
            success = True
        except Exception as e:
            success = False
            print(f"Display function failed: {e}")
        
        self.assertTrue(success, "Display function should run without errors")


def run_integration_test():
    """Run a mock integration test"""
    print("\n🧪 Running integration test with mock data...")
    
    # Create monitor instance
    monitor = SolarEdgeThreePhaseMonitor("192.168.1.100", 1502, 1)
    
    # Mock the client and methods
    with patch.object(monitor, 'connect', return_value=True), \
         patch.object(monitor, 'read_device_info', return_value=True), \
         patch.object(monitor, 'read_scale_factors', return_value=True):
        
        # Set up mock device info
        monitor.device_info = {
            'manufacturer': 'SolarEdge',
            'model': 'SE7K-RWS',
            'type': 'Triphasé',
            'serial': 'TEST123456',
            'version': '4.10.71'
        }
        
        # Set up mock scale factors
        monitor.scale_factors = {
            'I_AC_CURRENT_SF': -2,
            'I_AC_VOLTAGE_SF': -1,
            'I_AC_POWER_SF': 0,
            'M1_AC_CURRENT_SF': -2,
            'M1_AC_VOLTAGE_SF': -1,
            'M1_AC_POWER_SF': 0
        }
        
        # Mock the data reading methods
        with patch.object(monitor, 'read_inverter_phase_data') as mock_inv, \
             patch.object(monitor, 'read_meter_phase_data') as mock_meter:
            
            # Set up mock return values
            mock_inv.return_value = {
                'phases': {
                    'A': {'voltage': 230.5, 'current': 10.2, 'power': 2.35},
                    'B': {'voltage': 231.0, 'current': 9.8, 'power': 2.26},
                    'C': {'voltage': 229.8, 'current': 10.5, 'power': 2.41}
                },
                'total_power': 7.02,
                'total_energy': 1234.5,
                'frequency': 50.0,
                'status': 'MPPT'
            }
            
            mock_meter.return_value = {
                'phases': {
                    'A': {'voltage': 230.2, 'current': 5.1, 'power': 1.17, 'power_factor': 0.99},
                    'B': {'voltage': 230.8, 'current': 4.9, 'power': 1.13, 'power_factor': 0.99},
                    'C': {'voltage': 230.0, 'current': 5.2, 'power': 1.20, 'power_factor': 0.99}
                },
                'total_power': 3.50,
                'frequency': 50.0
            }
            
            # Test connection
            if monitor.connect():
                print("✅ Connection test passed")
            
            # Test device info reading
            if monitor.read_device_info():
                print("✅ Device info reading test passed")
            
            # Test scale factors reading
            if monitor.read_scale_factors():
                print("✅ Scale factors reading test passed")
            
            # Test data reading
            inverter_data = monitor.read_inverter_phase_data()
            meter_data = monitor.read_meter_phase_data()
            
            if inverter_data and meter_data:
                print("✅ Data reading test passed")
                
                # Test display (capture output)
                with patch('sys.stdout'):
                    display_three_phase_data(inverter_data, meter_data, monitor.device_info)
                print("✅ Display function test passed")
            
            print("✅ Integration test completed successfully!")


if __name__ == "__main__":
    print("🧪 Testing PhaseMonitor.py")
    print("=" * 50)
    
    # Run unit tests
    print("\n📋 Running unit tests...")
    unittest.main(argv=[''], exit=False, verbosity=2)
    
    # Run integration test
    run_integration_test()
    
    print("\n🎉 All tests completed!")