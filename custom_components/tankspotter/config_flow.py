"""Guided setup in six steps, and the same questions again behind the cogwheel."""

from collections.abc import Mapping
from datetime import timedelta
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.const import CONF_NAME
from homeassistant.core import HomeAssistant, callback
from homeassistant.data_entry_flow import section
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.selector import (
    DateSelector,
    DateTimeSelector,
    EntitySelector,
    NumberSelector,
    SelectSelector,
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
    CONF_WEATHER,
    DOMAIN,
    KINDS,
    METER_NOW,
    START_EXTRAS,
    START_LITERS,
    START_METER,
    START_PERCENT,
    START_PRICE,
    START_TIME,
    START_YEAR,
)
from .discover import find_heat, find_meters, find_outdoor, find_weather
from .manager import Manager

SOURCE, BY_HAND, OTHER = "source", "by_hand", "other"
EXTRAS, PRICE, SINCE, YEAR = "extras", "price_ct", "since", "year"


def _number(unit: str | None, low: float, high: float) -> NumberSelector:
    config: dict[str, Any] = {"min": low, "max": high, "step": "any", "mode": "box"}
    return NumberSelector(config | ({"unit_of_measurement": unit} if unit else {}))


def _sensor(*device_class: str) -> EntitySelector:
    return EntitySelector({"filter": {"domain": "sensor", "device_class": list(device_class)}})


def _clean(user_input: Mapping[str, Any]) -> dict[str, Any]:
    """Drop everything left empty."""
    return {k: v for k, v in user_input.items() if v not in (None, "", {})}


def _tank() -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(CONF_NAME): TextSelector(),
            # Required numbers would be prefilled with the smallest value allowed.
            vol.Optional(CONF_CAPACITY): _number("L", 100, 100000),
            vol.Required(CONF_WARN, default=30): _number("%", 1, 90),
            vol.Required(CONF_HIGH, default=30): _number("%", 5, 500),
        }
    )


def _source(hass: HomeAssistant) -> vol.Schema:
    """Found meters with their value, another sensor or by hand."""
    options = [
        {
            "value": s.entity_id,
            "label": f"{s.name} ({s.state} {s.attributes.get('unit_of_measurement', '')})",
        }
        for s in find_meters(hass)[:8]
    ]
    return vol.Schema(
        {
            vol.Required(SOURCE): SelectSelector(
                {
                    "options": [
                        *options,
                        {"value": OTHER, "label": OTHER},
                        {"value": BY_HAND, "label": BY_HAND},
                    ],
                    "mode": "list",
                    "translation_key": SOURCE,
                }
            )
        }
    )


OTHER_METER = vol.Schema({vol.Required(CONF_METER): _sensor("gas", "volume")})
READING = vol.Schema({vol.Optional(METER_NOW): _number("m³", 0, 1e8)})
START = vol.Schema(
    {
        vol.Optional(START_PERCENT): _number("%", 0, 100),
        vol.Required(START_TIME): DateTimeSelector(),
        vol.Optional(START_LITERS): _number("L", 0, 100000),
        vol.Optional(START_METER): _number("m³", 0, 1e8),
    }
)
WEATHER = vol.Schema(
    {
        vol.Optional(CONF_TEMP): _sensor("temperature"),
        vol.Optional(CONF_WEATHER): EntitySelector({"filter": {"domain": "weather"}}),
    }
)
BILL = {
    vol.Optional(CONF_KWH): _number("kWh/m³", 5, 40),
    vol.Optional(CONF_ANNUAL): _number("kWh", 100, 1e7),
}
AMOUNTS = {vol.Optional(kind): _number(None, 0, 1e6) for kind in KINDS}
OWN = vol.Schema(
    {
        vol.Optional(CONF_HEAT): _sensor("energy"),
        vol.Optional(CONF_AREA): _number("%", 0, 100),
        vol.Required(CONF_HEAT_RATIO, default=45): _number("%", 5, 100),
    }
)


def _missing(user_input: Mapping[str, Any], *keys: str) -> dict[str, str]:
    """Fields that must not stay empty."""
    return {key: "missing" for key in keys if user_input.get(key) is None}


def _reading(hass: HomeAssistant, source: str | None) -> float | None:
    state = hass.states.get(source) if source else None
    return Manager.cubic(state) if state else None


class TankSpotterConfigFlow(ConfigFlow, domain=DOMAIN):
    """Tank, meter, reading, last delivery, weather, costs, own part."""

    VERSION = 1

    def __init__(self) -> None:
        """Collect the answers."""
        self._data: dict[str, Any] = {}

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """The cogwheel."""
        return TankSpotterOptionsFlow()

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """The tank itself."""
        errors = _missing(user_input, CONF_CAPACITY) if user_input is not None else {}
        if user_input is not None and not errors:
            self._data.update(user_input)
            return await self.async_step_source()
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(
                _tank(), user_input or {CONF_NAME: "Gastank"}
            ),
            errors=errors,
        )

    async def async_step_source(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Where do the cubic metres come from?"""
        if user_input is not None:
            choice = user_input[SOURCE]
            if choice == OTHER:
                return await self.async_step_other()
            self._data[CONF_METER] = None if choice == BY_HAND else choice
            return await self.async_step_reading()
        return self.async_show_form(step_id="source", data_schema=_source(self.hass))

    async def async_step_other(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Any other sensor."""
        if user_input is not None:
            self._data[CONF_METER] = user_input[CONF_METER]
            return await self.async_step_reading()
        return self.async_show_form(step_id="other", data_schema=OTHER_METER)

    async def async_step_reading(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """What does the meter show? Pulse sensors often start at zero."""
        errors = _missing(user_input, METER_NOW) if user_input is not None else {}
        if user_input is not None and not errors:
            self._data[METER_NOW] = user_input[METER_NOW]
            return await self.async_step_start()
        value = _reading(self.hass, self._data[CONF_METER])
        return self.async_show_form(
            step_id="reading",
            data_schema=self.add_suggested_values_to_schema(READING, {METER_NOW: value}),
            errors=errors,
        )

    async def async_step_start(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """The last delivery, or any other known level."""
        errors: dict[str, str] = {}
        if user_input is not None:
            answers = _clean(user_input)
            begin = dt_util.parse_datetime(answers[START_TIME])
            begin = begin.replace(tzinfo=dt_util.get_default_time_zone())
            first, age = answers.get(START_METER), dt_util.now() - begin
            errors = _missing(answers, START_PERCENT)
            if errors:
                pass
            elif age < timedelta(minutes=-1):
                errors[START_TIME] = "future"
            elif first is None and age > timedelta(hours=1):
                # Without it nobody knows how much was used since then.
                errors[START_METER] = "meter_needed"
            elif first is not None and first > self._data[METER_NOW]:
                errors[START_METER] = "meter_order"
            else:
                self._data.update(answers)
                self._data[START_TIME] = begin.isoformat()
                return await self.async_step_weather()
        return self.async_show_form(
            step_id="start",
            data_schema=self.add_suggested_values_to_schema(
                START, user_input or {START_TIME: dt_util.now().strftime("%Y-%m-%d %H:%M:%S")}
            ),
            errors=errors,
            description_placeholders={"reading": f"{self._data[METER_NOW]:g}"},
        )

    async def async_step_weather(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Temperature and forecast."""
        if user_input is not None:
            self._data.update(_clean(user_input))
            return await self.async_step_costs()
        found = {CONF_TEMP: find_outdoor(self.hass), CONF_WEATHER: find_weather(self.hass)}
        return self.async_show_form(
            step_id="weather",
            data_schema=self.add_suggested_values_to_schema(WEATHER, _clean(found)),
        )

    async def async_step_costs(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Everything that is on the heating bill."""
        if user_input is not None:
            answers = _clean(user_input)
            extras = _clean(answers.pop(EXTRAS, {}))
            year = extras.pop(YEAR, None)
            self._data[CONF_SURCHARGE] = extras.pop(CONF_SURCHARGE, 0)
            if PRICE in answers:
                self._data[START_PRICE] = answers.pop(PRICE) / 100
            if extras and year:
                self._data |= {START_YEAR: int(year), START_EXTRAS: extras}
            self._data.update(answers)
            return await self.async_step_own()
        schema = vol.Schema(
            {
                vol.Optional(PRICE): _number("ct/kWh", 0, 1000),
                **BILL,
                vol.Required(EXTRAS): section(
                    vol.Schema(
                        {
                            vol.Required(YEAR, default=dt_util.now().year - 1): _number(None, 2000, 2099),
                            **AMOUNTS,
                            vol.Optional(CONF_SURCHARGE): _number("%", 0, 200),
                        }
                    ),
                    {"collapsed": False},
                ),
            }
        )
        return self.async_show_form(step_id="costs", data_schema=schema)

    async def async_step_own(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """The own part in a house with several homes."""
        if user_input is not None:
            data = _clean({**self._data, **user_input})
            return self.async_create_entry(title=data.pop(CONF_NAME), data=data)
        return self.async_show_form(
            step_id="own",
            data_schema=self.add_suggested_values_to_schema(
                OWN, _clean({CONF_HEAT: find_heat(self.hass)})
            ),
        )


class TankSpotterOptionsFlow(OptionsFlow):
    """Change one topic at a time."""

    def __init__(self) -> None:
        """Remember the choices of steps that belong together."""
        self._meter: str | None = None
        self._year = ""

    @property
    def _manager(self) -> Manager:
        return self.config_entry.runtime_data

    def _save(self, keys: tuple[str, ...], values: Mapping[str, Any], **more: Any) -> ConfigFlowResult:
        """Replace these settings, an empty field removes the old value."""
        data = {k: v for k, v in self.config_entry.data.items() if k not in keys}
        data |= {k: v for k, v in _clean(values).items() if k in keys}
        self.hass.config_entries.async_update_entry(self.config_entry, data=data, **more)
        return self.async_create_entry(data=dict(self.config_entry.options))

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """The menu."""
        if not hasattr(self.config_entry, "runtime_data"):
            return self.async_abort(reason="not_loaded")
        return self.async_show_menu(
            step_id="init",
            menu_options=["tank", "source", "weather", "price", "year", "own"],
        )

    async def async_step_tank(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Name, size and warnings."""
        errors = _missing(user_input, CONF_CAPACITY) if user_input is not None else {}
        if user_input is not None and not errors:
            keys = (CONF_CAPACITY, CONF_WARN, CONF_HIGH)
            return self._save(keys, user_input, title=user_input[CONF_NAME])
        old = {CONF_NAME: self.config_entry.title, **self.config_entry.data}
        return self.async_show_form(
            step_id="tank",
            data_schema=self.add_suggested_values_to_schema(_tank(), old),
            errors=errors,
        )

    async def async_step_source(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Another sensor, or by hand."""
        if user_input is not None:
            choice = user_input[SOURCE]
            if choice == OTHER:
                return await self.async_step_other()
            self._meter = None if choice == BY_HAND else choice
            return await self.async_step_reading()
        now = self.config_entry.data.get(CONF_METER) or BY_HAND
        listed = {s.entity_id for s in find_meters(self.hass)[:8]} | {BY_HAND}
        return self.async_show_form(
            step_id="source",
            data_schema=self.add_suggested_values_to_schema(
                _source(self.hass), {SOURCE: now if now in listed else OTHER}
            ),
        )

    async def async_step_other(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Any other sensor."""
        if user_input is not None:
            self._meter = user_input[CONF_METER]
            return await self.async_step_reading()
        return self.async_show_form(
            step_id="other",
            data_schema=self.add_suggested_values_to_schema(OTHER_METER, self.config_entry.data),
        )

    async def async_step_reading(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """The count goes on from what the meter shows now."""
        errors = _missing(user_input, METER_NOW) if user_input is not None else {}
        if user_input is not None and not errors:
            try:
                self._manager.change_source(self._meter, user_input[METER_NOW])
            except ServiceValidationError as err:
                errors[METER_NOW] = err.translation_key or "meter_order"
            else:
                return self._save((CONF_METER,), {CONF_METER: self._meter})
        m = self._manager
        last = round(m.shown(*m.readings[-1][:2]), 2)
        value = _reading(self.hass, self._meter)
        # A pulse sensor at 3 m³ is no good suggestion for a meter at 8000.
        suggestion = value if value is not None and value >= last else None
        return self.async_show_form(
            step_id="reading",
            data_schema=self.add_suggested_values_to_schema(
                READING, user_input or {METER_NOW: suggestion}
            ),
            errors=errors,
            description_placeholders={"last": f"{last:g}"},
        )

    async def async_step_weather(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Temperature and forecast."""
        if user_input is not None:
            return self._save((CONF_TEMP, CONF_WEATHER), user_input)
        return self.async_show_form(
            step_id="weather",
            data_schema=self.add_suggested_values_to_schema(WEATHER, self.config_entry.data),
        )

    async def async_step_price(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Gas price, energy per m³ and the last bill."""
        m = self._manager
        if user_input is not None:
            if user_input.get(PRICE) is not None:
                m.save_costs({**m.prices, user_input[SINCE]: user_input[PRICE] / 100}, m.extras)
            return self._save((CONF_KWH, CONF_ANNUAL, CONF_SURCHARGE), user_input)
        since, price = list(m.prices.items())[-1] if m.prices else (None, None)
        schema = vol.Schema(
            {
                vol.Optional(PRICE): _number("ct/kWh", 0, 1000),
                vol.Required(SINCE): DateSelector(),
                **BILL,
                vol.Optional(CONF_SURCHARGE): _number("%", 0, 200),
            }
        )
        known = {
            **self.config_entry.data,
            PRICE: None if price is None else round(price * 100, 4),
            SINCE: since or f"{dt_util.now().year}-01-01",
        }
        return self.async_show_form(
            step_id="price", data_schema=self.add_suggested_values_to_schema(schema, known)
        )

    async def async_step_year(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Other heating costs: which year?"""
        if user_input is not None:
            self._year = user_input[YEAR]
            return await self.async_step_extras()
        now = dt_util.now().year
        years = sorted({*range(now - 4, now + 2), *map(int, self._manager.extras)}, reverse=True)
        schema = vol.Schema(
            {
                vol.Required(YEAR, default=str(now)): SelectSelector(
                    {"options": [str(y) for y in years], "mode": "dropdown"}
                )
            }
        )
        return self.async_show_form(step_id="year", data_schema=schema)

    async def async_step_extras(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Other heating costs of that year."""
        m = self._manager
        if user_input is not None:
            m.save_costs(m.prices, {**m.extras, self._year: _clean(user_input)})
            return self.async_create_entry(data=dict(self.config_entry.options))
        return self.async_show_form(
            step_id="extras",
            data_schema=self.add_suggested_values_to_schema(
                vol.Schema(AMOUNTS), m.extras.get(self._year, {})
            ),
            description_placeholders={"year": self._year},
        )

    async def async_step_own(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """The own part."""
        if user_input is not None:
            return self._save((CONF_HEAT, CONF_AREA, CONF_HEAT_RATIO), user_input)
        return self.async_show_form(
            step_id="own",
            data_schema=self.add_suggested_values_to_schema(OWN, self.config_entry.data),
        )
