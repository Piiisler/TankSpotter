import json
from pathlib import Path

import pytest
from homeassistant import config_entries
from homeassistant.util import dt as dt_util

from custom_components.tankspotter.const import DOMAIN

from .conftest import M

T = {"name": "Gastank", "capacity": 4850, "warn_percent": 30, "start_percent": 80, "better": {"high_percent": 30}, "own": {"heat_ratio": 45}}


async def begin(hass, **d):
    r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert r["type"] == "form"
    return await hass.config_entries.flow.async_configure(r["flow_id"], {**T, **d})


async def test_by_hand(hass):
    r = await begin(hass, start_time="2031-01-15 08:00:00", start_meter=500, meter_now=560)
    await hass.async_block_till_done()
    assert r["type"] == "create_entry" and r["title"] == "Gastank"
    m = r["result"].runtime_data
    assert [x[1] for x in m.readings] == [500, 560] and m.settings.capacity == 4850
    r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_RECONFIGURE, "entry_id": r["result"].entry_id})
    r = await hass.config_entries.flow.async_configure(r["flow_id"], {"name": "Tank", "capacity": 6000, "warn_percent": 25, "better": {"high_percent": 50, "annual_kwh": 40000}, "own": {"heat_ratio": 45, "area_percent": 20}})
    assert r["reason"] == "reconfigure_successful"
    await hass.async_block_till_done()
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    s = entry.runtime_data.settings
    assert (entry.title, s.capacity, s.warn, s.high, s.annual_kwh, s.area) == ("Tank", 6000, 25, 50, 40000, 20)
    assert len(entry.runtime_data.readings) == 2


async def test_with_sensor(hass):
    hass.states.async_set(M, 77, {"unit_of_measurement": "m³", "device_class": "gas"})
    r = await begin(hass, start_time=dt_util.now().strftime("%Y-%m-%d %H:%M:%S"), meter_entity=M)
    await hass.async_block_till_done()
    assert r["type"] == "create_entry" and r["result"].runtime_data.readings[-1][1] == 77


@pytest.mark.parametrize(("data", "field", "error"), [
    ({"start_time": "2031-02-15 08:00:00", "start_meter": 5}, "start_time", "future"),
    ({"start_time": "2031-01-15 08:00:00"}, "start_meter", "meter_needed"),
    ({"start_time": "2031-01-15 08:00:00", "meter_now": 7}, "start_meter", "meter_needed"),
    ({"start_time": "2031-01-20 10:59:00", "meter_entity": "sensor.gone"}, "start_meter", "meter_needed"),
    ({"start_time": "2031-01-15 08:00:00", "start_meter": 9, "meter_now": 7}, "meter_now", "meter_order"),
])
async def test_mistakes(hass, data, field, error):
    r = await begin(hass, **data)
    assert r["type"] == "form" and r["errors"] == {field: error}


def test_both_languages_are_complete():
    def keys(d, p=""):
        return {x for k, v in d.items() for x in (keys(v, f"{p}{k}.") if isinstance(v, dict) else {p + k})}
    base = Path("custom_components/tankspotter/translations")
    de, en = (json.loads((base / f"{x}.json").read_text()) for x in ("de", "en"))
    assert keys(de) == keys(en)
