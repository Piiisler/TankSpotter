"""All numbers in here are made up."""

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from custom_components.tankspotter.engine import (
    DAY, HEATING_LIMIT, Book, Engine, Fill, Settings, propane_factor, summarize,
)

TZ = ZoneInfo("Europe/Berlin")
S = Settings(capacity=5000, factor=3.8)


def ts(*a):
    return datetime(*a, tzinfo=TZ).timestamp()


def house(start, days, base=2.0, slope=0.5, temp=lambda d: 5.0, z=1000.0, every=1):
    """A house that behaves exactly like the model."""
    readings, temps = [(ts(start.year, start.month, start.day), z)], {}
    for i in range(days):
        day = start + timedelta(days=i)
        temps[day] = temp(day)
        z += base + slope * max(0, HEATING_LIMIT - temps[day])
        n = day + timedelta(days=1)
        if (i + 1) % every == 0:
            readings.append((ts(n.year, n.month, n.day), z))
    return readings, temps


def wave(d):
    return 9 - 10 * __import__("math").cos((d.timetuple().tm_yday - 15) / 365 * 6.283)


def test_factor_depends_on_height():
    assert propane_factor(0) == pytest.approx(3.94, abs=0.03)
    assert propane_factor(450) == pytest.approx(3.75, abs=0.03)


def test_level_is_deposit_minus_withdrawal():
    r, t = house(date(2030, 1, 1), 10)
    e = Engine(Book(r, [Fill("a", r[0][0], 1000, percent=80)], t), S, r[-1][0], TZ)
    liters, spread = e.level_at(r[-1][0])
    assert liters == pytest.approx(4000 - 70 * 3.8)
    assert 100 < spread < 120


def test_level_never_leaves_the_tank():
    r = [(ts(2030, 1, 1), 0.0), (ts(2030, 3, 1), 3000.0)]
    e = Engine(Book(r, [Fill("a", r[0][0], 0, percent=80)]), S, r[-1][0], TZ)
    assert e.level_at(r[-1][0])[0] == 0


def test_no_data_no_crash():
    e = Engine(Book(), S, ts(2030, 1, 1), TZ)
    assert e.level_at(e.now) is None and e.model is None and e.days() == {}
    assert e.reach() == {"likely": None, "early": None, "late": None} and e.unusual() is None and e.table() == {}
    r = [(ts(2030, 1, 1), 5.0)]
    e = Engine(Book(r, [Fill("a", r[0][0], 5, percent=60)]), S, r[0][0] + 3 * DAY, TZ)
    assert e.level_at(e.now)[0] == 3000 and e.reach()["likely"] is None


def test_learns_fixed_and_cold_part():
    r, t = house(date(2030, 1, 1), 365, base=3, slope=0.8, temp=wave)
    m = Engine(Book(r, [], t), S, r[-1][0], TZ).model
    assert m.base == pytest.approx(3, rel=0.05) and m.slope == pytest.approx(0.8, rel=0.03)


def test_few_winter_readings_give_a_sensible_summer():
    r, t = house(date(2030, 12, 1), 20, base=2.0, slope=0.78, temp=lambda d: 2.0, every=20)
    m = Engine(Book(r, [], t), S, r[-1][0], TZ).model
    assert m.day(2) == pytest.approx(2 + 0.78 * 13, rel=0.01)
    assert 1 < m.day(20) < 3


def test_calibrates_from_receipts():
    r, t = house(date(2030, 1, 1), 100)
    z = r[-1][1]
    used = z - 1000
    fills = [Fill("a", r[0][0], 1000, percent=80), Fill("b", r[-1][0], z, percent=80, liters=used * 4.0)]
    e = Engine(Book(r, fills, t), S, r[-1][0], TZ)
    assert e.calibrated and 3.9 < e.factor < 4.0 and e.factor_sigma < S.factor * 0.04
    # A different level afterwards is taken into account.
    fills[1].percent, fills[1].liters = 70, used * 4.0 - 500
    assert Engine(Book(r, fills, t), S, r[-1][0], TZ).factor == pytest.approx(e.factor)
    # A delivery in between without a level counts as well.
    mid = Fill("m", r[50][0], r[50][1], liters=600)
    fills[1].percent, fills[1].liters = 80, used * 4.0 - 600
    assert Engine(Book(r, [fills[0], mid, fills[1]], t), S, r[-1][0], TZ).factor == pytest.approx(e.factor)


def test_wrong_receipt_does_not_spoil_the_factor():
    r, t = house(date(2030, 1, 1), 100)
    fills = [Fill("a", r[0][0], 1000, percent=80), Fill("b", r[-1][0], r[-1][1], percent=80, liters=300)]
    e = Engine(Book(r, fills, t), S, r[-1][0], TZ)
    assert e.factor == 3.8 and not e.calibrated and e.doubtful == ["b"]


def test_meter_between_and_after_readings():
    r, t = house(date(2030, 1, 1), 10, every=5)
    e = Engine(Book(r, [], t), S, r[-1][0] + 2 * DAY, TZ)
    assert e.meter_at(r[0][0] + 2 * DAY) == pytest.approx(1014)
    assert e.meter_at(r[0][0] - DAY) is None
    assert e.meter_at(e.now) > r[-1][1] + 5


def test_months_from_few_readings_follow_the_cold():
    warm_then_cold = lambda d: 12.0 if d.month == 10 else 0.0  # noqa: E731
    r, t = house(date(2030, 10, 1), 61, temp=warm_then_cold, every=61)
    days = Engine(Book(r, [], t), S, r[-1][0], TZ).days()
    october = sum(v for d, v in days.items() if d.month == 10)
    november = sum(v for d, v in days.items() if d.month == 11)
    assert october + november == pytest.approx(r[-1][1] - 1000) and november > 2 * october


def test_change_of_clocks_is_a_whole_day():
    r, t = house(date(2030, 3, 29), 5)
    days = Engine(Book(r, [], t), S, r[-1][0], TZ).days()
    assert len(days) == 5 and all(v == pytest.approx(7, rel=1e-6) for v in days.values())


def test_forecast_knows_the_seasons():
    r, t = house(date(2030, 1, 1), 60, temp=wave)
    e = Engine(Book(r, [Fill("a", r[-1][0], r[-1][1], percent=80)], t), S, r[-1][0], TZ)
    reach = e.reach()
    assert reach["early"] < reach["likely"] < reach["late"]
    fixed = 2500 / 3.8 / e.model.day(t[date(2030, 3, 1)])
    assert (reach["likely"] - date(2030, 3, 2)).days > fixed * 1.2


def test_warning_level_is_already_reached():
    r, t = house(date(2030, 1, 1), 5)
    e = Engine(Book(r, [Fill("a", r[0][0], 1000, percent=30)], t), S, r[-1][0], TZ)
    assert e.reach()["likely"] == date(2030, 1, 6)


@pytest.mark.parametrize(("more", "alarm"), [(1.0, False), (1.2, False), (1.5, True)])
def test_unusual_consumption(more, alarm):
    r, t = house(date(2030, 1, 1), 40, temp=wave)
    (a, za), (b, zb), (c, zc) = r[-3:]
    r[-2:] = [(b, za + (zb - za) * more), (c, za + (zc - za) * more)]
    u = Engine(Book(r, [], t), S, c, TZ).unusual()
    assert u["high"] is alarm and u["percent"] == pytest.approx((more - 1) * 100, abs=3)


def test_a_cold_snap_is_not_unusual():
    r, t = house(date(2030, 1, 1), 40, temp=lambda d: -12.0 if d >= date(2030, 2, 8) else 6 + d.day % 5)
    assert not Engine(Book(r, [], t), S, r[-1][0], TZ).unusual()["high"]


def test_costs():
    r, t = house(date(2030, 1, 1), 31)
    s = Settings(capacity=5000, factor=3.8, kwh_per_m3=25, surcharge=20)
    book = Book(r, [], t, prices=[(date(2030, 1, 1), 0.10), (date(2030, 1, 16), 0.20)])
    total = summarize(Engine(book, s, r[-1][0], TZ).table().values())
    assert total["gas"] == pytest.approx(7 * 25 * (15 * 0.1 + 16 * 0.2)) and total["extra"] == pytest.approx(total["gas"] * 0.2)
    # Amounts per year win over the surcharge and go on in the next year.
    book.extras = {2029: {"rental": 730.0}}
    total = summarize(Engine(book, s, r[-1][0], TZ).table().values())
    assert total["extra"] == pytest.approx(62) and total["cost"] == pytest.approx(total["gas"] + 62)


def test_price_from_receipt():
    r, t = house(date(2030, 1, 1), 31)
    fill = Fill("a", r[0][0], 1000, percent=80, liters=2000, cost=1400)
    e = Engine(Book(r, [fill], t), S, r[-1][0], TZ)
    total = summarize(e.table().values())
    assert total["gas"] == pytest.approx(217 * 3.8 * 0.7)


def test_own_part():
    r, t = house(date(2030, 1, 1), 10)
    s = Settings(capacity=5000, factor=3.8, kwh_per_m3=25, heat_ratio=40)
    e = Engine(Book(r, [], t, prices=[(date(2030, 1, 1), 0.1)], heat={d: 14.0 for d in t}), s, r[-1][0], TZ)
    rows = e.table().values()
    # A fifth of all heat, a tenth of the area.
    water = e.model.base / 7
    total = summarize(rows, 10)
    assert total["own"] == pytest.approx(water * 0.1 + (1 - water) * (0.3 * 0.1 + 0.7 * 0.2))
    assert total["own_cost"] == pytest.approx(total["cost"] * total["own"])
    assert summarize(rows)["own"] is None


def test_yearly_bill_helps_a_young_house():
    truth, t = house(date(2030, 1, 1), 365, base=3, slope=0.8, temp=wave)
    year = truth[-1][1] - 1000
    r, t = house(date(2031, 1, 1), 5, base=3, slope=0.8, temp=wave)

    def error(**k):
        e = Engine(Book(r, [], t), Settings(capacity=5000, factor=3.8, kwh_per_m3=25, **k), r[-1][0], TZ)
        return abs(sum(e.model.day(wave(date(2031, 1, 1) + timedelta(days=i))) for i in range(365)) / year - 1)

    assert error(annual_kwh=year * 25) < 0.12 and error(annual_kwh=year * 25) < error() + 0.01
