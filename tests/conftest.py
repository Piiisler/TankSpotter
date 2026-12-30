import logging
from unittest.mock import patch

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry, mock_component

from custom_components.tankspotter.const import DOMAIN

M = "sensor.gas"


class _Errors(logging.Handler):
    """Home Assistant swallows exceptions in listeners. Tests must not."""

    def __init__(self):
        super().__init__(logging.ERROR)
        self.found = []

    def emit(self, record):
        if "Error handling message" not in record.getMessage():
            self.found.append(self.format(record))


@pytest.fixture(autouse=True)
def _no_hidden_errors():
    handler = _Errors(); logging.getLogger().addHandler(handler)
    yield
    logging.getLogger().removeHandler(handler)
    assert not handler.found, handler.found[0]


@pytest.fixture(autouse=True)
async def _custom(recorder_mock, enable_custom_integrations, hass, freezer):
    mock_component(hass, "frontend")
    await hass.config.async_set_time_zone("Europe/Berlin")
    freezer.move_to("2031-01-20 11:00:00+01:00")
    with patch("custom_components.tankspotter.add_extra_js_url"):
        yield


async def load(hass, **data):
    base = {"capacity": 5000, "warn_percent": 30, "start_percent": 80, "start_time": "2031-01-10T08:00:00+01:00", "start_meter": 1000}
    entry = MockConfigEntry(domain=DOMAIN, title="Tank", data={**base, **data})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


@pytest.fixture
async def manual(hass):
    return await load(hass, meter_now=1100)


@pytest.fixture
async def metered(hass):
    hass.states.async_set(M, 1100, {"unit_of_measurement": "m³", "device_class": "gas"})
    return await load(hass, meter_entity=M)
