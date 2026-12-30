"""Data that helps to find a mistake, without names."""

from typing import Any

from homeassistant.core import HomeAssistant

from .manager import TankSpotterConfigEntry


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: TankSpotterConfigEntry
) -> dict[str, Any]:
    """Settings, the end of the book and what the engine makes of it."""
    m = entry.runtime_data
    e = m.engine
    return {
        # The names of entities often tell where and with whom somebody lives.
        "settings": {k: True if k.endswith("_entity") and v else v for k, v in entry.data.items()},
        "readings": {"count": len(m.readings), "last": m.readings[-20:]},
        "sensor": {"raw": m.raw, "offset": m.offset, "watched": m.watched, "silent_days": m.silent_days},
        "swaps": m.swaps,
        "deliveries": [{k: f[k] for k in ("ts", "percent", "liters", "meter")} for f in m.fills],
        "engine": {
            "level": e.level_at(e.now),
            "factor": [e.factor, e.factor_sigma, e.calibrated],
            "doubtful": e.doubtful,
            "model": e.model and [e.model.base, e.model.slope],
            "unusual": e.unusual(),
            "days_with_temperature": len(e.book.temps),
            "days_with_heat": len(m.heat),
            "forecast_days": len(m.outlook),
        },
    }
