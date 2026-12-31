"""The arithmetic of TankSpotter. Knows nothing about Home Assistant.

The tank works like a bank account: every delivery is a deposit, the meter is
the withdrawal and the balance is the level. Two things make it better than
a simple subtraction:

* The conversion from cubic metres to litres calibrates itself. Between two
  deliveries the missing litres are known from the receipts, the cubic metres
  from the meter.
* Consumption is split into a fixed part (hot water) and a part that grows with
  the cold (heating). That gives fair months from few readings and a forecast
  that knows the difference between January and May.

The meter counts cubic metres of gas, litres of oil or the hours of a burner.
An oil tank without any meter works too: every level that was read off tells
how much was used since the one before.
"""

from bisect import bisect_right
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, tzinfo
from itertools import pairwise
from math import exp, sqrt

DAY = 86400.0
# Below this outdoor temperature houses are heated.
HEATING_LIMIT = 15.0
# Fixed part divided by the part per degree, so that hot water takes a quarter
# of a usual year (about 2800 degree days). Only used until real data say more.
SHAPE = 2800 / 365 / 3
# How many days of data that assumption is worth.
SHAPE_DAYS = 15.0
# The same for the yearly consumption on the last bill.
BILL_DAYS = 45.0
# Mean temperatures in the middle of each month, Germany at 250 m.
NORMALS = (1.0, 2.0, 5.3, 9.4, 13.6, 16.9, 18.8, 18.4, 14.4, 9.8, 5.3, 2.0)

# One standard deviation of a level on a receipt, in percent of the tank.
LEVEL_SIGMA = 1.0
# One standard deviation of the assumed conversion.
FACTOR_SIGMA = 0.04
# A calibration further away than this comes from a wrong entry.
FACTOR_LIMIT = 0.25

# Gross calorific value, the one heating bills use.
PROPANE_KWH_PER_LITER = 7.09
PROPANE_CO2_PER_LITER = 1.52
# Heating oil: what German heating bills calculate with.
OIL_KWH_PER_LITER = 10.0
OIL_CO2_PER_LITER = 2.68
# Nobody reads a level exactly. More oil than before by this part of the tank
# is no inaccuracy any more but a delivery that was not entered.
RISE = 0.05
# Bills share 30 % of the costs by floor area and 70 % by consumption.
BY_AREA = 0.3
MAX_FORECAST = 730


def propane_factor(elevation: float = 250) -> float:
    """Litres of liquid propane in one cubic metre at the meter (15 °C, 50 mbar)."""
    air = 1013.25 * exp(-elevation / 8400)
    return 2.01 * 273.15 / 288.15 * (air + 50) / 1013.25 / 0.507


@dataclass
class Fill:
    """One delivery, or the level at the start."""

    id: str
    ts: float
    meter: float
    percent: float | None = None
    liters: float | None = None
    cost: float | None = None


@dataclass
class Settings:
    """What the owner told us about tank and house."""

    capacity: float
    warn: float = 30
    factor: float = 3.8
    kwh_per_m3: float | None = None
    kwh_per_liter: float = PROPANE_KWH_PER_LITER
    co2_per_liter: float = PROPANE_CO2_PER_LITER
    # One standard deviation of the conversion before any receipt, as a part.
    factor_sigma: float = FACTOR_SIGMA
    factor_limit: float = FACTOR_LIMIT
    # Entered prices are per litre (oil) and not per kWh (gas).
    price_by_liter: bool = False
    # Levels between two deliveries help to calibrate, too.
    learn_levels: bool = False
    # No meter, consumption is what is missing between two known levels.
    by_level: bool = False
    high: float = 30
    elevation: float = 250
    surcharge: float = 0
    # Heat measured in all homes for each kWh of gas, in percent. The rest is
    # hot water and what boiler and pipes lose.
    heat_ratio: float = 45
    # Own part of the floor area in percent, 0 = no estimate wanted.
    area: float = 0
    # Consumption of a whole year from the last heating bill.
    annual_kwh: float | None = None


@dataclass
class Book:
    """Everything that was recorded."""

    readings: list[tuple[float, float]] = field(default_factory=list)
    fills: list[Fill] = field(default_factory=list)
    temps: dict[date, float] = field(default_factory=dict)
    # Weather forecast for the next days.
    outlook: dict[date, float] = field(default_factory=dict)
    # Prices per kWh or litre, valid from a day on.
    prices: list[tuple[date, float]] = field(default_factory=list)
    # Other heating costs per year and kind.
    extras: dict[int, dict[str, float]] = field(default_factory=dict)
    # Heat used by the own home per day, in kWh.
    heat: dict[date, float] = field(default_factory=dict)


@dataclass
class Model:
    """What the meter counts per day: a fixed part and a part per degree of cold."""

    base: float
    slope: float

    def day(self, temp: float) -> float:
        """Expected consumption of a whole day."""
        return self.base + self.slope * max(0.0, HEATING_LIMIT - temp)


def count_levels(
    fills: Iterable[Fill], capacity: float
) -> tuple[list[tuple[float, float]], list[str]]:
    """The meter a tank without one would have: litres used at each known level.

    Also returns the levels that only a forgotten delivery can explain.
    """
    readings: list[tuple[float, float]] = []
    doubtful = []
    delivered = shift = 0.0
    for fill in sorted(fills, key=lambda f: f.ts):
        delivered += fill.liters or 0
        if fill.percent is None:
            continue
        gone = delivered - capacity * fill.percent / 100
        last = readings[-1][1] if readings else 0.0
        if not readings:
            shift = -gone
        elif last - gone - shift > capacity * RISE:
            doubtful.append(fill.id)
            shift = last - gone
        # A litre more than before is a matter of reading, the count waits for it.
        readings.append((fill.ts, max(last, gone + shift)))
    return readings, doubtful


class Engine:
    """One tank at one moment."""

    def __init__(self, book: Book, settings: Settings, now: float, tz: tzinfo) -> None:
        self.book, self.set, self.now, self.tz = book, settings, now, tz
        self.readings = sorted(r for r in book.readings if r[0] <= now + 60)
        self.fills = sorted(book.fills, key=lambda f: f.ts)
        self._times = [t for t, _ in self.readings]
        self._years = self._climate()
        self.model = self.fit()
        self.factor, self.factor_sigma, self.calibrated, self.doubtful = self._calibrate()

    # --- calendar and weather -------------------------------------------------

    def day_of(self, ts: float) -> date:
        """Local calendar day."""
        return datetime.fromtimestamp(ts, self.tz).date()

    def start(self, day: date) -> float:
        """Local midnight."""
        return datetime(day.year, day.month, day.day, tzinfo=self.tz).timestamp()

    def _pieces(self, a: float, b: float) -> Iterable[tuple[date, float]]:
        """Split a period into days and the share of each day."""
        day = self.day_of(a)
        while a < b:
            following = day + timedelta(days=1)
            begin, end = self.start(day), self.start(following)
            stop = min(b, end)
            yield day, (stop - a) / (end - begin)
            a, day = stop, following

    def _climate(self) -> dict[int, tuple[float, int]]:
        """Own temperatures by day of the year, for days that lie a while back."""
        sums: dict[int, tuple[float, int]] = {}
        for day, temp in self.book.temps.items():
            key = min(day.timetuple().tm_yday, 365)
            total, count = sums.get(key, (0.0, 0))
            sums[key] = (total + temp, count + 1)
        return sums

    def normal(self, day: date) -> float:
        """The temperature to expect on this day of the year."""
        key, total, count = min(day.timetuple().tm_yday, 365), 0.0, 0
        for offset in range(-10, 11):
            t, n = self._years.get((key + offset - 1) % 365 + 1, (0.0, 0))
            total, count = total + t, count + n
        # A few cold days this week do not make a climate.
        if count >= 21:
            return total / count
        place = day.month - 1 + (day.day - 15) / 30.4
        low = int(place // 1)
        share = place - low
        usual = NORMALS[low % 12] * (1 - share) + NORMALS[(low + 1) % 12] * share
        return usual - (self.set.elevation - 250) * 0.006

    def temp(self, day: date) -> float:
        """Measured temperature, or the usual one."""
        found = self.book.temps.get(day)
        return self.normal(day) if found is None else found

    # --- consumption ----------------------------------------------------------

    def _spans(self, end: float | None = None) -> list[tuple[float, float, float]]:
        """Periods of at least a day between two readings: start, end, used."""
        spans, last = [], None
        for ts, value in self.readings:
            if end is not None and ts > end:
                break
            if last is None:
                last = (ts, value)
            elif ts - last[0] >= 0.9 * DAY:
                spans.append((last[0], ts, value - last[1]))
                last = (ts, value)
        return spans

    def fit(self, end: float | None = None) -> Model | None:
        """Find fixed and cold-dependent part from everything measured so far."""
        spans = self._spans(end)
        # The yearly consumption alone is enough for a first forecast.
        if not spans and not (self.set.annual_kwh and self.readings):
            return None
        latest = spans[-1][1] if spans else self.readings[-1][0]
        dd = dh = hh = dy = hy = 0.0
        for a, b, used in spans:
            days = cold = 0.0
            for day, share in self._pieces(a, b):
                days += share
                cold += share * max(0.0, HEATING_LIMIT - self.temp(day))
            # Old winters count less, long periods more than short ones.
            weight = 0.5 ** ((latest - b) / DAY / 365) / max(days, 1)
            dd += weight * days * days
            dh += weight * days * cold
            hh += weight * cold * cold
            dy += weight * days * used
            hy += weight * cold * used
        if self.set.annual_kwh:
            year = [latest - i * DAY for i in range(365)]
            cold = sum(max(0.0, HEATING_LIMIT - self.normal(self.day_of(ts))) for ts in year)
            used = self.set.annual_kwh / (
                self.set.kwh_per_m3 or self.set.factor * self.set.kwh_per_liter
            )
            weight = BILL_DAYS / 365**2
            dd += weight * 365 * 365
            dh += weight * 365 * cold
            hh += weight * cold * cold
            dy += weight * 365 * used
            hy += weight * cold * used
        # Pull towards the usual shape: base = SHAPE * slope.
        dd += SHAPE_DAYS
        dh -= SHAPE_DAYS * SHAPE
        hh += SHAPE_DAYS * SHAPE * SHAPE
        det = dd * hh - dh * dh
        if det <= 0:
            return None
        base, slope = (dy * hh - hy * dh) / det, (hy * dd - dy * dh) / det
        if base < 0:
            base, slope = 0.0, max(0.0, hy / hh)
        elif slope < 0:
            base, slope = max(0.0, dy / dd), 0.0
        return Model(base, slope)

    def expect(self, a: float, b: float, model: Model | None = None) -> float:
        """Expected consumption of a period."""
        model = model or self.model
        if model is None:
            return 0.0
        return sum(share * model.day(self.temp(day)) for day, share in self._pieces(a, b))

    def meter_at(self, ts: float) -> float | None:
        """The meter at any moment: read, interpolated or continued."""
        if not self.readings:
            return None
        i = bisect_right(self._times, ts)
        if i == 0:
            return None if self._times[0] - ts > 60 else self.readings[0][1]
        t0, z0 = self.readings[i - 1]
        if i == len(self.readings):
            return z0 + self.expect(t0, ts)
        t1, z1 = self.readings[i]
        whole = self.expect(t0, t1)
        share = self.expect(t0, ts) / whole if whole > 0 else (ts - t0) / (t1 - t0)
        return z0 + (z1 - z0) * share

    def days(self) -> dict[date, float]:
        """Consumption per calendar day, from the first reading to now."""
        result: dict[date, float] = {}
        points = list(self.readings)
        if points and self.now > points[-1][0]:
            points.append((self.now, self.meter_at(self.now) or points[-1][1]))
        for (t0, z0), (t1, z1) in pairwise(points):
            pieces = [
                (day, share, share * (self.model.day(self.temp(day)) if self.model else 1))
                for day, share in self._pieces(t0, t1)
            ]
            whole = sum(w for _, _, w in pieces)
            length = sum(s for _, s, _ in pieces)
            for day, share, weight in pieces:
                part = weight / whole if whole > 0 else share / length
                result[day] = result.get(day, 0.0) + (z1 - z0) * part
        return result

    # --- the tank -------------------------------------------------------------

    def _calibrate(self) -> tuple[float, float, bool, list[str]]:
        """Litres per m³ or burner hour, learned from the receipts."""
        assumed, sigma = self.set.factor, self.set.factor * self.set.factor_sigma
        if self.set.by_level:
            # The count was made from the levels, there is nothing to learn.
            return 1.0, 0.0, True, []
        used = gas = 0.0
        pairs, doubtful = 0, []
        before: Fill | None = None
        between = 0.0
        for fill in self.fills:
            if fill.percent is None:
                between += fill.liters or 0
                continue
            known = fill.liters is not None or self.set.learn_levels
            if before is not None and known:
                m3 = fill.meter - before.meter
                gone = self.set.capacity * (before.percent - fill.percent) / 100
                liters = gone + (fill.liters or 0) + between
                # Less than a tenth of a tank says nothing about the conversion.
                if m3 * assumed >= self.set.capacity * 0.1:
                    if abs(liters / m3 / assumed - 1) <= self.set.factor_limit:
                        used, gas, pairs = used + liters, gas + m3, pairs + 1
                    else:
                        doubtful.append(fill.id)
                elif fill.liters is None:
                    # Too early, the next one tells more.
                    continue
            before, between = fill, 0.0
        if not pairs:
            return assumed, sigma, False, doubtful
        own = self.set.capacity * LEVEL_SIGMA / 100 * sqrt(2) / gas
        w_own, w_assumed = 1 / own**2, 1 / sigma**2
        factor = (used / gas * w_own + assumed * w_assumed) / (w_own + w_assumed)
        return factor, 1 / sqrt(w_own + w_assumed), True, doubtful

    def level_at(self, ts: float) -> tuple[float, float] | None:
        """Litres in the tank and their uncertainty (two standard deviations)."""
        meter = self.meter_at(ts)
        anchor, liters = None, 0.0
        for fill in self.fills:
            if fill.ts > ts + 1:
                break
            if fill.percent is not None:
                anchor, liters = fill, 0.0
            else:
                liters += fill.liters or 0
        if anchor is None or meter is None:
            return None
        used = max(0.0, meter - anchor.meter)
        level = self.set.capacity * anchor.percent / 100 + liters - used * self.factor
        guessed = 0.0
        if self.readings and ts > self.readings[-1][0]:
            guessed = (meter - self.readings[-1][1]) * self.factor * 0.2
        spread = 2 * sqrt(
            (self.set.capacity * LEVEL_SIGMA / 100) ** 2
            + (used * self.factor_sigma) ** 2
            + guessed**2
        )
        return min(self.set.capacity, max(0.0, level)), spread

    def forecast(self, limit: float, warmer: float = 0, bonus: float = 0) -> list[tuple[date, float]]:
        """Litres at the end of each coming day, until the limit is reached."""
        now = self.level_at(self.now)
        if now is None or self.model is None:
            return []
        level, day, path = now[0] + bonus, self.day_of(self.now), []
        rest = 1 - (self.now - self.start(day)) / DAY
        for _ in range(MAX_FORECAST):
            known = self.book.outlook.get(day)
            temp = self.normal(day) + warmer if known is None else known
            level -= rest * self.model.day(temp) * self.factor
            path.append((day, max(0.0, level)))
            if level <= limit:
                break
            day, rest = day + timedelta(days=1), 1.0
        return path

    def reach(self) -> dict[str, date | None]:
        """When the warning level is reached: likely, earliest and latest day."""
        limit = self.set.capacity * self.set.warn / 100
        now = self.level_at(self.now)
        result: dict[str, date | None] = {"likely": None, "early": None, "late": None}
        if now is None or self.model is None:
            return result
        if now[0] <= limit:
            return dict.fromkeys(result, self.day_of(self.now))
        for key, warmer, bonus in (("likely", 0, 0), ("early", -2, -now[1]), ("late", 2, now[1])):
            path = self.forecast(limit, warmer, bonus)
            if path and path[-1][1] <= limit:
                result[key] = path[-1][0]
        return result

    def unusual(self) -> dict[str, float] | None:
        """Compare the last two measured days with what the weather explains."""
        if len(self.readings) < 3:
            return None
        end = self.readings[-1][0]
        # Nobody can do anything about last month any more.
        if self.now - end > 14 * DAY:
            return None
        # Without a sensor the last reading may be the only one for weeks.
        begin = next((t for t in reversed(self._times) if end - t >= 1.9 * DAY), None)
        if begin is None or begin - self._times[0] < 7 * DAY:
            return None
        span = [day for day, _ in self._pieces(begin, end)]
        # Without the real weather a cold week looks like a leak.
        if sum(day in self.book.temps for day in span) * 2 <= len(span):
            return None
        model = self.fit(begin + 1)
        expected = self.expect(begin, end, model)
        if model is None or expected <= 0:
            return None
        actual = self.readings[-1][1] - self.meter_at(begin)
        days = (end - begin) / DAY
        # Two levels are both a little wrong. Only more than that says something.
        blur = 2 * sqrt(2) * self.set.capacity * LEVEL_SIGMA / 100 if self.set.by_level else 0
        return {
            "percent": (actual / expected - 1) * 100,
            "actual": actual / days,
            "expected": expected / days,
            "days": days,
            # A pot of tea on a summer day is no alarm.
            "high": actual > expected * (1 + self.set.high / 100)
            and (actual - expected) / days * self.kwh_per_m3 > 10
            and actual - expected > blur,
        }

    # --- money ----------------------------------------------------------------

    @property
    def kwh_per_m3(self) -> float:
        """Energy in one cubic metre, or whatever the meter counts."""
        return self.set.kwh_per_m3 or self.factor * self.set.kwh_per_liter

    def price(self, day: date) -> float | None:
        """Price per kWh on a day: entered, or taken from the last receipt."""
        unit = self.set.kwh_per_liter if self.set.price_by_liter else 1
        prices = [(since, p / unit) for since, p in sorted(self.book.prices)]
        entered = [p for since, p in prices if since <= day]
        if entered:
            return entered[-1]
        paid = [f for f in self.fills if f.cost is not None and f.liters]
        known = [f for f in paid if self.day_of(f.ts) <= day] or paid[:1]
        if known:
            fill = known[-1]
            return fill.cost / fill.liters * self.factor / self.kwh_per_m3
        if prices:
            return prices[0][1]
        return None

    def extra(self, day: date, gas: float) -> float:
        """Other heating costs of one day."""
        years = self.book.extras
        if years:
            past = [y for y in years if y <= day.year]
            year = max(past) if past else min(years)
            return sum(years[year].values()) / 365
        return gas * self.set.surcharge / 100

    def table(self) -> dict[date, dict[str, float | None]]:
        """Everything per day: the source of all statistics."""
        result = {}
        for day, m3 in self.days().items():
            kwh = m3 * self.kwh_per_m3
            price = self.price(day)
            gas = None if price is None else kwh * price
            begin = max(self.start(day), self._times[0])
            end = min(self.start(day + timedelta(days=1)), self.now)
            share = max(0.0, end - begin) / DAY
            heat = self.book.heat.get(day)
            result[day] = {
                "m3": m3,
                "liters": m3 * self.factor,
                "kwh": kwh,
                "gas": gas,
                "extra": self.extra(day, gas or 0) * (share if self.book.extras else 1),
                "temp": self.book.temps.get(day),
                "share": min(1.0, share),
                "heat": heat,
                # Heat that all homes got together, to find the own part.
                "all": None if heat is None else kwh * self.set.heat_ratio / 100,
                "co2": m3 * self.factor * self.set.co2_per_liter,
                "water": min(m3, self.model.base * min(1.0, share)) if self.model else 0.0,
            }
        return result


def summarize(rows: Iterable[dict[str, float | None]], area: float = 0) -> dict[str, float | None]:
    """Add up days to a week, month or year."""
    rows = list(rows)

    def total(key: str) -> float | None:
        values = [r[key] for r in rows if r[key] is not None]
        return sum(values) if values else None

    temps = [r["temp"] for r in rows if r["temp"] is not None]
    result = {key: total(key) for key in ("m3", "liters", "kwh", "gas", "extra", "co2")}
    result["days"] = total("share")
    result["temp"] = sum(temps) / len(temps) if temps else None
    result["cost"] = None if result["gas"] is None else result["gas"] + (result["extra"] or 0)
    result["own"] = result["own_cost"] = None
    heat, everyone = total("heat"), total("all")
    if area and heat is not None and everyone:
        # The way heating bills do it. Own hot water is unknown, so it goes by area.
        water = min(1.0, (total("water") or 0) / result["m3"]) if result["m3"] else 0.0
        size = area / 100
        heating = BY_AREA * size + (1 - BY_AREA) * min(1.0, heat / everyone)
        result["own"] = water * size + (1 - water) * heating
        if result["cost"] is not None:
            result["own_cost"] = result["cost"] * result["own"]
    return result
