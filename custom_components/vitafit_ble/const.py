"""Constants for the Vitafit integration."""

DOMAIN = "vitafit_ble"

# Option: seconds after a weigh-in that gave a weight before polling again.
CONF_POLL_INTERVAL = "poll_interval"
DEFAULT_POLL_INTERVAL = 60
MIN_POLL_INTERVAL = 5
MAX_POLL_INTERVAL = 600

# Sensor keys, part of the unique IDs.
MASS = "mass"
IMPEDANCE = "impedance"
REAL_TIME_WEIGHT = "real_time_weight"
SIGNAL_STRENGTH = "signal_strength"

# HA has no resistance unit; sensor-state-data's, which earlier versions used.
UNIT_OHM = "ohm"
