"""Level, consumption and costs."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass as Kind,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass as State,
)
from homeassistant.const import PERCENTAGE, EntityCategory, UnitOfMass, UnitOfTime, UnitOfVolume
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .const import CUBIC, HOURS, LEVEL, LITERS
from .entity import TankSpotterEntity
from .manager import Manager, TankSpotterConfigEntry


@dataclass(frozen=True, kw_only=True)
class Description(SensorEntityDescription):
    """A sensor and where its value comes from."""

    value: Callable[[Manager], float | date | datetime | None]
    digits: int = 2
    money: bool = False
    needs_area: bool = False


# Class and unit of the meter, and the unit of the conversion.
METERS = {
    CUBIC: (Kind.GAS, UnitOfVolume.CUBIC_METERS, "L/m³"),
    LITERS: (Kind.VOLUME, UnitOfVolume.LITERS, None),
    HOURS: (Kind.DURATION, UnitOfTime.HOURS, "L/h"),
}


def _level(m: Manager) -> tuple[float, float] | None:
    return m.engine.level_at(m.engine.now)


def _today(m: Manager) -> date:
    return m.engine.day_of(m.engine.now)


def _week(m: Manager) -> float | None:
    today = _today(m)
    week = m.total(today - timedelta(days=7), today - timedelta(days=1))
    return week["liters"] / week["days"] if week["days"] else None


def _year(key: str) -> Callable[[Manager], float | None]:
    return lambda m: m.total(_today(m).replace(month=1, day=1), _today(m))[key]


def _month(key: str) -> Callable[[Manager], float | None]:
    return lambda m: m.total(_today(m).replace(day=1), _today(m))[key]


def _days_left(m: Manager) -> int | None:
    day = m.engine.reach()["likely"]
    return None if day is None else (day - _today(m)).days


def _last_fill(m: Manager) -> datetime | None:
    fills = [f for f in m.engine.fills if f.liters]
    return dt_util.utc_from_timestamp(fills[-1].ts) if fills else None


SENSORS = (
    Description(
        key="level",
        digits=1,
        native_unit_of_measurement=PERCENTAGE,
        state_class=State.MEASUREMENT,
        suggested_display_precision=0,
        value=lambda m: (v := _level(m)) and v[0] / m.settings.capacity * 100,
    ),
    Description(
        key="volume",
        digits=0,
        device_class=Kind.VOLUME_STORAGE,
        native_unit_of_measurement=UnitOfVolume.LITERS,
        state_class=State.MEASUREMENT,
        suggested_display_precision=0,
        value=lambda m: (v := _level(m)) and v[0],
    ),
    Description(
        key="consumption",
        digits=1,
        native_unit_of_measurement="L/d",
        state_class=State.MEASUREMENT,
        suggested_display_precision=0,
        value=_week,
    ),
    Description(key="warn_date", device_class=Kind.DATE, value=lambda m: m.engine.reach()["likely"]),
    Description(
        key="days_left",
        native_unit_of_measurement=UnitOfTime.DAYS,
        suggested_display_precision=0,
        value=_days_left,
    ),
    Description(
        key="meter",
        state_class=State.TOTAL_INCREASING,
        suggested_display_precision=2,
        value=lambda m: m.shown(*m.engine.readings[-1]) if m.engine.readings else None,
    ),
    Description(key="last_delivery", device_class=Kind.TIMESTAMP, value=_last_fill),
    Description(key="cost_month", device_class=Kind.MONETARY, money=True, suggested_display_precision=2, value=_month("cost")),
    Description(key="cost_year", device_class=Kind.MONETARY, money=True, suggested_display_precision=2, value=_year("cost")),
    Description(
        key="own_cost_year", device_class=Kind.MONETARY, money=True, needs_area=True,
        suggested_display_precision=2, value=_year("own_cost"),
    ),
    Description(
        key="co2_year",
        digits=0,
        device_class=Kind.WEIGHT,
        native_unit_of_measurement=UnitOfMass.KILOGRAMS,
        suggested_display_precision=0,
        entity_registry_enabled_default=False,
        value=_year("co2"),
    ),
    Description(
        key="factor",
        entity_category=EntityCategory.DIAGNOSTIC,
        suggested_display_precision=2,
        value=lambda m: m.engine.factor,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: TankSpotterConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Add the sensors of one tank."""
    manager = entry.runtime_data
    async_add_entities(
        TankSensor(manager, d)
        for d in SENSORS
        if (not d.needs_area or manager.settings.area)
        # Without a meter there is nothing to show or to convert.
        and not (d.key == "meter" and manager.count == LEVEL)
        and not (d.key == "factor" and manager.count in (LEVEL, LITERS))
    )


class TankSensor(TankSpotterEntity, SensorEntity):
    """One number."""

    entity_description: Description

    def __init__(self, manager: Manager, description: Description) -> None:
        super().__init__(manager, description.key)
        self.entity_description = description
        if description.money:
            self._attr_native_unit_of_measurement = manager.hass.config.currency
        if description.key == "meter":
            self._attr_device_class, self._attr_native_unit_of_measurement, _ = METERS[manager.count]
        if description.key == "factor":
            self._attr_native_unit_of_measurement = METERS[manager.count][2]

    @property
    def native_value(self) -> float | date | datetime | None:
        """Calculated by the engine."""
        value = self.entity_description.value(self.manager)
        # Without rounding every refresh would be a new entry in the database.
        return round(value, self.entity_description.digits) if isinstance(value, float) else value

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """How sure the level and the date are."""
        m, key = self.manager, self.entity_description.key
        if key == "level" and (level := _level(m)):
            return {"accuracy": round(level[1] / m.settings.capacity * 100, 1)}
        if key == "warn_date":
            reach = m.engine.reach()
            return {"earliest": reach["early"], "latest": reach["late"]}
        if key == "factor":
            return {"calibrated": m.engine.calibrated}
        return None
