"""Constants for TankSpotter."""

from datetime import timedelta

DOMAIN = "tankspotter"

CONF_CAPACITY = "capacity"
CONF_WARN = "warn_percent"
CONF_METER = "meter_entity"
CONF_TEMP = "temperature_entity"
CONF_HEAT = "heat_entity"
CONF_AREA = "area_percent"
CONF_HEAT_RATIO = "heat_ratio"
CONF_KWH = "kwh_per_m3"
CONF_ANNUAL = "annual_kwh"
CONF_HIGH = "high_percent"
CONF_SURCHARGE = "surcharge_percent"

# Only asked once, they become the first entries of the book.
START_PERCENT = "start_percent"
START_TIME = "start_time"
START_METER = "start_meter"
METER_NOW = "meter_now"

KINDS = ("billing", "rental", "power", "maintenance", "other")

CARD_URL = "/tankspotter/tankspotter-card.js"

REFRESH = timedelta(minutes=10)
STATISTICS = timedelta(hours=3)
# Many meters report every few seconds, one calculation is enough.
CALM_SECONDS = 20
SAVE_SECONDS = 120
# Readings by the hour for this long, afterwards one per day.
DETAILED = 10 * 86400
