"""What the dashboard card needs: read and enter."""

from datetime import date
from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.components.websocket_api import ActiveConnection
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.dispatcher import async_dispatcher_connect

from .const import KINDS
from .manager import Manager
from .services import AMOUNT, METER, MONEY, PERCENT, find

type Message = dict[str, Any]
ENTRY = {vol.Optional("entry_id"): str}


def _day(value: Any) -> str:
    return date.fromisoformat(value).isoformat()


@callback
def async_setup(hass: HomeAssistant) -> None:
    """Register all commands."""
    for command in (ws_subscribe, ws_fill, ws_delete, ws_meter, ws_unread, ws_swap, ws_costs):
        websocket_api.async_register_command(hass, command)


def _tank(hass: HomeAssistant, connection: ActiveConnection, msg: Message) -> Manager | None:
    try:
        return find(hass, msg.get("entry_id"))
    except HomeAssistantError:
        connection.send_error(msg["id"], "not_loaded", "TankSpotter is not loaded")
        return None


def _answer(connection: ActiveConnection, msg: Message, action: Any) -> None:
    """Run it and hand the reason of a refusal to the card."""
    try:
        action()
    except HomeAssistantError as err:
        connection.send_error(msg["id"], err.translation_key or "failed", str(err))
    else:
        connection.send_result(msg["id"])


@websocket_api.websocket_command({vol.Required("type"): "tankspotter/subscribe", **ENTRY})
@callback
def ws_subscribe(hass: HomeAssistant, connection: ActiveConnection, msg: Message) -> None:
    """Send everything, now and after each change."""
    if (manager := _tank(hass, connection, msg)) is None:
        return

    @callback
    def send() -> None:
        connection.send_message(websocket_api.event_message(msg["id"], manager.snapshot()))

    connection.subscriptions[msg["id"]] = async_dispatcher_connect(hass, manager.signal, send)
    connection.send_result(msg["id"])
    send()


@websocket_api.websocket_command(
    {
        vol.Required("type"): "tankspotter/fill",
        **ENTRY,
        vol.Optional("fill_id"): str,
        vol.Required("time"): cv.datetime,
        vol.Optional("percent"): PERCENT,
        vol.Optional("liters"): AMOUNT,
        vol.Optional("meter"): METER,
        vol.Optional("cost"): MONEY,
    }
)
@websocket_api.require_admin
@callback
def ws_fill(hass: HomeAssistant, connection: ActiveConnection, msg: Message) -> None:
    """Enter or correct a receipt."""
    if manager := _tank(hass, connection, msg):
        values = {k: msg.get(k) for k in ("percent", "liters", "meter", "cost", "fill_id")}
        _answer(connection, msg, lambda: manager.save_fill(msg["time"], **values))


@websocket_api.websocket_command(
    {vol.Required("type"): "tankspotter/delete", **ENTRY, vol.Required("fill_id"): str}
)
@websocket_api.require_admin
@callback
def ws_delete(hass: HomeAssistant, connection: ActiveConnection, msg: Message) -> None:
    """Remove a receipt."""
    if manager := _tank(hass, connection, msg):
        _answer(connection, msg, lambda: manager.delete_fill(msg["fill_id"]))


@websocket_api.websocket_command(
    {
        vol.Required("type"): "tankspotter/meter",
        **ENTRY,
        vol.Required("value"): METER,
        vol.Optional("time"): cv.datetime,
    }
)
@websocket_api.require_admin
@callback
def ws_meter(hass: HomeAssistant, connection: ActiveConnection, msg: Message) -> None:
    """Enter what the meter shows."""
    if manager := _tank(hass, connection, msg):
        _answer(connection, msg, lambda: manager.set_meter(msg["value"], msg.get("time")))


@websocket_api.websocket_command(
    {vol.Required("type"): "tankspotter/unread", **ENTRY, vol.Required("ts"): vol.Coerce(float)}
)
@websocket_api.require_admin
@callback
def ws_unread(hass: HomeAssistant, connection: ActiveConnection, msg: Message) -> None:
    """Remove a reading."""
    if manager := _tank(hass, connection, msg):
        _answer(connection, msg, lambda: manager.delete_reading(msg["ts"]))


@websocket_api.websocket_command(
    {
        vol.Required("type"): "tankspotter/swap",
        **ENTRY,
        vol.Required("start"): METER,
        vol.Optional("end"): METER,
    }
)
@websocket_api.require_admin
@callback
def ws_swap(hass: HomeAssistant, connection: ActiveConnection, msg: Message) -> None:
    """A new gas meter was installed."""
    if manager := _tank(hass, connection, msg):
        _answer(connection, msg, lambda: manager.swap_meter(msg["start"], msg.get("end")))


@websocket_api.websocket_command(
    {
        vol.Required("type"): "tankspotter/costs",
        **ENTRY,
        vol.Required("prices"): {_day: vol.All(vol.Coerce(float), vol.Range(0, 100))},
        vol.Required("extras"): {vol.Match(r"^20\d\d$"): {vol.In(KINDS): MONEY}},
    }
)
@websocket_api.require_admin
@callback
def ws_costs(hass: HomeAssistant, connection: ActiveConnection, msg: Message) -> None:
    """Replace prices and other heating costs."""
    if manager := _tank(hass, connection, msg):
        _answer(connection, msg, lambda: manager.save_costs(msg["prices"], msg["extras"]))
