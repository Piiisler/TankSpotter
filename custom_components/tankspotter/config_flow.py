"""Setup: the tank, the last known level and the meter."""

from datetime import timedelta
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_NAME
from homeassistant.data_entry_flow import section
from homeassistant.helpers.selector import (
    DateTimeSelector,
    EntitySelector,
    NumberSelector,
    TextSelector,
)
from homeassistant.util import dt as dt_util

from .const import (
    CONF_ANNUAL,
    CONF_AREA,
    CONF_CAPACITY,
    CONF_HEAT,
    CONF_HEAT_RATIO,
    CONF_HIGH,
    CONF_KWH,
    CONF_METER,
    CONF_SURCHARGE,
    CONF_TEMP,
    CONF_WARN,
    DOMAIN,
    METER_NOW,
    START_METER,
    START_PERCENT,
    START_TIME,
)
from .manager import Manager

BETTER, OWN = "better", "own"


def _number(unit: str, low: float, high: float) -> NumberSelector:
    return NumberSelector(
        {"min": low, "max": high, "step": "any", "mode": "box", "unit_of_measurement": unit}
    )


def _sensor(device_class: list[str]) -> EntitySelector:
    return EntitySelector({"filter": {"domain": "sensor", "device_class": device_class}})


TANK = {
    vol.Required(CONF_NAME): TextSelector(),
    vol.Required(CONF_CAPACITY): _number("L", 100, 100000),
    vol.Required(CONF_WARN, default=30): _number("%", 1, 90),
    vol.Optional(CONF_METER): _sensor(["gas", "volume"]),
}
START = {
    vol.Required(START_PERCENT): _number("%", 0, 100),
    vol.Required(START_TIME): DateTimeSelector(),
    vol.Optional(START_METER): _number("m³", 0, 1e8),
    vol.Optional(METER_NOW): _number("m³", 0, 1e8),
}
MORE = {
    vol.Required(BETTER): section(
        vol.Schema(
            {
                vol.Optional(CONF_TEMP): _sensor(["temperature"]),
                vol.Optional(CONF_ANNUAL): _number("kWh", 100, 1e7),
                vol.Optional(CONF_KWH): _number("kWh/m³", 5, 40),
                vol.Optional(CONF_SURCHARGE): _number("%", 0, 200),
                vol.Required(CONF_HIGH, default=30): _number("%", 5, 500),
            }
        ),
        {"collapsed": True},
    ),
    vol.Required(OWN): section(
        vol.Schema(
            {
                vol.Optional(CONF_HEAT): _sensor(["energy"]),
                vol.Optional(CONF_AREA): _number("%", 0, 100),
                vol.Required(CONF_HEAT_RATIO, default=45): _number("%", 5, 100),
            }
        ),
        {"collapsed": True},
    ),
}


def _flat(user_input: dict[str, Any]) -> dict[str, Any]:
    data = dict(user_input)
    return {**data.pop(BETTER, {}), **data.pop(OWN, {}), **data}


class TankSpotterConfigFlow(ConfigFlow, domain=DOMAIN):
    """Set up a tank."""

    VERSION = 1

    def _check(self, data: dict[str, Any]) -> dict[str, str]:
        """Find answers that do not fit together."""
        first, current = data.get(START_METER), data.get(METER_NOW)
        begin = dt_util.parse_datetime(data[START_TIME])
        begin = begin.replace(tzinfo=dt_util.get_default_time_zone())
        if begin > dt_util.now():
            return {START_TIME: "future"}
        if first is None:
            state = self.hass.states.get(data.get(CONF_METER) or "")
            readable = state is not None and Manager.cubic(state) is not None
            # Without a reading from back then the level has to be from right now.
            if dt_util.now() - begin > timedelta(hours=1) or (current is None and not readable):
                return {START_METER: "meter_needed"}
        if first is not None and current is not None and current < first:
            return {METER_NOW: "meter_order"}
        return {}

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Ask for tank, start and meter."""
        errors: dict[str, str] = {}
        if user_input is not None:
            data = _flat(user_input)
            errors = self._check(data)
            if not errors:
                begin = dt_util.parse_datetime(data[START_TIME])
                data[START_TIME] = begin.replace(tzinfo=dt_util.get_default_time_zone()).isoformat()
                return self.async_create_entry(title=data.pop(CONF_NAME), data=data)
        schema = self.add_suggested_values_to_schema(
            vol.Schema({**TANK, **START, **MORE}),
            user_input or {START_TIME: dt_util.now().strftime("%Y-%m-%d %H:%M:%S")},
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change everything but the first entries of the book."""
        entry = self._get_reconfigure_entry()
        if user_input is not None:
            data = _flat(user_input)
            kept = {k: entry.data[k] for k in (START_PERCENT, START_TIME, START_METER) if k in entry.data}
            return self.async_update_and_abort(entry, title=data.pop(CONF_NAME), data={**kept, **data})
        old = {CONF_NAME: entry.title, **entry.data}
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self.add_suggested_values_to_schema(
                vol.Schema({**TANK, **MORE}), {**old, BETTER: old, OWN: old}
            ),
        )
