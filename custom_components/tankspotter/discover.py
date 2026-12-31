"""Suggest meters, outdoor sensors and heat meters Home Assistant already has.

The kind of an entity counts first, typical words in its id or name second.
"""

import re

from homeassistant.core import HomeAssistant, State, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.util.unit_conversion import VolumeConverter

from .const import DOMAIN, LITERS

OUTSIDE = r"aussen|außen|outdoor|outside|draussen|draußen|exterior|garten|balkon|terrasse"
NOT_AIR = r"prognos|forecast|vorhersage|gefuehlt|gefühlt|apparent|feels|taupunkt|dew|min\b|max\b|_min|_max|vorlauf|wasser|water|boden|pool"
PERIOD = r"heute|today|tag\b|daily|woche|week|monat|month|jahr|year|gestern|yesterday"


@callback
def _sensors(hass: HomeAssistant, device_class: str) -> list[tuple[State, str]]:
    registry = er.async_get(hass)
    out = []
    for state in hass.states.async_all("sensor"):
        if state.attributes.get("device_class") != device_class:
            continue
        entry = registry.async_get(state.entity_id)
        if entry is None or entry.platform != DOMAIN:
            out.append((state, f"{state.entity_id} {state.name}".casefold()))
    return out


@callback
def find_meters(hass: HomeAssistant) -> list[State]:
    """Counters that could be the gas meter, the best one first."""
    found = []
    for kind in ("gas", "volume"):
        for state, text in _sensors(hass, kind):
            if state.attributes.get("unit_of_measurement") not in VolumeConverter.VALID_UNITS:
                continue
            if state.attributes.get("state_class") not in ("total", "total_increasing"):
                continue
            named = bool(re.search(r"gas|propan|lpg", text))
            if kind == "gas" or named:
                found.append((not named, bool(re.search(PERIOD, text)), text, state))
    return [f[-1] for f in sorted(found, key=lambda f: f[:3])]


@callback
def find_oil_meter(hass: HomeAssistant, count: str) -> str | None:
    """An oil meter or the hours of a burner, if the name leaves no doubt."""
    kinds, words = (
        (("volume", "volume_storage"), r"(oel|öl|oil).?(z(ae|ä)hler|verbrauch|meter|consumption)")
        if count == LITERS
        else (("duration",), r"(brenner|burner).*(stunden|laufzeit|hours|runtime|time)|betriebsstunden")
    )
    for kind in kinds:
        for state, text in _sensors(hass, kind):
            if state.attributes.get("state_class") not in ("total", "total_increasing"):
                continue
            if re.search(words, text) and not re.search(PERIOD, text):
                return state.entity_id
    return None


@callback
def find_outdoor(hass: HomeAssistant) -> str | None:
    """The most likely outdoor temperature."""
    best: tuple[int, str] | None = None
    for state, text in _sensors(hass, "temperature"):
        if not re.search(OUTSIDE, text) or re.search(NOT_AIR, text):
            continue
        score = 2 * bool(re.search(r"aussentemp|außentemp|outdoor_temp|outside_temp", text))
        score += state.attributes.get("state_class") == "measurement"
        if best is None or score > best[0]:
            best = (score, state.entity_id)
    return best and best[1]


@callback
def find_weather(hass: HomeAssistant) -> str | None:
    """The weather, if there is exactly one way to read it."""
    ids = sorted(hass.states.async_entity_ids("weather"))
    return ids[0] if ids else None


@callback
def find_heat(hass: HomeAssistant) -> str | None:
    """A heat meter of the own home."""
    for state, text in _sensors(hass, "energy"):
        if re.search(r"waermez|wärmez|waermemeng|wärmemeng|heat_?meter|heat meter", text) and not re.search(PERIOD, text):
            return state.entity_id
    return None
