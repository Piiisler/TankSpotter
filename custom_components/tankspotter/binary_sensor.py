"""The two warnings."""

from typing import Any

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .entity import TankSpotterEntity
from .manager import TankSpotterConfigEntry


async def async_setup_entry(
    hass: HomeAssistant, entry: TankSpotterConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Add both warnings."""
    async_add_entities([Low(entry.runtime_data, "low"), High(entry.runtime_data, "high")])


class Low(TankSpotterEntity, BinarySensorEntity):
    """The warning level is reached."""

    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    @property
    def is_on(self) -> bool | None:
        """Compare with the limit."""
        engine, settings = self.manager.engine, self.manager.settings
        level = engine.level_at(engine.now)
        return None if level is None else level[0] <= settings.capacity * settings.warn / 100


class High(TankSpotterEntity, BinarySensorEntity):
    """More consumption than the weather explains. Not a gas or leak detector."""

    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    @property
    def is_on(self) -> bool:
        """Compare with the expected consumption."""
        found = self.manager.engine.unusual()
        return bool(found and found["high"])

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """How much more, in litres per day."""
        found, factor = self.manager.engine.unusual(), self.manager.engine.factor
        if not found:
            return None
        return {
            "deviation_percent": round(found["percent"]),
            "liters_per_day": round(found["actual"] * factor, 1),
            "expected_per_day": round(found["expected"] * factor, 1),
        }
