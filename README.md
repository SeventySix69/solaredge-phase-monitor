# SolarEdge Phase Balance Monitor

Monitor and analyze three-phase electrical balance in SolarEdge solar installations.

## What it does

This tool helps you monitor the electrical balance across the three phases of your SolarEdge installation to optimize energy distribution and system efficiency.

## Quick Start

1. **Install:**
   ```bash
   git clone https://github.com/yourusername/solaredge-phase-monitor.git
   cd solaredge-phase-monitor
   ./install.sh
   ```

2. **Configure your SolarEdge IP:**
   Edit the IP address in the Python files:
   ```python
   MODBUS_HOST = "192.168.0.143"  # Your SolarEdge IP
   ```

3. **Run:**
   ```bash
   source monitoring_env/bin/activate
   ./start_monitoring.sh start
   ```

## Main Files

- `PhaseBalanceLongTerm.py` - Long-term monitoring (runs for days/weeks)
- `PhaseMonitor.py` - Real-time display of all phase data
- `PhaseBalance.py` - Simple consumption monitoring
- `analyze_phase_data.py` - Analyze collected data and create graphs
- `start_monitoring.sh` - Start/stop/status commands
- `diagnostic_modbus.py` - Test connection to your SolarEdge

## Requirements

- Python 3.7+
- SolarEdge inverter with Modbus TCP enabled
- Network connection to your SolarEdge system

## Usage

```bash
# Start monitoring
./start_monitoring.sh start

# Check if running
./start_monitoring.sh status

# View logs
./start_monitoring.sh logs

# Analyze data
./start_monitoring.sh analyze

# Stop monitoring
./start_monitoring.sh stop
```

## What you get

- CSV files with detailed phase data
- Daily statistics in JSON format
- Graphs showing phase balance over time
- Recommendations for load balancing

## Troubleshooting

If it's not working:
1. Check your SolarEdge IP address
2. Make sure Modbus TCP is enabled on your inverter
3. Run `python diagnostic_modbus.py` to test connection

## License

MIT License - see LICENSE file