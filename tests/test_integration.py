from datetime import datetime, timedelta
from unittest.mock import patch

import pytest
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from custom_components.tankspotter.const import DOMAIN

from .conftest import M, load


def val(hass, key, attr=None):
    e = next(e for e in er.async_get(hass).entities.values() if e.platform == DOMAIN and e.unique_id.endswith(f"_{key}"))
    s = hass.states.get(e.entity_id)
    return s.attributes.get(attr) if attr else s.state


async def tick(hass, freezer, **k):
    freezer.tick(timedelta(**k)); async_fire_time_changed(hass); await hass.async_block_till_done()


async def gas(hass, freezer, value, unit="m³"):
    hass.states.async_set(M, value, {"unit_of_measurement": unit})
    await tick(hass, freezer, seconds=25)


async def call(hass, name, **d):
    r = await hass.services.async_call(DOMAIN, name, d, blocking=True, return_response=name.startswith("get"))
    await hass.async_block_till_done()
    return r


async def test_level_from_receipt_and_meter(hass, manual):
    f = manual.runtime_data.engine.factor
    assert float(val(hass, "volume")) == pytest.approx(4000 - 100 * f, abs=1)
    assert float(val(hass, "level")) == pytest.approx((4000 - 100 * f) / 50, abs=0.1)
    assert val(hass, "low") == "off" and val(hass, "high") == "off"
    assert val(hass, "warn_date") > "2031-02" and val(hass, "warn_date", "earliest") < val(hass, "warn_date", "latest")
    assert float(val(hass, "consumption")) == pytest.approx(100 * f / 10.125, rel=0.2)


async def test_time_passes_without_a_reading(hass, manual, freezer):
    before = float(val(hass, "volume"))
    await tick(hass, freezer, days=3)
    assert before - 160 < float(val(hass, "volume")) < before - 60


async def test_sensor_counts_down_the_tank(hass, metered, freezer):
    before = float(val(hass, "volume"))
    await gas(hass, freezer, 1110)
    assert float(val(hass, "volume")) == pytest.approx(before - 10 * metered.runtime_data.engine.factor, abs=0.2)
    # Noise, nonsense and outages change nothing.
    for bad in (1109.9, "unavailable", "abc", -5):
        await gas(hass, freezer, bad)
    assert float(val(hass, "meter")) == 1110
    await gas(hass, freezer, 1111)
    assert float(val(hass, "meter")) == 1111


async def test_counter_starts_again(hass, metered, freezer):
    await gas(hass, freezer, 0)
    await gas(hass, freezer, 5)
    assert float(val(hass, "meter")) == 1105


async def test_units_are_converted(hass, metered, freezer):
    await gas(hass, freezer, 1_200_000, "L")
    assert float(val(hass, "meter")) == 1200


async def test_pulse_counter_is_matched_to_the_meter(hass, freezer):
    hass.states.async_set(M, 3, {"unit_of_measurement": "m³"})
    entry = await load(hass, meter_entity=M, meter_now=1100)
    await gas(hass, freezer, 4)
    assert float(val(hass, "meter")) == 1101
    await tick(hass, freezer, hours=2)
    await call(hass, "set_meter", value=1103)
    await gas(hass, freezer, 5)
    assert float(val(hass, "meter")) == 1104
    assert await hass.config_entries.async_reload(entry.entry_id)
    await gas(hass, freezer, 6)
    assert float(val(hass, "meter")) == 1105


async def test_receipt_and_calibration(hass, metered, freezer):
    m = metered.runtime_data
    for i in range(1, 61):
        freezer.tick(timedelta(days=1)); await gas(hass, freezer, 1100 + i * 10)
    # Receipt from ten days ago, nobody looked at the meter.
    when = datetime(2031, 3, 11, 12)
    await call(hass, "add_delivery", time=when, liters=(m.engine.meter_at(when.astimezone().timestamp()) - 1000) * 3.9, percent=80)
    assert m.engine.calibrated and 3.89 < m.engine.factor < 3.93
    assert val(hass, "factor", "calibrated") is True and val(hass, "last_delivery").startswith("2031-03-11")
    assert float(val(hass, "level")) == pytest.approx(80 - 100 * m.engine.factor / 50, abs=2)


async def test_wrong_entries_are_refused(hass, manual):
    for name, d, key in (
        ("set_meter", {"value": 1050}, "meter_order"),
        ("set_meter", {"value": 1500, "time": "2031-01-15 10:00:00"}, "meter_order"),
        ("set_meter", {"value": 1500, "time": "2031-02-15 10:00:00"}, "future"),
        ("set_meter", {"value": 11050}, "meter_jump"),
        ("add_delivery", {"liters": 100, "time": "2031-01-01 10:00:00"}, "percent_needed"),
        ("add_delivery", {"percent": 50, "time": "2031-01-01 10:00:00"}, "meter_needed"),
        ("add_delivery", {"cost": 50}, "percent_needed"),
    ):
        with pytest.raises(ServiceValidationError) as err:
            await call(hass, name, **d)
        assert err.value.translation_key == key, d
    assert float(val(hass, "meter")) == 1100 and len(manual.runtime_data.fills) == 1


async def test_earlier_readings_can_be_added(hass, manual):
    await call(hass, "set_meter", value=900, time="2030-12-20 12:00:00")
    await call(hass, "set_meter", value=1040, time="2031-01-14 12:00:00")
    assert [r[1] for r in manual.runtime_data.readings] == [900, 1000, 1040, 1100]


async def test_warning(hass, metered, freezer):
    await gas(hass, freezer, 1000 + 2600 / metered.runtime_data.engine.factor)
    assert val(hass, "low") == "on" and val(hass, "days_left") == "0"


async def test_high_consumption(hass, metered, freezer):
    v = 1100
    for i in range(40):
        v += 10 if i < 38 else 22
        freezer.tick(timedelta(days=1)); await gas(hass, freezer, v)
    assert val(hass, "high") == "on" and val(hass, "high", "deviation_percent") > 50


async def test_costs(hass, metered, freezer):
    m = metered.runtime_data
    m.save_costs({"2031-01-01": 0.12}, {"2031": {"rental": 365}})
    await hass.async_block_till_done()
    total = await call(hass, "get_statistics", start="2031-01-01")
    assert total["gas"] == pytest.approx(total["kwh"] * 0.12) and total["extra"] == pytest.approx(10.125, abs=0.05)
    assert float(val(hass, "cost_year")) == pytest.approx(total["cost"], abs=0.01) == float(val(hass, "cost_month"))


async def test_survives_a_restart(hass, manual):
    await call(hass, "add_delivery", liters=500, percent=85)
    before = val(hass, "level")
    assert await hass.config_entries.async_reload(manual.entry_id)
    await hass.async_block_till_done()
    assert float(val(hass, "level")) == pytest.approx(float(before), abs=0.01) and len(manual.runtime_data.fills) == 2


async def test_the_book_stays_small(hass, metered, freezer):
    v = 1100
    for _ in range(24 * 30):
        v += 0.4
        freezer.tick(timedelta(hours=1)); hass.states.async_set(M, v, {"unit_of_measurement": "m³"}); await hass.async_block_till_done()
    assert len(metered.runtime_data.readings) < 24 * 10 + 30
    assert float(metered.runtime_data.readings[-1][1]) == pytest.approx(v)


async def test_removing_deletes_the_book(hass, manual, hass_storage):
    await hass.config_entries.async_remove(manual.entry_id); await hass.async_block_till_done()
    assert not [k for k in hass_storage if k.startswith(DOMAIN)]
    with pytest.raises(ServiceValidationError):
        await call(hass, "set_meter", value=5000)


async def test_temperature_and_heat_come_from_the_statistics(hass, manual, freezer):
    rows = {
        "sensor.out": [{"start": datetime(2031, 1, 12).timestamp(), "mean": -3.0}, {"start": datetime(2031, 1, 13).timestamp(), "mean": None}],
        "sensor.heat": [{"start": datetime(2031, 1, 12).timestamp(), "change": 21.0}],
    }
    hass.config_entries.async_update_entry(
        manual, data={**manual.data, "temperature_entity": "sensor.out", "heat_entity": "sensor.heat", "area_percent": 20}
    )
    await hass.async_block_till_done()
    m = manual.runtime_data
    with patch("custom_components.tankspotter.manager.statistics_during_period", return_value=rows):
        await m.async_statistics()
    assert list(m.temps.values()) == [-3.0] and list(m.heat.values()) == [21.0]
    m.save_costs({"2031-01-01": 0.12}, {})
    assert 0.05 < m.snapshot()["months"]["2031-01"]["own"] < 0.5
    await hass.async_block_till_done()
    assert float(val(hass, "own_cost_year")) > 0
