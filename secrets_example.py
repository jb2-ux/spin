# secrets_example.py
# Copy this file to secrets.py and fill in your real values.
# secrets.py is gitignored - it will NEVER be committed, only this example is.

WIFI_SSID = "your-wifi-name"
WIFI_PASSWORD = "your-wifi-password"

# Home Assistant long-lived access token.
# Generate one at: HA -> your profile -> Security tab -> Long-Lived Access Tokens
HA_TOKEN = "paste-your-long-lived-access-token-here"

# Home Assistant host/port (usually the default unless you changed it)
HA_HOST = "192.168.1.100"   # or "homeassistant.local"
HA_PORT = 8123

# --- Entity IDs: these identify YOUR appliance and tariff meter in HA ---
# Find yours in Developer Tools -> States, filtered by your dryer's device
# name (hOn integration) and your Octopus Energy integration.
DRYER_MODE          = "sensor.your_dryer_name_mode"
DRYER_PHASE         = "sensor.your_dryer_name_program_phase"
DRYER_REMAINING     = "sensor.your_dryer_name_remaining_time"
DRYER_PROGRAM_NAME  = "sensor.your_dryer_name_program_name"
DRYER_PAUSED        = "binary_sensor.your_dryer_name_paused"
DRYER_DOOR          = "binary_sensor.your_dryer_name_door_status"
DRYER_REMOTE        = "binary_sensor.your_dryer_name_remote_control"
OCTOPUS_DISPATCH    = "binary_sensor.octopus_energy_YOUR_ACCOUNT_intelligent_dispatching"
OCTOPUS_RATE        = "sensor.octopus_energy_electricity_YOUR_METER_current_rate"
WEATHER_ENTITY      = "weather.forecast_home"

# Target entity for the hon.start_program service call - any entity
# belonging to your dryer device works (HA routes by device, not entity).
DRYER_TARGET_ENTITY = "sensor.your_dryer_name_program_name"
