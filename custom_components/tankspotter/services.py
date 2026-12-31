"""Actions: enter a receipt or a meter reading, read the statistics."""

from datetime import timedelta

import voluptuous as vol

from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse, callback
from homeassistant.helpers import config_validation as cv
from homeassistant.util import dt as dt_util

from .const import CUBIC, DOMAIN, HOURS
from .manager import Manager, refuse

ENTRY = {vol.Optional("entry_id"): cv.string}
PERCENT = vol.All(vol.Coerce(float), vol.Range(0, 100))
AMOUNT = vol.All(vol.Coerce(float), vol.Range(min=0, min_included=False, max=1e6))
METER = vol.All(vol.Coerce(float), vol.Range(0, 1e9))
MONEY = vol.All(vol.Coerce(float), vol.Range(0, 1e6))
DELIVERY = {
    vol.Optional("percent"): PERCENT,
    vol.Optional("liters"): AMOUNT,
    vol.Optional("meter"): METER,
    vol.Optional("cost"): MONEY,
}


def find(hass: HomeAssistant, entry_id: str | None) -> Manager:
    """The wanted tank, or simply the first one."""
    for key, manager in hass.data[DOMAIN].items():
        if entry_id in (None, key):
            return manager
    raise refuse("not_loaded")


@callback
def async_setup(hass: HomeAssistant) -> None:
    """Register all actions."""

    async def add_delivery(call: ServiceCall) -> None:
        data = dict(call.data)
        manager = find(hass, data.pop("entry_id", None))
        manager.save_fill(data.pop("time", None) or dt_util.utcnow(), **data)

    async def set_meter(call: ServiceCall) -> None:
        find(hass, call.data.get("entry_id")).set_meter(call.data["value"], call.data.get("time"))

    async def swap_meter(call: ServiceCall) -> None:
        find(hass, call.data.get("entry_id")).swap_meter(call.data["start"], call.data.get("end"))

    async def get_statistics(call: ServiceCall) -> ServiceResponse:
        manager = find(hass, call.data.get("entry_id"))
        today = dt_util.now().date()
        first = call.data.get("start") or today - timedelta(days=365)
        result = manager.total(first, call.data.get("end") or today)
        if manager.count != CUBIC:
            # Neither cubic metres nor gas.
            counted = result.pop("m3")
            result["oil"] = result.pop("gas")
            if manager.count == HOURS:
                result["hours"] = counted
        return result

    hass.services.async_register(
        DOMAIN, "add_delivery", add_delivery,
        vol.Schema({**ENTRY, vol.Optional("time"): cv.datetime, **DELIVERY}),
    )
    hass.services.async_register(
        DOMAIN, "set_meter", set_meter,
        vol.Schema({**ENTRY, vol.Required("value"): METER, vol.Optional("time"): cv.datetime}),
    )
    hass.services.async_register(
        DOMAIN, "swap_meter", swap_meter,
        vol.Schema({**ENTRY, vol.Required("start"): METER, vol.Optional("end"): METER}),
    )
    hass.services.async_register(
        DOMAIN, "get_statistics", get_statistics,
        vol.Schema({**ENTRY, vol.Optional("start"): cv.date, vol.Optional("end"): cv.date}),
        supports_response=SupportsResponse.ONLY,
    )
