"""TankSpotter knows how full a tank is without a sensor in the tank."""

from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.typing import ConfigType
from homeassistant.loader import async_get_integration

from . import api, services
from .const import CARD_URL, DOMAIN, START_KEYS
from .manager import Manager, TankSpotterConfigEntry

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
PLATFORMS = [Platform.BINARY_SENSOR, Platform.SENSOR]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Offer the dashboard card, its interface and the actions."""
    hass.data.setdefault(DOMAIN, {})
    api.async_setup(hass)
    services.async_setup(hass)
    card = Path(__file__).parent / "www" / "tankspotter-card.js"
    await hass.http.async_register_static_paths([StaticPathConfig(CARD_URL, str(card), False)])
    version = (await async_get_integration(hass, DOMAIN)).version
    add_extra_js_url(hass, f"{CARD_URL}?v={version}")
    return True


async def async_setup_entry(hass: HomeAssistant, entry: TankSpotterConfigEntry) -> bool:
    """Set up one tank."""
    manager = entry.runtime_data = Manager(hass, entry)
    await manager.async_start()
    if any(key in entry.data for key in START_KEYS):
        # They are in the book now, where they can be changed.
        rest = {k: v for k, v in entry.data.items() if k not in START_KEYS}
        hass.config_entries.async_update_entry(entry, data=rest)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    hass.data[DOMAIN][entry.entry_id] = manager
    async_dispatcher_send(hass, manager.signal)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: TankSpotterConfigEntry) -> bool:
    """Unload one tank."""
    hass.data[DOMAIN].pop(entry.entry_id, None)
    await entry.runtime_data.async_stop()
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: TankSpotterConfigEntry) -> None:
    """Delete the book together with the tank."""
    await Manager(hass, entry).async_remove()


async def _async_reload(hass: HomeAssistant, entry: TankSpotterConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)
