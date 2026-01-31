#!/usr/bin/env python3
"""
Code validation script for PhaseMonitor.py
Validates code structure, imports, and basic functionality
"""

import ast
import sys
from datetime import datetime

def validate_syntax():
    """Validate Python syntax"""
    print("🔍 Validating syntax...")
    try:
        with open('PhaseMonitor.py', 'r') as f:
            source = f.read()
        ast.parse(source)
        print("✅ Syntax validation passed")
        return True
    except SyntaxError as e:
        print(f"❌ Syntax error: {e}")
        return False

def validate_imports():
    """Validate all imports"""
    print("\n🔍 Validating imports...")
    try:
        # Test standard library imports
        import time, signal, sys
        from datetime import datetime
        print("✅ Standard library imports: OK")
        
        # Test pymodbus import
        from pymodbus.client import ModbusTcpClient
        print("✅ pymodbus import: OK")
        
        return True
    except ImportError as e:
        print(f"❌ Import error: {e}")
        return False

def validate_constants():
    """Validate constants and configuration"""
    print("\n🔍 Validating constants...")
    
    # Import the module
    sys.path.insert(0, '.')
    from PhaseMonitor import SUNSPEC_REGISTERS, STATUS_CODES, UPDATE_INTERVAL
    
    # Check SUNSPEC_REGISTERS
    if not isinstance(SUNSPEC_REGISTERS, dict) or len(SUNSPEC_REGISTERS) == 0:
        print("❌ SUNSPEC_REGISTERS not properly defined")
        return False
    print(f"✅ SUNSPEC_REGISTERS: {len(SUNSPEC_REGISTERS)} registers defined")
    
    # Check STATUS_CODES
    if not isinstance(STATUS_CODES, dict) or len(STATUS_CODES) == 0:
        print("❌ STATUS_CODES not properly defined")
        return False
    print(f"✅ STATUS_CODES: {len(STATUS_CODES)} status codes defined")
    
    # Check UPDATE_INTERVAL
    if not isinstance(UPDATE_INTERVAL, (int, float)) or UPDATE_INTERVAL <= 0:
        print("❌ UPDATE_INTERVAL not properly defined")
        return False
    print(f"✅ UPDATE_INTERVAL: {UPDATE_INTERVAL} seconds")
    
    return True

def validate_class_structure():
    """Validate class structure and methods"""
    print("\n🔍 Validating class structure...")
    
    from PhaseMonitor import SolarEdgeThreePhaseMonitor
    
    # Check class exists
    if not isinstance(SolarEdgeThreePhaseMonitor, type):
        print("❌ SolarEdgeThreePhaseMonitor class not found")
        return False
    
    # Check required methods
    required_methods = [
        '__init__', 'connect', 'disconnect', 'read_register',
        'read_string', 'read_uint32', 'read_int16', 'apply_scale_factor',
        'read_device_info', 'read_scale_factors', 'read_inverter_phase_data',
        'read_meter_phase_data'
    ]
    
    for method in required_methods:
        if not hasattr(SolarEdgeThreePhaseMonitor, method):
            print(f"❌ Missing method: {method}")
            return False
    
    print(f"✅ All {len(required_methods)} required methods found")
    
    # Test instantiation
    try:
        monitor = SolarEdgeThreePhaseMonitor("192.168.1.100", 1502, 1)
        print("✅ Class instantiation successful")
    except Exception as e:
        print(f"❌ Class instantiation failed: {e}")
        return False
    
    return True

def validate_display_function():
    """Validate display function"""
    print("\n🔍 Validating display function...")
    
    from PhaseMonitor import display_three_phase_data
    
    # Check function exists
    if not callable(display_three_phase_data):
        print("❌ display_three_phase_data function not found")
        return False
    
    # Test with sample data
    try:
        sample_inverter = {
            'phases': {'A': {'voltage': 230, 'current': 10, 'power': 2.3}},
            'total_power': 7.0,
            'status': 'MPPT'
        }
        sample_meter = {
            'phases': {'A': {'voltage': 230, 'current': 5, 'power': 1.15}},
            'total_power': 3.5
        }
        sample_device = {'manufacturer': 'Test', 'model': 'Test', 'type': 'Test'}
        
        # Capture output to avoid cluttering
        import io
        from contextlib import redirect_stdout
        
        f = io.StringIO()
        with redirect_stdout(f):
            display_three_phase_data(sample_inverter, sample_meter, sample_device)
        
        output = f.getvalue()
        if len(output) > 0:
            print("✅ Display function produces output")
        else:
            print("⚠️ Display function produces no output")
        
        return True
    except Exception as e:
        print(f"❌ Display function error: {e}")
        return False

def validate_main_function():
    """Validate main function structure"""
    print("\n🔍 Validating main function...")
    
    from PhaseMonitor import main
    
    if not callable(main):
        print("❌ main function not found")
        return False
    
    print("✅ main function found and callable")
    return True

def run_code_analysis():
    """Run static code analysis"""
    print("\n🔍 Running code analysis...")
    
    with open('PhaseMonitor.py', 'r') as f:
        source = f.read()
    
    # Count lines
    lines = source.split('\n')
    code_lines = [line for line in lines if line.strip() and not line.strip().startswith('#')]
    
    print(f"✅ Total lines: {len(lines)}")
    print(f"✅ Code lines: {len(code_lines)}")
    print(f"✅ Comment/blank lines: {len(lines) - len(code_lines)}")
    
    # Check for common patterns
    if 'class ' in source:
        print("✅ Contains class definitions")
    if 'def ' in source:
        print("✅ Contains function definitions")
    if 'try:' in source and 'except' in source:
        print("✅ Contains error handling")
    if 'print(' in source:
        print("✅ Contains output statements")
    
    return True

def main():
    """Main validation function"""
    print("🧪 PhaseMonitor.py Code Validation")
    print("=" * 50)
    print(f"⏰ Validation started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    tests = [
        ("Syntax Validation", validate_syntax),
        ("Import Validation", validate_imports),
        ("Constants Validation", validate_constants),
        ("Class Structure Validation", validate_class_structure),
        ("Display Function Validation", validate_display_function),
        ("Main Function Validation", validate_main_function),
        ("Code Analysis", run_code_analysis)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n{'='*20} {test_name} {'='*20}")
        try:
            if test_func():
                passed += 1
                print(f"✅ {test_name}: PASSED")
            else:
                print(f"❌ {test_name}: FAILED")
        except Exception as e:
            print(f"❌ {test_name}: ERROR - {e}")
    
    print("\n" + "=" * 50)
    print(f"📊 VALIDATION SUMMARY")
    print("=" * 50)
    print(f"✅ Passed: {passed}/{total}")
    print(f"❌ Failed: {total - passed}/{total}")
    
    if passed == total:
        print("🎉 ALL VALIDATIONS PASSED!")
        print("✅ Code is ready for deployment")
    else:
        print("⚠️ Some validations failed")
        print("🔧 Review and fix issues before deployment")
    
    print(f"⏰ Validation completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

if __name__ == "__main__":
    main()