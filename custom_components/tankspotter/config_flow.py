"""Guided setup in six steps, and the same questions again behind the cogwheel."""

from collections.abc import Mapping
from datetime import datetime, timedelta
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
    CONF_ANNUAL_LITERS,
    CONF_AREA,
    CONF_CAPACITY,
    CONF_COUNT,
    CONF_FUEL,
    CONF_HEAT,
    CONF_HEAT_RATIO,
    CONF_HIGH,
    CONF_KWH,
    CONF_METER,
    CONF_RATE,
    CONF_SURCHARGE,
    CONF_TEMP,
    CONF_WARN,
    CONF_WEATHER,
    CUBIC,
    DOMAIN,
    GAS,
    HOURS,
    KINDS,
    LEVEL,
    LITERS,
    METER_NOW,
    OIL,
    START_EXTRAS,
    START_LITERS,
    START_METER,
    START_PERCENT,
    START_PRICE,
    START_TIME,
    START_VOLUME,
    START_YEAR,
)
from .discover import find_heat, find_meters, find_oil_meter, find_outdoor, find_weather
from .manager import USUAL_RATE, Manager, read_count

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
OIL_METER = {
    LITERS: vol.Schema(
        {
            vol.Optional(CONF_METER): _sensor("volume", "water", "gas"),
            vol.Optional(METER_NOW): _number("L", 0, 1e8),
        }
    ),
    HOURS: vol.Schema(
        {
            # Many of these sensors have a unit but no device class.
            vol.Optional(CONF_METER): EntitySelector(
                {
                    "filter": [
                        {"domain": "sensor", "device_class": "duration"},
                        {"domain": "sensor", "unit_of_measurement": ["h", "min", "s"]},
                    ]
                }
            ),
            vol.Optional(METER_NOW): _number("h", 0, 1e7),
            vol.Optional(CONF_RATE): _number("L/h", 0.3, 200),
        }
    ),
}
OIL_START = {
    vol.Optional(START_VOLUME): _number("L", 0, 100000),
    vol.Required(START_TIME): DateTimeSelector(),
    vol.Optional(START_LITERS): _number("L", 0, 100000),
}
OIL_PRICE = {vol.Optional(PRICE): _number("ct/L", 0, 10000)}
OIL_ANNUAL = {vol.Optional(CONF_ANNUAL_LITERS): _number("L", 10, 1e6)}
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


def _reading(hass: HomeAssistant, source: str | None, count: str = CUBIC) -> float | None:
    state = hass.states.get(source) if source else None
    return read_count(state, count) if state else None


def _oil_meter(
    hass: HomeAssistant, count: str, user_input: dict[str, Any]
) -> tuple[dict[str, Any], dict[str, str]]:
    """Without an entry the sensor is right."""
    answers = _clean(user_input)
    if METER_NOW not in answers:
        value = _reading(hass, answers.get(CONF_METER), count)
        if value is not None:
            answers[METER_NOW] = value
    return answers, _missing(answers, METER_NOW)


def _start_errors(answers: Mapping[str, Any], current: float | None) -> dict[str, str]:
    """Does the first known level fit to the meter?"""
    first = answers.get(START_METER)
    age = dt_util.now() - _begin(answers)
    if age < timedelta(minutes=-1):
        return {START_TIME: "future"}
    if current is None:
        return {}
    if first is None and age > timedelta(hours=1):
        # Without it nobody knows how much was used since then.
        return {START_METER: "meter_needed"}
    if first is not None and first > current:
        return {START_METER: "meter_order"}
    return {}


def _begin(answers: Mapping[str, Any]) -> datetime:
    begin = dt_util.parse_datetime(answers[START_TIME])
    return begin.replace(tzinfo=dt_util.get_default_time_zone())


def _costs(price: Mapping[Any, Any], bill: Mapping[Any, Any]) -> vol.Schema:
    """Price and consumption of the fuel, and everything else on the bill."""
    return vol.Schema(
        {
            **price,
            **bill,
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
        """What is in the tank?"""
        return self.async_show_menu(step_id="user", menu_options=[GAS, OIL])

    async def async_step_gas(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Liquid gas with a gas meter."""
        self._data = {CONF_FUEL: GAS, CONF_COUNT: CUBIC}
        return await self.async_step_tank()

    async def async_step_oil(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Heating oil, often without any meter."""
        self._data = {CONF_FUEL: OIL}
        return await self.async_step_tank()

    async def async_step_tank(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """The tank itself."""
        oil = self._data[CONF_FUEL] == OIL
        errors = _missing(user_input, CONF_CAPACITY) if user_input is not None else {}
        if user_input is not None and not errors:
            self._data.update(user_input)
            return await (self.async_step_oil_count() if oil else self.async_step_source())
        return self.async_show_form(
            step_id="tank",
            data_schema=self.add_suggested_values_to_schema(
                _tank(), user_input or {CONF_NAME: "Öltank" if oil else "Gastank"}
            ),
            errors=errors,
        )

    async def async_step_oil_count(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """How does the owner know what was used?"""
        return self.async_show_menu(
            step_id="oil_count", menu_options=["oil_level", "oil_hours", "oil_liters"]
        )

    async def async_step_oil_level(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """No meter: read off the level now and then."""
        self._data |= {CONF_COUNT: LEVEL, CONF_METER: None}
        return await self.async_step_oil_start()

    async def async_step_oil_hours(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """The burner counts its hours."""
        return self._oil_meter_step(HOURS, user_input) or await self.async_step_oil_start()

    async def async_step_oil_liters(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """An oil meter."""
        return self._oil_meter_step(LITERS, user_input) or await self.async_step_oil_start()

    def _oil_meter_step(
        self, count: str, user_input: dict[str, Any] | None
    ) -> ConfigFlowResult | None:
        """Sensor and reading on one page. None when all is said."""
        self._data[CONF_COUNT] = count
        errors: dict[str, str] = {}
        if user_input is not None:
            user_input, errors = _oil_meter(self.hass, count, user_input)
            if not errors:
                self._data |= {CONF_METER: None, **user_input}
                return None
        found = find_oil_meter(self.hass, count)
        known = {CONF_METER: found, METER_NOW: _reading(self.hass, found, count)}
        if count == HOURS:
            known[CONF_RATE] = USUAL_RATE
        return self.async_show_form(
            step_id=f"oil_{count}",
            data_schema=self.add_suggested_values_to_schema(
                OIL_METER[count], _clean(known) if user_input is None else user_input
            ),
            errors=errors,
        )

    async def async_step_oil_start(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """The last delivery or a level that was read off, in litres."""
        errors: dict[str, str] = {}
        current = self._data.get(METER_NOW)
        if user_input is not None:
            answers = _clean(user_input)
            errors = _missing(answers, START_VOLUME) or _start_errors(answers, current)
            if not errors and answers[START_VOLUME] > self._data[CONF_CAPACITY]:
                errors = {START_VOLUME: "too_much"}
            if not errors:
                percent = answers.pop(START_VOLUME) / self._data[CONF_CAPACITY] * 100
                self._data |= {
                    **answers, START_PERCENT: percent, START_TIME: _begin(answers).isoformat()
                }
                return await self.async_step_weather()
        meter = {} if current is None else {vol.Optional(START_METER): _number(None, 0, 1e8)}
        return self.async_show_form(
            step_id="oil_start",
            data_schema=self.add_suggested_values_to_schema(
                vol.Schema({**OIL_START, **meter}),
                user_input or {START_TIME: dt_util.now().strftime("%Y-%m-%d %H:%M:%S")},
            ),
            errors=errors,
            description_placeholders={"reading": "" if current is None else f"{current:g}"},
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
            errors = _missing(answers, START_PERCENT) or _start_errors(
                answers, self._data[METER_NOW]
            )
            if not errors:
                self._data |= {**answers, START_TIME: _begin(answers).isoformat()}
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
            if self._data[CONF_FUEL] == OIL:
                return await self.async_step_oil_costs()
            return await self.async_step_costs()
        found = {CONF_TEMP: find_outdoor(self.hass), CONF_WEATHER: find_weather(self.hass)}
        return self.async_show_form(
            step_id="weather",
            data_schema=self.add_suggested_values_to_schema(WEATHER, _clean(found)),
        )

    async def async_step_costs(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Everything that is on the heating bill."""
        if user_input is not None:
            return await self._save_costs(user_input)
        price = {vol.Optional(PRICE): _number("ct/kWh", 0, 1000)}
        return self.async_show_form(step_id="costs", data_schema=_costs(price, BILL))

    async def async_step_oil_costs(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """The same with the price per litre."""
        if user_input is not None:
            return await self._save_costs(user_input)
        return self.async_show_form(
            step_id="oil_costs", data_schema=_costs(OIL_ANNUAL, OIL_PRICE)
        )

    async def _save_costs(self, user_input: dict[str, Any]) -> ConfigFlowResult:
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
        m = self._manager
        if m.fuel == GAS:
            special = ["source", "price"]
        else:
            special = [*([] if m.count == LEVEL else [f"oil_{m.count}"]), "oil_price"]
        return self.async_show_menu(
            step_id="init",
            menu_options=[
                "tank", *special[:-1], "weather", special[-1], "year", "own",
            ],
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

    async def async_step_oil_hours(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """The burner counts its hours."""
        return self._oil_meter_step(user_input)

    async def async_step_oil_liters(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """An oil meter."""
        return self._oil_meter_step(user_input)

    def _oil_meter_step(self, user_input: dict[str, Any] | None) -> ConfigFlowResult:
        """Another sensor or by hand, the count goes on from the reading."""
        m, errors = self._manager, {}
        if user_input is not None:
            given = _clean(user_input)
            if METER_NOW not in given and given.get(CONF_METER) == m.source:
                # Only the litres per hour were changed.
                return self._save((CONF_RATE,), given)
            user_input, errors = _oil_meter(self.hass, m.count, user_input)
            if not errors:
                try:
                    m.change_source(user_input.get(CONF_METER), user_input[METER_NOW])
                except ServiceValidationError as err:
                    errors[METER_NOW] = err.translation_key or "meter_order"
                else:
                    return self._save((CONF_METER, CONF_RATE), user_input)
        last = round(m.shown(*m.readings[-1][:2]), 2)
        known = dict(self.config_entry.data)
        return self.async_show_form(
            step_id=f"oil_{m.count}",
            data_schema=self.add_suggested_values_to_schema(
                OIL_METER[m.count], known if user_input is None else user_input
            ),
            errors=errors,
            description_placeholders={"last": f"{last:g}"},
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
        price = {vol.Optional(PRICE): _number("ct/kWh", 0, 1000)}
        return self._price_step("price", price, BILL, user_input)

    async def async_step_oil_price(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Oil price and the usual consumption."""
        return self._price_step("oil_price", OIL_PRICE, OIL_ANNUAL, user_input)

    def _price_step(
        self, step: str, price: Mapping[Any, Any], bill: Mapping[Any, Any], user_input: dict[str, Any] | None
    ) -> ConfigFlowResult:
        m = self._manager
        if user_input is not None:
            if user_input.get(PRICE) is not None:
                m.save_costs({**m.prices, user_input[SINCE]: user_input[PRICE] / 100}, m.extras)
            return self._save((*(str(key) for key in bill), CONF_SURCHARGE), user_input)
        since, paid = list(m.prices.items())[-1] if m.prices else (None, None)
        schema = vol.Schema(
            {
                **price,
                vol.Required(SINCE): DateSelector(),
                **bill,
                vol.Optional(CONF_SURCHARGE): _number("%", 0, 200),
            }
        )
        known = {
            **self.config_entry.data,
            PRICE: None if paid is None else round(paid * 100, 4),
            SINCE: since or f"{dt_util.now().year}-01-01",
        }
        return self.async_show_form(
            step_id=step, data_schema=self.add_suggested_values_to_schema(schema, known)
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
