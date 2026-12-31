import json
from pathlib import Path

import pytest
from homeassistant import config_entries
from homeassistant.util import dt as dt_util

from custom_components.tankspotter.const import DOMAIN

from .conftest import M, load
from .test_integration import gas, val

TANK = {"name": "Gastank", "capacity": 4850, "warn_percent": 30, "high_percent": 30}
NOW = "2031-01-20 11:00:00"


async def wizard(hass, *answers, fuel="gas", count=None):
    """Walk through the steps, stop at the first form that complains."""
    r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert (r["type"], r["step_id"], r["menu_options"]) == ("menu", "user", ["gas", "oil"])
    r = await hass.config_entries.flow.async_configure(r["flow_id"], {"next_step_id": fuel})
    for step, data in answers:
        if r["type"] == "menu":
            r = await hass.config_entries.flow.async_configure(r["flow_id"], {"next_step_id": f"oil_{count}"})
        assert (r["type"], r["step_id"]) == ("form", step), r
        r = await hass.config_entries.flow.async_configure(r["flow_id"], data)
        if r["type"] == "form" and r["errors"]:
            break
    await hass.async_block_till_done()
    return r


async def change(hass, entry, menu, *answers):
    """The cogwheel."""
    r = await hass.config_entries.options.async_init(entry.entry_id)
    assert r["type"] == "menu"
    r = await hass.config_entries.options.async_configure(r["flow_id"], {"next_step_id": menu})
    for step, data in answers:
        assert (r["type"], r["step_id"]) == ("form", step), r
        r = await hass.config_entries.options.async_configure(r["flow_id"], data)
    await hass.async_block_till_done()
    return r


async def test_everything_by_hand(hass):
    hass.states.async_set("sensor.aussentemperatur", 3, {"device_class": "temperature", "state_class": "measurement", "unit_of_measurement": "°C"})
    hass.states.async_set("weather.home", "sunny", {})
    r = await wizard(
        hass, ("tank", TANK), ("source", {"source": "by_hand"}), ("reading", {"meter_now": 560}),
        ("start", {"start_percent": 80, "start_time": "2031-01-15 08:00:00", "start_meter": 500, "start_liters": 2000}),
        ("weather", {"temperature_entity": "sensor.aussentemperatur", "weather_entity": "weather.home"}),
        ("costs", {"price_ct": 12.5, "annual_kwh": 40000, "extras": {"year": 2030, "rental": 365, "power": 100}}),
        ("own", {"heat_ratio": 45}),
    )
    assert r["type"] == "create_entry" and r["title"] == "Gastank"
    entry = r["result"]; m = entry.runtime_data
    assert [x[1] for x in m.readings] == [500, 560] and m.fills[0]["liters"] == 2000
    assert m.prices == {"2031-01-01": 0.125} and m.extras == {"2030": {"rental": 365, "power": 100}}
    assert m.settings.annual_kwh == 40000 and "meter_entity" not in entry.data
    # The first answers live in the book now and nowhere else.
    assert not [k for k in entry.data if k.startswith("start") or k == "meter_now"]
    assert await hass.config_entries.async_reload(entry.entry_id)
    assert [x[1] for x in entry.runtime_data.readings] == [500, 560]


async def test_only_what_is_necessary(hass):
    r = await wizard(
        hass, ("tank", TANK), ("source", {"source": "by_hand"}), ("reading", {"meter_now": 7}),
        ("start", {"start_percent": 60, "start_time": NOW}), ("weather", {}), ("costs", {"extras": {"year": 2030}}), ("own", {"heat_ratio": 45}),
    )
    m = r["result"].runtime_data
    assert m.prices == {} and m.extras == {} and m.engine.level_at(m.engine.now)[0] == pytest.approx(2910)


async def test_pulse_sensor_from_the_list(hass, freezer):
    hass.states.async_set(M, 3, {"unit_of_measurement": "m³", "device_class": "gas", "state_class": "total_increasing", "friendly_name": "Gaszähler"})
    r = await wizard(
        hass, ("tank", TANK), ("source", {"source": M}), ("reading", {"meter_now": 1100}),
        ("start", {"start_percent": 80, "start_time": "2031-01-10 08:00:00", "start_meter": 1000}),
        ("weather", {}), ("costs", {"extras": {"year": 2030}}), ("own", {"heat_ratio": 45}),
    )
    assert r["type"] == "create_entry"
    await gas(hass, freezer, 5)
    assert float(val(hass, "meter")) == 1102


@pytest.mark.parametrize(("start", "field", "error"), [
    ({"start_time": "2031-02-15 08:00:00", "start_meter": 5}, "start_time", "future"),
    ({"start_time": "2031-01-15 08:00:00"}, "start_meter", "meter_needed"),
    ({"start_time": "2031-01-15 08:00:00", "start_meter": 9}, "start_meter", "meter_order"),
])
async def test_mistakes(hass, start, field, error):
    r = await wizard(hass, ("tank", TANK), ("source", {"source": "by_hand"}), ("reading", {"meter_now": 7}), ("start", {"start_percent": 80, **start}))
    assert r["type"] == "form" and r["errors"] == {field: error}


async def test_nothing_is_guessed(hass):
    """Home Assistant would fill in the smallest number for required fields."""
    no_size = {k: v for k, v in TANK.items() if k != "capacity"}
    hand = ("source", {"source": "by_hand"})
    for steps, field in (
        ([("tank", no_size)], "capacity"),
        ([("tank", TANK), hand, ("reading", {})], "meter_now"),
        ([("tank", TANK), hand, ("reading", {"meter_now": 5}), ("start", {"start_time": NOW})], "start_percent"),
    ):
        assert (await wizard(hass, *steps))["errors"] == {field: "missing"}


async def test_suggestions(hass):
    from custom_components.tankspotter.discover import find_heat, find_meters, find_outdoor, find_weather
    T = {"device_class": "temperature", "state_class": "measurement", "unit_of_measurement": "°C"}
    G = {"device_class": "gas", "state_class": "total_increasing", "unit_of_measurement": "m³"}
    assert (find_heat(hass), find_meters(hass), find_outdoor(hass), find_weather(hass)) == (None, [], None, None)
    for eid, a in {
        "sensor.wohnzimmer_temperatur": T, "sensor.terrasse_temperatur": T, "sensor.nordseite_aussentemperatur": T, "sensor.aussen_taupunkt": T,
        "sensor.gas_heute": G, "sensor.gaszaehler": G, "sensor.wasser": {**G, "device_class": "water"},
        "sensor.gas_kwh": {**G, "device_class": "gas", "unit_of_measurement": "kWh"},
        "sensor.heat_meter_today": {"device_class": "energy"}, "sensor.heat_meter_energy": {"device_class": "energy"},
    }.items():
        hass.states.async_set(eid, 1, a)
    assert [s.entity_id for s in find_meters(hass)] == ["sensor.gaszaehler", "sensor.gas_heute"]
    assert find_outdoor(hass) == "sensor.nordseite_aussentemperatur" and find_heat(hass) == "sensor.heat_meter_energy"


async def test_cogwheel(hass, manual):
    r = await change(hass, manual, "tank", ("tank", {**TANK, "name": "Neu", "capacity": 6000}))
    assert r["type"] == "create_entry" and (manual.title, manual.runtime_data.settings.capacity) == ("Neu", 6000)
    await change(hass, manual, "weather", ("weather", {"temperature_entity": "sensor.x"}))
    assert manual.data["temperature_entity"] == "sensor.x"
    await change(hass, manual, "weather", ("weather", {}))
    assert "temperature_entity" not in manual.data
    await change(hass, manual, "price", ("price", {"price_ct": 11, "since": "2031-01-05", "kwh_per_m3": 26}))
    assert manual.runtime_data.prices == {"2031-01-05": 0.11} and manual.runtime_data.engine.kwh_per_m3 == 26
    await change(hass, manual, "year", ("year", {"year": "2030"}), ("extras", {"billing": 300}))
    await change(hass, manual, "year", ("year", {"year": "2031"}), ("extras", {"billing": 310, "other": 5}))
    assert manual.runtime_data.extras == {"2030": {"billing": 300}, "2031": {"billing": 310, "other": 5}}
    await change(hass, manual, "year", ("year", {"year": "2030"}), ("extras", {}))
    assert list(manual.runtime_data.extras) == ["2031"]
    await change(hass, manual, "own", ("own", {"heat_ratio": 50, "area_percent": 12.5}))
    assert manual.runtime_data.settings.area == 12.5 and val(hass, "own_cost_year")
    assert manual.runtime_data.settings.capacity == 6000 and manual.runtime_data.extras


async def test_from_hand_to_sensor_and_back(hass, manual, freezer):
    """The usual way: start by hand, the sensor arrives weeks later and starts at zero."""
    hass.states.async_set(M, 0.5, {"unit_of_measurement": "m³", "device_class": "gas", "state_class": "total_increasing"})
    r = await change(hass, manual, "source", ("source", {"source": M}), ("reading", {"meter_now": 5}))
    assert r["type"] == "form" and r["errors"] == {"meter_now": "meter_order"}
    await change(hass, manual, "source", ("source", {"source": M}), ("reading", {"meter_now": 1110}))
    assert manual.data["meter_entity"] == M and float(val(hass, "meter")) == 1110
    await gas(hass, freezer, 2.5)
    assert float(val(hass, "meter")) == 1112
    assert await hass.config_entries.async_reload(manual.entry_id)
    await gas(hass, freezer, 3)
    assert float(val(hass, "meter")) == 1112.5
    await change(hass, manual, "source", ("source", {"source": "by_hand"}), ("reading", {"meter_now": 1113}))
    await gas(hass, freezer, 50)
    assert float(val(hass, "meter")) == 1113 and "meter_entity" not in manual.data


async def test_missing_entity_is_reported(hass):
    from homeassistant.helpers import issue_registry as ir
    entry = await load(hass, meter_now=1100, temperature_entity="sensor.gone")
    issue = ir.async_get(hass).async_get_issue(DOMAIN, f"missing_{entry.entry_id}")
    assert issue and issue.translation_placeholders["entities"] == "sensor.gone"
    await change(hass, entry, "weather", ("weather", {}))
    assert not ir.async_get(hass).async_get_issue(DOMAIN, f"missing_{entry.entry_id}")


def test_both_languages_are_complete():
    def keys(d, p=""):
        return {x for k, v in d.items() for x in (keys(v, f"{p}{k}.") if isinstance(v, dict) else {p + k})}
    base = Path("custom_components/tankspotter/translations")
    de, en = (json.loads((base / f"{x}.json").read_text()) for x in ("de", "en"))
    assert keys(de) == keys(en)
    assert dt_util.now()
