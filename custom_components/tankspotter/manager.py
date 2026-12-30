"""Keeps the book of one tank: readings, deliveries, prices."""

from collections.abc import Callable
from dataclasses import asdict
from datetime import date, datetime, timedelta
from typing import Any
from uuid import uuid4

from homeassistant.components.recorder import get_instance
from homeassistant.components.recorder.statistics import statistics_during_period
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import ATTR_UNIT_OF_MEASUREMENT, UnitOfVolume
from homeassistant.core import CALLBACK_TYPE, Event, EventStateChangedData, HomeAssistant, State, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import (
    async_call_later,
    async_track_state_change_event,
    async_track_time_interval,
)
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
from homeassistant.util.unit_conversion import VolumeConverter

from .const import (
    CALM_SECONDS,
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
    DETAILED,
    DOMAIN,
    METER_NOW,
    REFRESH,
    SAVE_SECONDS,
    START_METER,
    START_PERCENT,
    START_TIME,
    STATISTICS,
)
from .engine import Book, Engine, Fill, Settings, propane_factor, summarize

type TankSpotterConfigEntry = ConfigEntry[Manager]


def refuse(key: str) -> ServiceValidationError:
    """An entry that cannot be right, explained in the user's language."""
    return ServiceValidationError(translation_domain=DOMAIN, translation_key=key)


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
        self.offset = 0.0
        self.raw: float | None = None
        self.temps: dict[date, float] = {}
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
        return Settings(
            capacity=d[CONF_CAPACITY],
            warn=d.get(CONF_WARN, 30),
            factor=propane_factor(elevation),
            kwh_per_m3=d.get(CONF_KWH),
            high=d.get(CONF_HIGH, 30),
            elevation=elevation,
            surcharge=d.get(CONF_SURCHARGE, 0),
            heat_ratio=d.get(CONF_HEAT_RATIO, 45),
            area=d.get(CONF_AREA, 0),
            annual_kwh=d.get(CONF_ANNUAL),
        )

    @property
    def source(self) -> str | None:
        """The gas meter, if Home Assistant can read it."""
        return self.entry.data.get(CONF_METER)

    async def async_start(self) -> None:
        """Load the book and watch the meter."""
        data = await self._store.async_load()
        if data is None:
            self._begin()
        else:
            for key in ("readings", "fills", "prices", "extras", "offset", "raw"):
                setattr(self, key, data[key])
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
            current = self.cubic(state)
        first = d.get(START_METER)
        if first is None:
            first, begin = current or 0.0, now
        self.readings = [[begin, first, True]]
        if current is not None and now - begin > 60 and current >= first:
            self.readings.append([now, current, True])
        self.fills = [
            {"id": "start", "ts": begin, "percent": d[START_PERCENT], "liters": None, "meter": first, "cost": None}
        ]
        if d.get(METER_NOW) is not None and self.source:
            if state := self.hass.states.get(self.source):
                self.raw = self.cubic(state)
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
        }

    # --- meter ----------------------------------------------------------------

    @staticmethod
    def cubic(state: State) -> float | None:
        """The value of a meter in cubic metres."""
        try:
            value = float(state.state)
        except ValueError:
            return None
        unit = state.attributes.get(ATTR_UNIT_OF_MEASUREMENT)
        if unit and unit != UnitOfVolume.CUBIC_METERS and unit in VolumeConverter.VALID_UNITS:
            value = VolumeConverter.convert(value, unit, UnitOfVolume.CUBIC_METERS)
        return value if 0 <= value < 1e9 else None

    @callback
    def _on_meter(self, event: Event[EventStateChangedData]) -> None:
        if state := event.data["new_state"]:
            self._read(state)

    @callback
    def _read(self, state: State) -> None:
        raw = self.cubic(state)
        if raw is None:
            return
        if self.raw is not None and raw < self.raw:
            # Small steps back are noise, a big one is a counter that starts again.
            if raw > self.raw * 0.9:
                return
            self.offset += self.raw - raw
        self.raw = raw
        value, now = raw + self.offset, state.last_updated_timestamp
        last = self.readings[-1] if self.readings else None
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
        now = dt_util.utcnow().timestamp()
        ts = now if when is None else dt_util.as_utc(when).timestamp()
        if ts > now + 60:
            raise refuse("future")
        before = [r for r in self.readings if r[0] <= ts]
        after = [r for r in self.readings if r[0] > ts]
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
        if before:
            days = max(1.0, (ts - before[-1][0]) / 86400)
            # A third of the tank every day is no heating, it is a slip of the pen.
            if (value - before[-1][1]) * self.engine.factor / days > self.entry.data[CONF_CAPACITY] / 3:
                raise refuse("meter_jump")
        before = [r for r in before if ts - r[0] >= 60]
        self.readings = [*before, [ts, value, True], *after]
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
        if meter is not None:
            known = self.engine.meter_at(ts)
            if known is None or abs(known - meter) > 0.005:
                self.set_meter(meter, when)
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
        """Replace gas prices and other heating costs."""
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
        self.refresh()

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
            temps=self.temps,
            heat=self.heat,
            prices=[(date.fromisoformat(k), v) for k, v in self.prices.items()],
            extras={int(k): v for k, v in self.extras.items()},
        )
        # Where nobody looked at the meter, the readings around tell its value.
        rough = Engine(book, settings, now, tz) if any(f["meter"] is None for f in self.fills) else None
        for f in self.fills:
            meter = f["meter"] if rough is None or f["meter"] is not None else rough.meter_at(f["ts"])
            if meter is not None:
                book.fills.append(Fill(f["id"], f["ts"], meter, f["percent"], f["liters"], f["cost"]))
        self.engine = Engine(book, settings, now, tz)
        self.table = self.engine.table()

    def total(self, first: date, last: date) -> dict[str, float | None]:
        """Add up some days."""
        return summarize(
            (row for day, row in self.table.items() if first <= day <= last), self.settings.area
        )

    async def async_statistics(self, _now: Any = None) -> None:
        """Fetch daily temperatures and the own heat from the long-term statistics."""
        temp, heat = self.entry.data.get(CONF_TEMP), self.entry.data.get(CONF_HEAT)
        ids = {i for i in (temp, heat) if i}
        if not ids:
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
            "meter": [e.readings[-1][0], round(e.readings[-1][1], 2)] if e.readings else None,
            "fills": [
                {**asdict(f), "meter": round(f.meter, 2), "doubtful": f.id in e.doubtful,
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
