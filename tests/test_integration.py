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
    await tick(hass, freezer, seconds=65)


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
    assert float(val(hass, "volume")) == pytest.approx(before - 10 * metered.runtime_data.engine.factor, abs=1.1)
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
    await tick(hass, freezer, days=3)
    await gas(hass, freezer, 1000 + 2600 / metered.runtime_data.engine.factor)
    assert val(hass, "low") == "on" and val(hass, "days_left") == "0"


async def test_high_consumption(hass, metered, freezer):
    v, m = 1100, metered.runtime_data
    for i in range(40):
        v += 10 if i < 38 else 22
        freezer.tick(timedelta(days=1)); await gas(hass, freezer, v)
    # Nobody knows whether it was simply cold.
    assert val(hass, "high") == "off"
    m.temps = {m._day(r[0]) + timedelta(days=d): 4.0 for r in m.readings for d in (-1, 0)}
    m.refresh(); await hass.async_block_till_done()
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


async def test_zero_for_a_moment(hass, metered, freezer):
    """Some sensors say zero after a restart. That must not count twice."""
    await gas(hass, freezer, 0)
    await gas(hass, freezer, 1102)
    assert float(val(hass, "meter")) == 1102
    await gas(hass, freezer, 1103)
    assert float(val(hass, "meter")) == 1103


async def test_a_mad_value_does_not_empty_the_tank(hass, metered, freezer):
    before = float(val(hass, "level"))
    await gas(hass, freezer, 99999)
    assert float(val(hass, "level")) == before
    await gas(hass, freezer, 1101)
    assert float(val(hass, "meter")) == 1101


async def test_a_new_meter_goes_on(hass, metered, freezer):
    m = metered.runtime_data
    before = float(val(hass, "volume"))
    await call(hass, "swap_meter", end=1101, start=0)
    await tick(hass, freezer, seconds=5)
    assert float(val(hass, "meter")) == 0 and float(val(hass, "volume")) == pytest.approx(before - m.engine.factor, abs=1.1)
    await gas(hass, freezer, 1105)
    assert float(val(hass, "meter")) == 5
    await tick(hass, freezer, hours=3)
    await call(hass, "set_meter", value=6)
    assert m.readings[-1][1] == pytest.approx(1107) and float(val(hass, "meter")) == 6
    # The old deliveries keep the numbers of the old meter.
    assert m.snapshot()["fills"][-1]["meter"] == 1000


async def test_wrong_reading_can_be_removed(hass, manual, freezer):
    m = manual.runtime_data
    await tick(hass, freezer, days=1)
    await call(hass, "set_meter", value=1400)
    wrong = m.readings[-1][0]
    with pytest.raises(ServiceValidationError):
        await call(hass, "set_meter", value=1105)
    m.delete_reading(wrong)
    await call(hass, "set_meter", value=1105)
    assert m.readings[-1][1] == 1105
    for key, ts in (("unknown_reading", 5),):
        with pytest.raises(ServiceValidationError) as err:
            m.delete_reading(ts)
        assert err.value.translation_key == key
    m.fills[0]["meter"] = None
    with pytest.raises(ServiceValidationError) as err:
        m.delete_reading(m.readings[0][0])
    assert err.value.translation_key == "last_reading"


async def test_silent_sensor(hass, metered, freezer):
    assert metered.runtime_data.snapshot()["silent"] == 0
    before = float(val(hass, "volume"))
    await tick(hass, freezer, days=5, minutes=5)
    assert metered.runtime_data.snapshot()["silent"] == 5 and float(val(hass, "volume")) < before - 100


async def test_weather_without_a_sensor(hass, manual, freezer):
    forecast = [{"datetime": f"2031-01-{d}T12:00:00+01:00", "temperature": 23.0, "templow": 5.0} for d in range(21, 27)]

    async def answer(call):
        return {call.data["entity_id"]: {"forecast": forecast}}
    hass.services.async_register("weather", "get_forecasts", answer, supports_response="only")
    hass.states.async_set("weather.home", "sunny", {"temperature": 14.0, "temperature_unit": "°F", "supported_features": 1})
    early = val(hass, "warn_date")
    hass.config_entries.async_update_entry(manual, data={**manual.data, "weather_entity": "weather.home"})
    await hass.async_block_till_done()
    m = manual.runtime_data
    await m.async_statistics()
    assert len(m.outlook) == 6 and list(m.outlook.values())[0] == pytest.approx(-10)
    await tick(hass, freezer, minutes=11)
    assert list(m.engine.book.temps.values())[-1] == pytest.approx(-10)
    # A week of severe frost empties the tank earlier.
    assert val(hass, "warn_date") < early


async def test_diagnostics(hass, manual):
    from custom_components.tankspotter.diagnostics import async_get_config_entry_diagnostics
    import json
    d = await async_get_config_entry_diagnostics(hass, manual)
    assert "Tank" not in json.dumps(d) and d["readings"]["count"] == 2


async def test_states_do_not_change_every_time(hass, metered, freezer):
    first = {s.entity_id: s.state for s in hass.states.async_all() if "tank" in s.entity_id}
    await tick(hass, freezer, minutes=1)
    metered.runtime_data.refresh(); await hass.async_block_till_done()
    assert first == {s.entity_id: s.state for s in hass.states.async_all() if "tank" in s.entity_id}
