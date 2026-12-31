"""Constants for TankSpotter."""

from datetime import timedelta

DOMAIN = "tankspotter"

CONF_FUEL = "fuel"
GAS, OIL = "gas", "oil"
# What the meter counts. Gas is always cubic metres, older entries do not say so.
CONF_COUNT = "count"
CUBIC, LITERS, HOURS, LEVEL = "m3", "liters", "hours", "level"
CONF_CAPACITY = "capacity"
CONF_WARN = "warn_percent"
CONF_METER = "meter_entity"
CONF_TEMP = "temperature_entity"
CONF_WEATHER = "weather_entity"
CONF_HEAT = "heat_entity"
CONF_AREA = "area_percent"
CONF_HEAT_RATIO = "heat_ratio"
CONF_KWH = "kwh_per_m3"
CONF_ANNUAL = "annual_kwh"
CONF_ANNUAL_LITERS = "annual_liters"
# Litres of oil the burner takes per hour.
CONF_RATE = "liters_per_hour"
CONF_HIGH = "high_percent"
CONF_SURCHARGE = "surcharge_percent"

# Only asked once, they become the first entries of the book.
START_PERCENT = "start_percent"
START_TIME = "start_time"
START_METER = "start_meter"
METER_NOW = "meter_now"
START_LITERS = "start_liters"
START_VOLUME = "start_volume"
START_PRICE = "start_price"
START_YEAR = "start_year"
START_EXTRAS = "start_extras"
START_KEYS = (
    START_PERCENT, START_TIME, START_METER, METER_NOW,
    START_LITERS, START_PRICE, START_YEAR, START_EXTRAS,
)

KINDS = ("billing", "rental", "power", "maintenance", "other")

CARD_URL = "/tankspotter/tankspotter-card.js"

REFRESH = timedelta(minutes=10)
STATISTICS = timedelta(hours=3)
# Many meters report every few seconds, one calculation is enough.
CALM_SECONDS = 60
# Memory cards do not like to be written all day. Entries by hand are saved at once.
SAVE_SECONDS = 1800
# Readings by the hour for this long, afterwards one per day.
DETAILED = 10 * 86400
# A meter that is silent for this long is probably broken.
SILENT_DAYS = 3
