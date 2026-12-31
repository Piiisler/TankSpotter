"""Heating oil: by level, by burner hours and by oil meter. All numbers are made up."""

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from homeassistant.helpers import entity_registry as er

from custom_components.tankspotter.const import DOMAIN
from custom_components.tankspotter.engine import DAY, Book, Engine, Fill, Settings, count_levels

from .conftest import load
from .test_card_api import ws
from .test_integration import val
from .test_setup import NOW, change, wizard

TZ = ZoneInfo("Europe/Berlin")
TANK = {"name": "Öltank", "capacity": 4000, "warn_percent": 25, "high_percent": 30}
LAST = [("weather", {}), ("oil_costs", {"annual_liters": 2000, "price_ct": 95, "extras": {"year": 2030}}), ("own", {"heat_ratio": 45})]
OIL = {"fuel": "oil", "capacity": 4000, "start_meter": None}


def ts(*a):
    return datetime(*a, tzinfo=TZ).timestamp()


def keys(hass):
    """Kinds of sensors that were made."""
    return {e.unique_id.split("_", 1)[1] for e in er.async_get(hass).entities.values() if e.platform == DOMAIN}


def test_levels_become_a_meter():
    f = [
        Fill("a", 0, 0, percent=50, liters=1000), Fill("b", DAY, 0, percent=45), Fill("c", 2 * DAY, 0, liters=1000),
        Fill("d", 3 * DAY, 0, percent=60), Fill("e", 4 * DAY, 0, percent=60.5), Fill("f", 5 * DAY, 0, percent=59),
    ]
    readings, doubtful = count_levels(f, 4000)
    assert [round(u) for _, u in readings] == [0, 200, 600, 600, 640] and not doubtful
    # A forgotten delivery starts the count again from the new level.
    readings, doubtful = count_levels([*f, Fill("g", 6 * DAY, 0, percent=90), Fill("h", 7 * DAY, 0, percent=88)], 4000)
    assert [round(u) for _, u in readings][-3:] == [640, 640, 720] and doubtful == ["g"]


def test_yearly_consumption_is_enough_for_a_forecast():
    s = Settings(capacity=4000, factor=1, by_level=True, kwh_per_liter=10, annual_kwh=20000)
    e = Engine(Book([(ts(2030, 10, 1), 0.0)], [Fill("a", ts(2030, 10, 1), 0, percent=75)]), s, ts(2030, 10, 1), TZ)
    year = sum(e.model.day(e.normal(date(2030, 1, 1) + timedelta(days=i))) for i in range(365))
    assert year == pytest.approx(2000, rel=0.02)
    assert e.reach()["likely"] and e.reach()["early"] < e.reach()["likely"] < e.reach()["late"]


def test_inexact_reading_is_no_alarm():
    temps = {date(2030, 1, 1) + timedelta(days=i): 5.0 for i in range(40)}
    def unusual(last):
        levels = [(0, 80), (10, 77), (20, 74), (30, 71), (32, last)]
        fills = [Fill(str(d), ts(2030, 1, 1) + d * DAY, 0, percent=p) for d, p in levels]
        r, _ = count_levels(fills, 4000)
        s = Settings(capacity=4000, factor=1, by_level=True, kwh_per_liter=10)
        return Engine(Book(r, fills, temps), s, fills[-1].ts, TZ).unusual()["high"]
    # Three times the usual in two days, but only 50 litres: that is the dipstick.
    assert not unusual(69.2) and unusual(66)


async def test_by_level(hass, hass_ws_client):
    r = await wizard(hass, ("tank", TANK), ("oil_start", {"start_volume": 3000, "start_time": NOW}), *LAST, fuel="oil", count="level")
    assert r["type"] == "create_entry", r
    entry = r["result"]; m = entry.runtime_data
    assert m.settings.annual_kwh == 20000 and m.engine.level_at(m.engine.now)[0] == pytest.approx(3000)
    # The first day already has a forecast.
    assert val(hass, "warn_date") > "2031-02"
    assert not {"meter", "factor"} & keys(hass) and "level" in keys(hass)
    c = await hass_ws_client(hass)
    await ws(c, type="tankspotter/subscribe")
    d = (await c.receive_json())["event"]
    assert (d["fuel"], d["count"], d["readings"], d["liters"]) == ("oil", "level", [], 3000)
    assert d["price"] == pytest.approx(0.095)


async def test_book_of_levels(hass, freezer):
    entry = await load(hass, **OIL, count="level", start_percent=75, start_time="2031-01-01T11:00:00+01:00")
    m = entry.runtime_data
    assert m.readings == []
    call = lambda **d: hass.services.async_call(DOMAIN, "add_delivery", d, blocking=True)
    await call(percent=70, time="2031-01-10 11:00:00")
    await call(liters=800, time="2031-01-12 11:00:00", cost=720)
    await call(percent=84, time="2031-01-20 11:00:00")
    assert m.engine.level_at(m.engine.now)[0] == pytest.approx(3360)
    # 3000 - 2800 = 200 and 2800 + 800 - 3360 = 240
    assert sum(row["liters"] for row in m.table.values()) == pytest.approx(440)
    assert m.total(date(2031, 1, 1), date(2031, 1, 20))["kwh"] == pytest.approx(4400)
    assert m.total(date(2031, 1, 1), date(2031, 1, 20))["gas"] == pytest.approx(440 * 0.9)
    # A year later nobody has read anything, the weather says how it went on.
    before = m.engine.level_at(m.engine.now)[0]
    freezer.tick(7 * DAY); m.refresh()
    assert before - 250 < m.engine.level_at(m.engine.now)[0] < before - 100
    for name, data in (("set_meter", {"value": 5}), ("swap_meter", {"start": 0})):
        with pytest.raises(Exception) as err:
            await hass.services.async_call(DOMAIN, name, data, blocking=True)
        assert err.value.translation_key == "no_meter"
    r = await hass.services.async_call(DOMAIN, "get_statistics", {}, blocking=True, return_response=True)
    assert r["oil"] and "m3" not in r and "gas" not in r
    assert await hass.config_entries.async_reload(entry.entry_id)
    assert len(entry.runtime_data.fills) == 4 and entry.runtime_data.readings == []


async def test_burner_hours_find_the_litres(hass, freezer):
    S = "sensor.brenner_betriebsstunden"
    hass.states.async_set(S, 240000, {"unit_of_measurement": "min", "device_class": "duration", "state_class": "total_increasing"})
    r = await wizard(
        hass, ("tank", TANK),
        ("oil_hours", {"meter_entity": S, "liters_per_hour": 2}),
        ("oil_start", {"start_volume": 3600, "start_time": "2030-10-01 08:00:00", "start_meter": 3400}),
        *LAST, fuel="oil", count="hours",
    )
    assert r["type"] == "create_entry", r
    entry = r["result"]; m = entry.runtime_data
    # 600 hours with two litres each
    assert m.engine.level_at(m.engine.now)[0] == pytest.approx(2400)
    assert (float(val(hass, "meter")), val(hass, "meter", "unit_of_measurement"), val(hass, "factor", "unit_of_measurement")) == (4000, "h", "L/h")
    # The delivery shows that it was really 2.6 litres.
    m.save_fill(datetime(2031, 1, 20, 11, tzinfo=TZ), percent=90, liters=1560)
    assert m.engine.calibrated and m.engine.factor == pytest.approx(2.6, abs=0.03) and not m.engine.doubtful
    r = await hass.services.async_call(DOMAIN, "get_statistics", {}, blocking=True, return_response=True)
    assert r["hours"] == pytest.approx(600)
    freezer.tick(DAY)
    hass.states.async_set(S, 240600, hass.states.get(S).attributes); await hass.async_block_till_done(); m.refresh()
    assert m.readings[-1][1] == 4010
    # Only the litres per hour, the reading is left empty.
    await change(hass, entry, "oil_hours", ("oil_hours", {"meter_entity": S, "liters_per_hour": 2.5}))
    m = entry.runtime_data
    assert m.settings.factor == 2.5 and m.source == S and m.readings[-1][1] == 4010


async def test_dipstick_calibrates_the_hours(hass):
    entry = await load(hass, **OIL | {"start_meter": 1000}, count="hours", meter_now=1300, liters_per_hour=2, start_percent=90)
    m = entry.runtime_data
    for day, hours, percent in ((12, 1060, 85.5), (15, 1150, 78.75), (20, 1300, 67.5)):
        m.save_fill(datetime(2031, 1, day, 10, tzinfo=TZ), percent=percent, meter=hours)
    # It is really three litres per hour, although no step alone used much oil.
    assert m.engine.calibrated and 2.8 < m.engine.factor < 3 and not m.engine.doubtful


async def test_oil_meter_by_hand(hass):
    r = await wizard(
        hass, ("tank", TANK), ("oil_liters", {"meter_now": 12500}), ("oil_start", {"start_volume": 2000, "start_time": NOW}),
        *LAST, fuel="oil", count="liters",
    )
    entry = r["result"]; m = entry.runtime_data
    m.set_meter(12530)
    assert m.engine.level_at(m.engine.now)[0] == pytest.approx(1970)
    assert "factor" not in keys(hass) and float(val(hass, "meter")) == 12530
    await change(hass, entry, "oil_price", ("oil_price", {"price_ct": 100, "since": "2031-01-10", "annual_liters": 2500}))
    m = entry.runtime_data
    assert m.settings.annual_kwh == 25000 and m.engine.price(date(2031, 1, 15)) == pytest.approx(0.1)
    hass.states.async_set("sensor.oel", 3, {"unit_of_measurement": "L", "device_class": "volume"})
    await change(hass, entry, "oil_liters", ("oil_liters", {"meter_entity": "sensor.oel", "meter_now": 12531}))
    assert entry.runtime_data.source == "sensor.oel" and entry.runtime_data.readings[-1][1] == 12531


@pytest.mark.parametrize(("count", "steps", "errors"), [
    ("level", [("oil_start", {"start_time": NOW})], {"start_volume": "missing"}),
    ("level", [("oil_start", {"start_time": NOW, "start_volume": 4100})], {"start_volume": "too_much"}),
    ("level", [("oil_start", {"start_time": "2031-03-01 08:00:00", "start_volume": 100})], {"start_time": "future"}),
    ("hours", [("oil_hours", {})], {"meter_now": "missing"}),
    ("hours", [("oil_hours", {"meter_now": 5}), ("oil_start", {"start_time": "2031-01-01 08:00:00", "start_volume": 100})], {"start_meter": "meter_needed"}),
])
async def test_mistakes(hass, count, steps, errors):
    r = await wizard(hass, ("tank", TANK), *steps, fuel="oil", count=count)
    assert r["type"] == "form" and r["errors"] == errors


async def test_old_gas_tanks_stay_gas(hass, manual):
    m = manual.runtime_data
    assert (m.fuel, m.count) == ("gas", "m3") and "fuel" not in manual.data
    r = await hass.config_entries.options.async_init(manual.entry_id)
    assert r["menu_options"] == ["tank", "source", "weather", "price", "year", "own"]
    assert (val(hass, "meter", "device_class"), val(hass, "factor", "unit_of_measurement")) == ("gas", "L/m³")
