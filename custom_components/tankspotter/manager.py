"""Keeps the book of one tank: readings, deliveries, prices."""

from collections.abc import Callable
from dataclasses import asdict
from datetime import date, datetime, timedelta
from typing import Any
from uuid import uuid4

from homeassistant.components.recorder import get_instance
from homeassistant.components.recorder.statistics import statistics_during_period
from homeassistant.components.weather import WeatherEntityFeature
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    ATTR_UNIT_OF_MEASUREMENT,
    UnitOfTemperature,
    UnitOfTime,
    UnitOfVolume,
)
from homeassistant.core import CALLBACK_TYPE, Event, EventStateChangedData, HomeAssistant, State, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import entity_registry as er, issue_registry as ir
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import (
    async_call_later,
    async_track_state_change_event,
    async_track_time_interval,
)
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
from homeassistant.util.unit_conversion import (
    DurationConverter,
    TemperatureConverter,
    VolumeConverter,
)

from .const import (
    CALM_SECONDS,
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
    DETAILED,
    DOMAIN,
    GAS,
    HOURS,
    LEVEL,
    LITERS,
    METER_NOW,
    OIL,
    REFRESH,
    SAVE_SECONDS,
    SILENT_DAYS,
    START_EXTRAS,
    START_LITERS,
    START_METER,
    START_PERCENT,
    START_PRICE,
    START_TIME,
    START_YEAR,
    STATISTICS,
)
from .engine import (
    OIL_CO2_PER_LITER,
    OIL_KWH_PER_LITER,
    Book,
    Engine,
    Fill,
    Settings,
    count_levels,
    propane_factor,
    summarize,
)

# Units of the meter, and what turns other units into them.
UNITS = {
    CUBIC: (UnitOfVolume.CUBIC_METERS, VolumeConverter),
    LITERS: (UnitOfVolume.LITERS, VolumeConverter),
    HOURS: (UnitOfTime.HOURS, DurationConverter),
}
# A burner for a family home, until the receipts say more.
USUAL_RATE = 2.0

type TankSpotterConfigEntry = ConfigEntry[Manager]


def refuse(key: str) -> ServiceValidationError:
    """An entry that cannot be right, explained in the user's language."""
    return ServiceValidationError(translation_domain=DOMAIN, translation_key=key)


def read_count(state: State, count: str = CUBIC) -> float | None:
    """The value of a meter in cubic metres, litres or hours."""
    try:
        value = float(state.state)
    except ValueError:
        return None
    target, converter = UNITS[count]
    unit = state.attributes.get(ATTR_UNIT_OF_MEASUREMENT)
    if unit and unit != target and unit in converter.VALID_UNITS:
        value = converter.convert(value, unit, target)
    return value if 0 <= value < 1e9 else None


class Manager:
    """One tank."""

    def __init__(self, hass: HomeAssistant, entry: TankSpotterConfigEntry) -> None:
        self.hass, self.entry = hass, entry
        self.signal = f"{DOMAIN}_{entry.entry_id}"
        self._store: Store[dict[str, Any]] = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}")
        # Time, cubic metres, entered by hand
        self.readings: list[list[Any]] = []
        self.fills: list[dict[str, Any]] = []
        self.prices: dict[str, float] = {}
        self.extras: dict[str, dict[str, float]] = {}
        # What has to be added to the sensor, and the sensor this belongs to.
        self.offset = 0.0
        self.raw: float | None = None
        self.watched: str | None = None
        # Sensor and difference before the counter seemed to start again.
        self.before: list[float] | None = None
        # After a new meter was installed: since when, and the difference.
        self.swaps: list[list[float]] = []
        # Temperatures seen by ourselves, sum and count per day.
        self.felt: dict[str, list[float]] = {}
        self.temps: dict[date, float] = {}
        self.outlook: dict[date, float] = {}
        self.heat: dict[date, float] = {}
        self.engine: Engine
        self.table: dict[date, dict[str, float | None]] = {}
        self._calm: CALLBACK_TYPE | None = None
        self._off: list[Callable[[], None]] = []

    # --- life -----------------------------------------------------------------

    @property
    def settings(self) -> Settings:
        """What the engine needs to know."""
        d = self.entry.data
        elevation = self.hass.config.elevation
        if self.fuel == OIL:
            annual = d.get(CONF_ANNUAL_LITERS)
            kind = {
                "factor": d.get(CONF_RATE, USUAL_RATE) if self.count == HOURS else 1.0,
                "kwh_per_liter": OIL_KWH_PER_LITER,
                "co2_per_liter": OIL_CO2_PER_LITER,
                "annual_kwh": annual and annual * OIL_KWH_PER_LITER,
                "price_by_liter": True,
                "by_level": self.count == LEVEL,
            }
            if self.count == HOURS:
                # The nozzle is a rough guess, only the receipts really know.
                kind |= {"factor_sigma": 0.25, "factor_limit": 2.0, "learn_levels": True}
        else:
            kind = {
                "factor": propane_factor(elevation),
                "kwh_per_m3": d.get(CONF_KWH),
                "annual_kwh": d.get(CONF_ANNUAL),
            }
        return Settings(
            capacity=d[CONF_CAPACITY],
            warn=d.get(CONF_WARN, 30),
            high=d.get(CONF_HIGH, 30),
            elevation=elevation,
            surcharge=d.get(CONF_SURCHARGE, 0),
            heat_ratio=d.get(CONF_HEAT_RATIO, 45),
            area=d.get(CONF_AREA, 0),
            **kind,
        )

    @property
    def fuel(self) -> str:
        """Gas or oil."""
        return self.entry.data.get(CONF_FUEL, GAS)

    @property
    def count(self) -> str:
        """What the meter counts. LEVEL means there is none."""
        return self.entry.data.get(CONF_COUNT, CUBIC)

    @property
    def source(self) -> str | None:
        """The meter, if Home Assistant can read it."""
        return self.entry.data.get(CONF_METER)

    async def async_start(self) -> None:
        """Load the book and watch the meter."""
        data = await self._store.async_load()
        if data is None:
            self._begin()
            await self._store.async_save(self._data())
        else:
            for key, value in data.items():
                setattr(self, key, value)
        self.rebuild()
        if self.source:
            self._off.append(
                async_track_state_change_event(self.hass, self.source, self._on_meter)
            )
            if state := self.hass.states.get(self.source):
                self._read(state)
        self._off.append(
            async_track_time_interval(self.hass, self._on_time, REFRESH, cancel_on_shutdown=True)
        )
        self._off.append(
            async_track_time_interval(
                self.hass, self.async_statistics, STATISTICS, cancel_on_shutdown=True
            )
        )
        # The recorder may still be busy while Home Assistant starts.
        self._off.append(async_at_started(self.hass, self.async_statistics))
        self._off.append(async_at_started(self.hass, self._check_entities))

    async def async_stop(self) -> None:
        """Stop watching and save."""
        if self._calm:
            self._calm()
        while self._off:
            self._off.pop()()
        await self._store.async_save(self._data())

    async def async_remove(self) -> None:
        """Forget everything."""
        await self._store.async_remove()

    def _begin(self) -> None:
        """Turn the answers of the setup into the first entries."""
        d, now = self.entry.data, dt_util.utcnow().timestamp()
        begin = dt_util.parse_datetime(d.get(START_TIME) or "") or dt_util.utcnow()
        begin = min(now, begin.timestamp())
        current = d.get(METER_NOW)
        if current is None and self.source and (state := self.hass.states.get(self.source)):
            current = read_count(state, self.count)
        first = d.get(START_METER)
        if self.count == LEVEL:
            first = None
        elif first is None:
            first, begin = current or 0.0, now
        self.readings = [] if first is None else [[begin, first, True]]
        if current is not None and now - begin > 60 and current >= first:
            self.readings.append([now, current, True])
        self.fills = [
            {
                "id": "start",
                "ts": begin,
                "percent": d[START_PERCENT],
                "liters": d.get(START_LITERS),
                "meter": first,
                "cost": None,
            }
        ]
        if d.get(START_PRICE) is not None:
            self.prices = {f"{self._day(begin).year}-01-01": d[START_PRICE]}
        if d.get(START_EXTRAS):
            self.extras = {str(int(d[START_YEAR])): dict(d[START_EXTRAS])}
        self.watched = self.source
        if d.get(METER_NOW) is not None and self.source:
            if state := self.hass.states.get(self.source):
                self.raw = read_count(state, self.count)
            if self.raw is not None:
                self.offset = d[METER_NOW] - self.raw

    def _data(self) -> dict[str, Any]:
        return {
            "readings": self.readings,
            "fills": self.fills,
            "prices": self.prices,
            "extras": self.extras,
            "offset": self.offset,
            "raw": self.raw,
            "watched": self.watched,
            "before": self.before,
            "swaps": self.swaps,
            "felt": self.felt,
        }

    # --- meter ----------------------------------------------------------------

    @callback
    def _on_meter(self, event: Event[EventStateChangedData]) -> None:
        if state := event.data["new_state"]:
            self._read(state)

    @callback
    def _read(self, state: State) -> None:
        raw = read_count(state, self.count)
        if raw is None:
            return
        last = self.readings[-1] if self.readings else None
        if self.watched != self.source or self.raw is None:
            # A sensor we do not know yet goes on where the meter was.
            if last and (self.watched != self.source or raw + self.offset < last[1]):
                self.offset = last[1] - raw
            self.watched, self.raw = self.source, raw
        value, now = raw + self.offset, state.last_updated_timestamp
        # A sensor that goes mad for a moment must not empty the tank.
        if last and self._too_much(value - last[1], now - last[0]):
            # Or it only said zero for a moment and is back now.
            if self.before is None or raw < self.before[0]:
                return
            value = raw + self.before[1]
            if self._too_much(value - last[1], now - last[0]):
                return
            self.offset, self.before = self.before[1], None
            self.raw = raw
        if raw < self.raw:
            # Small steps back are noise, a big one is a counter that starts again.
            if raw > self.raw * 0.9:
                return
            self.before = [self.raw, self.offset]
            self.offset += self.raw - raw
            value = raw + self.offset
        self.raw = raw
        if last and value < last[1]:
            return
        if last:
            now = max(now, last[0] + 0.001)
        # Within an hour the newest reading is enough.
        if last and not last[2] and int(last[0] // 3600) == int(now // 3600):
            self.readings.pop()
        self.readings.append([now, value, False])
        self._thin()
        self._store.async_delay_save(self._data, SAVE_SECONDS)
        if self._calm is None:
            self._calm = async_call_later(self.hass, CALM_SECONDS, self._calmed)

    def _too_much(self, gas: float, seconds: float) -> bool:
        """A third of the tank every day is no heating, it is a mistake."""
        days = max(1.0, seconds / 86400)
        return gas * self.engine.factor / days > self.entry.data[CONF_CAPACITY] / 3

    @callback
    def _calmed(self, _now: datetime) -> None:
        self._calm = None
        self.refresh()

    def _thin(self) -> None:
        """Older days keep their last reading only."""
        limit = self.readings[-1][0] - DETAILED
        kept: list[list[Any]] = []
        for reading in self.readings:
            if (
                kept
                and reading[0] < limit
                and not kept[-1][2]
                and self._day(kept[-1][0]) == self._day(reading[0])
            ):
                kept.pop()
            kept.append(reading)
        self.readings = kept

    @staticmethod
    def _day(ts: float) -> date:
        return dt_util.as_local(dt_util.utc_from_timestamp(ts)).date()

    @callback
    def set_meter(self, value: float, when: datetime | None = None) -> None:
        """Enter what the meter shows, now or at an earlier moment."""
        if self.count == LEVEL:
            raise refuse("no_meter")
        now = dt_util.utcnow().timestamp()
        ts = now if when is None else dt_util.as_utc(when).timestamp()
        if ts > now + 60:
            raise refuse("future")
        value += self._swapped(ts)
        before = [r for r in self.readings if r[0] <= ts]
        after = [r for r in self.readings if r[0] > ts]
        if before and self._too_much(value - before[-1][1], ts - before[-1][0]):
            raise refuse("meter_jump")
        if self.source and self.raw is not None and now - ts < 3600:
            # The meter in the cellar is right, the sensor counts from somewhere else.
            manual = [r for r in before if r[2]]
            if manual and value < manual[-1][1]:
                raise refuse("meter_order")
            shift = value - (self.raw + self.offset)
            self.offset += shift
            for reading in self.readings:
                if not reading[2] and (not manual or reading[0] > manual[-1][0]):
                    reading[1] = max(manual[-1][1] if manual else 0, reading[1] + shift)
            self.readings = [r for r in self.readings if r[1] <= value]
            before, after = self.readings, []
        elif (before and value < before[-1][1]) or (after and value > after[0][1]):
            raise refuse("meter_order")
        before = [r for r in before if ts - r[0] >= 60]
        self.readings = [*before, [ts, value, True], *after]
        self.changed()

    def _swapped(self, ts: float) -> float:
        """Difference between our count and the meter that hung there at that time."""
        return next((shift for since, shift in reversed(self.swaps) if since <= ts), 0.0)

    def shown(self, ts: float, value: float) -> float:
        """What the meter itself showed."""
        return value - self._swapped(ts)

    @callback
    def swap_meter(self, start: float, end: float | None = None) -> None:
        """A new meter was installed. Our own count simply goes on."""
        if self.count == LEVEL:
            raise refuse("no_meter")
        if end is not None:
            self.set_meter(end)
        now = dt_util.utcnow().timestamp()
        count = self.readings[-1][1] if end is not None else self.engine.meter_at(now)
        self.swaps.append([now, (count or 0.0) - start])
        self.changed()

    @callback
    def change_source(self, source: str | None, value: float) -> None:
        """Count with another sensor, or by hand, from this reading on."""
        self.set_meter_only(value)
        state = self.hass.states.get(source) if source else None
        self.raw = read_count(state, self.count) if state else None
        self.offset = 0.0 if self.raw is None else self.readings[-1][1] - self.raw
        self.watched = source
        self.changed()

    @callback
    def set_meter_only(self, value: float) -> None:
        """Enter a reading without matching the sensor."""
        raw, self.raw = self.raw, None
        try:
            self.set_meter(value)
        except ServiceValidationError:
            self.raw = raw
            raise

    @callback
    def delete_reading(self, ts: float) -> None:
        """Remove a reading that was entered by mistake."""
        rest = [r for r in self.readings if abs(r[0] - ts) > 0.5 or not r[2]]
        if len(rest) == len(self.readings):
            raise refuse("unknown_reading")
        # Deliveries without an own reading need one before them.
        needed = [f["ts"] for f in self.fills if f["meter"] is None]
        if not rest or (needed and rest[0][0] > min(needed)):
            raise refuse("last_reading")
        self.readings = rest
        self.changed()

    # --- deliveries and money -------------------------------------------------

    @callback
    def save_fill(
        self,
        when: datetime,
        percent: float | None = None,
        liters: float | None = None,
        meter: float | None = None,
        cost: float | None = None,
        fill_id: str | None = None,
    ) -> str:
        """Enter or correct a receipt."""
        ts = dt_util.as_utc(when).timestamp()
        if ts > dt_util.utcnow().timestamp() + 60:
            raise refuse("future")
        others = [f for f in self.fills if f["id"] != fill_id]
        if fill_id and len(others) == len(self.fills):
            raise refuse("unknown_fill")
        if percent is None and (
            liters is None or not any(f["percent"] is not None and f["ts"] < ts for f in others)
        ):
            raise refuse("percent_needed")
        if self.count == LEVEL:
            meter = None
        elif meter is not None:
            count = meter + self._swapped(ts)
            known = self.engine.meter_at(ts)
            if known is None or abs(known - count) > 0.005:
                self.set_meter(meter, when)
            meter = count
        elif self.engine.meter_at(ts) is None:
            raise refuse("meter_needed")
        fill_id = fill_id or uuid4().hex[:8]
        self.fills = sorted(
            [
                *others,
                {"id": fill_id, "ts": ts, "percent": percent, "liters": liters, "meter": meter, "cost": cost},
            ],
            key=lambda f: f["ts"],
        )
        self.changed()
        return fill_id

    @callback
    def delete_fill(self, fill_id: str) -> None:
        """Remove a receipt. One known level has to stay."""
        rest = [f for f in self.fills if f["id"] != fill_id]
        if len(rest) == len(self.fills):
            raise refuse("unknown_fill")
        if not rest or rest[0]["percent"] is None:
            raise refuse("last_fill")
        self.fills = rest
        self.changed()

    @callback
    def save_costs(self, prices: dict[str, float], extras: dict[str, dict[str, float]]) -> None:
        """Replace prices and other heating costs."""
        self.prices = dict(sorted(prices.items()))
        self.extras = {y: v for y, v in sorted(extras.items()) if v}
        self.changed()

    # --- results --------------------------------------------------------------

    @callback
    def changed(self) -> None:
        """The book has a new entry."""
        self.refresh()
        self._store.async_delay_save(self._data, 1)

    @callback
    def _on_time(self, _now: datetime) -> None:
        self._feel()
        self.refresh()

    def _feel(self) -> None:
        """Note the temperature ourselves, not every sensor has statistics."""
        value = None
        if state := self.hass.states.get(self.entry.data.get(CONF_TEMP) or ""):
            unit = state.attributes.get(ATTR_UNIT_OF_MEASUREMENT)
            value = state.state
        elif state := self.hass.states.get(self.entry.data.get(CONF_WEATHER) or ""):
            unit = state.attributes.get("temperature_unit")
            value = state.attributes.get("temperature")
        try:
            degrees = self._celsius(float(value), unit)
        except (TypeError, ValueError):
            return
        if -60 < degrees < 60:
            seen = self.felt.setdefault(dt_util.now().date().isoformat(), [0.0, 0])
            self.felt[dt_util.now().date().isoformat()] = [seen[0] + degrees, seen[1] + 1]

    @staticmethod
    def _celsius(value: float, unit: str | None) -> float:
        if unit == UnitOfTemperature.FAHRENHEIT:
            return TemperatureConverter.convert(value, unit, UnitOfTemperature.CELSIUS)
        return value

    @callback
    def refresh(self) -> None:
        """Calculate and tell everyone."""
        self.rebuild()
        async_dispatcher_send(self.hass, self.signal)

    def rebuild(self) -> None:
        """Calculate everything from the book."""
        now, tz, settings = dt_util.utcnow().timestamp(), dt_util.get_default_time_zone(), self.settings
        book = Book(
            readings=[(r[0], r[1]) for r in self.readings],
            temps={
                **{date.fromisoformat(k): v[0] / v[1] for k, v in self.felt.items()},
                **self.temps,
            },
            outlook=self.outlook,
            heat=self.heat,
            prices=[(date.fromisoformat(k), v) for k, v in self.prices.items()],
            extras={int(k): v for k, v in self.extras.items()},
        )
        known, doubtful = {f["id"]: f["meter"] for f in self.fills if f["meter"] is not None}, []
        if self.count == LEVEL:
            levels = [Fill(f["id"], f["ts"], 0, f["percent"], f["liters"]) for f in self.fills]
            book.readings, doubtful = count_levels(levels, settings.capacity)
            read = [f.id for f in sorted(levels, key=lambda f: f.ts) if f.percent is not None]
            known = {i: used for i, (_, used) in zip(read, book.readings, strict=True)}
        # Where nobody looked at the meter, the readings around tell its value.
        rough = Engine(book, settings, now, tz) if len(known) < len(self.fills) else None
        for f in self.fills:
            meter = known.get(f["id"])
            if meter is None and rough is not None:
                meter = rough.meter_at(f["ts"])
            if meter is not None:
                book.fills.append(Fill(f["id"], f["ts"], meter, f["percent"], f["liters"], f["cost"]))
        self.engine = Engine(book, settings, now, tz)
        self.engine.doubtful += doubtful
        self.table = self.engine.table()

    def total(self, first: date, last: date) -> dict[str, float | None]:
        """Add up some days."""
        return summarize(
            (row for day, row in self.table.items() if first <= day <= last), self.settings.area
        )

    async def async_statistics(self, _now: Any = None) -> None:
        """Fetch daily temperatures and the own heat from the long-term statistics."""
        await self._async_outlook()
        temp, heat = self.entry.data.get(CONF_TEMP), self.entry.data.get(CONF_HEAT)
        ids = {i for i in (temp, heat) if i}
        if not ids:
            self.refresh()
            return
        begin = dt_util.start_of_local_day() - timedelta(days=3 * 365)
        try:
            found = await get_instance(self.hass).async_add_executor_job(
                statistics_during_period,
                self.hass,
                begin,
                None,
                ids,
                "day",
                {"temperature": "°C", "energy": "kWh"},
                {"mean", "change"},
            )
        except (HomeAssistantError, KeyError, RuntimeError):
            return
        if temp:
            self.temps = {
                self._day(r["start"]): r["mean"] for r in found.get(temp, []) if r.get("mean") is not None
            }
        if heat:
            self.heat = {
                self._day(r["start"]): max(0.0, r["change"])
                for r in found.get(heat, [])
                if r.get("change") is not None
            }
        self.refresh()

    async def _async_outlook(self) -> None:
        """Ask the weather for the next days."""
        weather = self.entry.data.get(CONF_WEATHER)
        state = self.hass.states.get(weather) if weather else None
        if state is None:
            self.outlook = {}
            return
        can = state.attributes.get("supported_features", 0)
        kind = next(
            (
                name
                for feature, name in (
                    (WeatherEntityFeature.FORECAST_DAILY, "daily"),
                    (WeatherEntityFeature.FORECAST_HOURLY, "hourly"),
                    (WeatherEntityFeature.FORECAST_TWICE_DAILY, "twice_daily"),
                )
                if can & feature
            ),
            None,
        )
        if kind is None:
            return
        try:
            answer = await self.hass.services.async_call(
                "weather",
                "get_forecasts",
                {"entity_id": weather, "type": kind},
                blocking=True,
                return_response=True,
            )
        except HomeAssistantError:
            return
        days: dict[date, list[float]] = {}
        for item in (answer.get(weather) or {}).get("forecast") or []:
            when = dt_util.parse_datetime(str(item.get("datetime")))
            if when is None or item.get("temperature") is None:
                continue
            values = days.setdefault(dt_util.as_local(when).date(), [])
            values.append(item["temperature"])
            if item.get("templow") is not None:
                values.append(item["templow"])
        unit = state.attributes.get("temperature_unit")
        # A few evening hours are no whole day.
        self.outlook = {
            day: self._celsius(sum(v) / len(v), unit)
            for day, v in days.items()
            if kind != "hourly" or len(v) >= 20
        }

    @callback
    def _check_entities(self, _hass: HomeAssistant) -> None:
        """Tell the owner when a chosen entity is gone."""
        registry = er.async_get(self.hass)
        gone = [
            entity
            for key in (CONF_METER, CONF_TEMP, CONF_WEATHER, CONF_HEAT)
            if (entity := self.entry.data.get(key))
            and self.hass.states.get(entity) is None
            and registry.async_get(entity) is None
        ]
        issue = f"missing_{self.entry.entry_id}"
        if gone:
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                issue,
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key="missing_entity",
                translation_placeholders={"tank": self.entry.title, "entities": ", ".join(gone)},
            )
        else:
            ir.async_delete_issue(self.hass, DOMAIN, issue)

    @property
    def silent_days(self) -> int:
        """How long the sensor has not counted. Zero while all is well."""
        if not self.source or not self.readings:
            return 0
        days = int((dt_util.utcnow().timestamp() - self.readings[-1][0]) / 86400)
        return days if days >= SILENT_DAYS else 0

    # --- for card and actions -------------------------------------------------

    def snapshot(self) -> dict[str, Any]:
        """Everything the card shows."""
        e, s = self.engine, self.settings
        level, unusual = e.level_at(e.now), e.unusual()
        today = e.day_of(e.now)
        months: dict[str, list] = {}
        for day, row in self.table.items():
            months.setdefault(day.isoformat()[:7], []).append(row)
        week = self.total(today - timedelta(days=7), today - timedelta(days=1))
        curve = []
        if e.fills:
            begin = max(e.fills[0].ts, e.now - 730 * 86400)
            step = max(86400, (e.now - begin) / 180)
            moments = {e.now, *(begin + i * step for i in range(int((e.now - begin) / step) + 1))}
            for fill in e.fills:
                # A delivery is a step: right before and right after.
                moments |= {t for t in (fill.ts - 60, fill.ts) if t >= begin}
            curve = [
                [round(ts), round(at[0] / s.capacity * 100, 1)]
                for ts in sorted(moments)
                if (at := e.level_at(ts))
            ]
        path = e.forecast(s.capacity * s.warn / 100)
        reach = e.reach()
        return {
            "entry_id": self.entry.entry_id,
            "name": self.entry.title,
            "fuel": self.fuel,
            "count": self.count,
            "currency": self.hass.config.currency,
            "capacity": s.capacity,
            "warn": s.warn,
            "manual": self.source is None,
            "liters": level and round(level[0]),
            "percent": level and round(level[0] / s.capacity * 100, 1),
            "spread": level and round(level[1] / s.capacity * 100, 1),
            "reach": {k: v and v.isoformat() for k, v in reach.items()},
            "per_day": week["liters"] / week["days"] if week["days"] else None,
            "factor": round(e.factor, 3),
            "calibrated": e.calibrated,
            "kwh_per_m3": round(e.kwh_per_m3, 2),
            "unusual": unusual,
            "meter": [e.readings[-1][0], round(self.shown(*e.readings[-1]), 2)] if e.readings else None,
            "silent": self.silent_days,
            "readings": [
                [r[0], round(self.shown(r[0], r[1]), 2)] for r in reversed(self.readings) if r[2]
            ][:60],
            "fills": [
                {**asdict(f), "meter": round(self.shown(f.ts, f.meter), 2), "doubtful": f.id in e.doubtful,
                 "read": next(x["meter"] is not None for x in self.fills if x["id"] == f.id)}
                for f in reversed(e.fills)
            ],
            "months": {k: summarize(v, s.area) for k, v in months.items()},
            "days": [
                [d.isoformat(), round(r["liters"], 1), r["temp"] is not None and round(r["temp"], 1), r["share"]]
                for d, r in list(self.table.items())[-60:]
            ],
            "model": e.model and [e.model.base * e.factor, e.model.slope * e.factor],
            "curve": curve,
            "path": [
                [round(e.start(d + timedelta(days=1))), round(v / s.capacity * 100, 1)]
                for d, v in [*path[: -1 : max(1, len(path) // 90)], *path[-1:]]
            ],
            "price": e.price(today),
            "prices": self.prices,
            "extras": self.extras,
            "surcharge": s.surcharge,
            "area": s.area,
        }
