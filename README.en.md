<p align="center"><img src="custom_components/tankspotter/brand/icon.png" width="120" alt=""></p>

# TankSpotter

[Deutsch](README.md) · **English**

**Knows how full your gas or oil tank is. Without a sensor in the tank.**

TankSpotter is an integration for Home Assistant. It treats your tank like a bank account: each delivery is a deposit, the consumption is the withdrawal, the level is the balance.

> [!WARNING]
> TankSpotter calculates, it does not measure. It is **no gas or leak detector** and does not replace a required gauge. If you smell gas: get out and call for help.

![Overview](docs/bilder/uebersicht.png)

*All pictures show an invented house. The card speaks English and German.*

## What you need

A tank, its size, one known level to start with and a source for the consumption:

| Tank | Consumption from |
|---|---|
| **Liquid gas** (propane) | the gas meter behind the tank |
| **Heating oil** | levels you read off, running hours of the burner **or** an oil meter in litres |

Meters work by hand or as a sensor in Home Assistant. For an oil tank a dipstick is enough, too.

## What it does

- **Everything at a glance:** one sentence and four coloured tiles for level, range, consumption and costs
- **Level** in percent and litres, with an honest accuracy
- **Forecast** of the day your warning level is reached. It knows that January needs more gas than May
- **Calibrates itself:** It finds out from your receipts how many litres are in one m³ of gas or pass the burner in one hour
- **Consumption** per month, year and heating season, with last year and the outdoor temperature
- **Costs** of gas or oil and everything else that belongs to heating
- **Your part** in a house with several homes, estimated with your heat meter
- **Two warning sensors:** level low, and more consumption than the weather explains

| Consumption | Costs |
|---|---|
| ![Consumption](docs/bilder/verbrauch.png) | ![Costs](docs/bilder/kosten.png) |

### With heating oil

![Oil tank without a meter](docs/bilder/oel.png)

## Install

[![Open TankSpotter in the Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Piiisler&repository=TankSpotter&category=integration)

Or by hand: **Settings › Marketplace › Add from link**, enter `Piiisler/TankSpotter`, install it and restart Home Assistant. You need Home Assistant 2026.11 or newer.

## Set up

**Settings › Devices & services › Add integration › TankSpotter.** First you choose liquid gas or heating oil, then a guide takes you through six steps:

1. **Tank:** size and when to warn
2. **Consumption:** gas meter, for oil the level, running hours or oil meter
3. **Known level:** for example from the last receipt
4. **Weather:** outdoor temperature and weather service (recommended)
5. **Costs:** price, yearly consumption and other heating costs (optional)
6. **Your part:** only for houses with several homes (optional)

Then add the card **TankSpotter** to a dashboard (`type: custom:tankspotter-card`). It looks best in full width. If you prefer it without the tiles: `tiles: false`. You can change everything later with **Configure**.

## Everyday use

- **New delivery?** Tap **Receipt** in the card, enter litres and level. TankSpotter finds the meter reading itself.
- **Oil tank without a meter?** Read it off and tap **Level**, every two to four weeks is enough. The way of measuring cannot be changed later, set up the tank again for that.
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
