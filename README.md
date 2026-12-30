<p align="center"><img src="custom_components/tankspotter/brand/icon.png" width="120" alt=""></p>

# TankSpotter

**English** · [Deutsch](README.de.md)

**Knows how full your gas tank is. Without a sensor in the tank.**

TankSpotter is an integration for Home Assistant. It treats your tank like a bank account: each delivery is a deposit, the gas meter is the withdrawal, the level is the balance.

> [!WARNING]
> TankSpotter calculates, it does not measure. It is **no gas detector** and does not replace a required gauge. If you smell gas: get out and call for help.

![Overview](docs/bilder/uebersicht.png)

*All pictures show an invented house. The card speaks English and German.*

## What you need

- a tank with liquid propane, and its size
- a gas meter behind it, read by hand or as a sensor in Home Assistant
- one known level to start with, for example from the last receipt

## What it does

- **Level** in percent and litres, with an honest accuracy
- **Forecast** of the day your warning level is reached. It knows that January needs more gas than May
- **Calibrates itself:** From the second delivery on it finds out how many litres are in one m³
- **Consumption** per month, year and heating season, with last year and the outdoor temperature
- **Costs** of gas and everything else that belongs to heating
- **Your part** in a house with several homes, estimated with your heat meter
- **Two warning sensors:** level low, and more consumption than the weather explains

| Consumption | Costs |
|---|---|
| ![Consumption](docs/bilder/verbrauch.png) | ![Costs](docs/bilder/kosten.png) |

## Install

[![Open TankSpotter in the Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Piiisler&repository=TankSpotter&category=integration)

Or by hand: **Settings › Marketplace › Add from link**, enter `Piiisler/TankSpotter`, install it and restart Home Assistant. You need Home Assistant 2026.11 or newer.

## Set up

**Settings › Devices & services › Add integration › TankSpotter.** A guide takes you through six steps:

1. **Tank:** size and when to warn
2. **Gas meter:** a sensor from the list or entries by hand
3. **Last delivery:** level, date and meter reading
4. **Weather:** outdoor temperature and weather service (recommended)
5. **Costs:** gas price and other heating costs (optional)
6. **Your part:** only for houses with several homes (optional)

Then add the card **TankSpotter** to a dashboard (`type: custom:tankspotter-card`). You can change everything later with **Configure**.

## Everyday use

- **New delivery?** Tap **Receipt** in the card, enter litres and level. TankSpotter finds the meter reading itself.
- **No sensor?** Tap **Meter** every week or two, in between it calculates.
- **Pulse sensor?** An entry under **Meter** matches it to the real meter.
- **Notifications:** There is a blueprint in `blueprints/automation/tankspotter`.

## Actions

`tankspotter.add_delivery`, `tankspotter.set_meter`, `tankspotter.swap_meter` and `tankspotter.get_statistics`

## Bugs, wishes, feedback

[**Tell us here**](https://github.com/Piiisler/TankSpotter/issues/new/choose) and pick what fits. All you need is a free GitHub account. You also find the link in the card, in the book.

For bugs, the diagnostics help: **Settings › Devices & services › TankSpotter › three dots › Download diagnostics**. They contain no names of entities, but your settings, meter readings and deliveries.

## Privacy

Everything is calculated in your Home Assistant, without an account and without a cloud.

[Changelog](CHANGELOG.md) (German) · [MIT licence](LICENSE)
