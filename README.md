<p align="center"><img src="custom_components/tankspotter/brand/icon.png" width="120" alt=""></p>

# TankSpotter

**Deutsch** · [English](README.en.md)

**Weiß, wie voll dein Gas- oder Öltank ist. Ganz ohne Sensor im Tank.**

TankSpotter ist eine Integration für Home Assistant. Sie führt deinen Tank wie ein Konto: Jede Lieferung ist eine Einzahlung, der Verbrauch die Abbuchung, der Füllstand der Kontostand.

> [!WARNING]
> TankSpotter rechnet, es misst nicht. Es ist **kein Gas- oder Leckwarner** und ersetzt keine vorgeschriebene Anzeige. Bei Gasgeruch: raus und Hilfe rufen.

![Übersicht](docs/bilder/uebersicht.png)

*Alle Bilder zeigen ein erfundenes Haus.*

## Was du brauchst

Einen Tank, seine Größe, einen bekannten Füllstand als Start und eine Quelle für den Verbrauch:

| Tank | Verbrauch aus |
|---|---|
| **Flüssiggas** (Propan) | Gaszähler hinter dem Tank |
| **Heizöl** | abgelesenem Füllstand, Betriebsstunden des Brenners **oder** Ölzähler in Litern |

Zähler gehen von Hand oder als Sensor in Home Assistant. Beim Öltank reicht auch ein Peilstab.

## Was es kann

- **Alles auf einen Blick:** ein Satz und vier farbige Kacheln für Füllstand, Reichweite, Verbrauch und Kosten
- **Füllstand** in Prozent und Litern, mit ehrlicher Genauigkeit
- **Prognose**, wann dein Warnstand erreicht ist. Sie weiß, dass im Januar mehr geheizt wird als im Mai
- **Eicht sich selbst:** TankSpotter rechnet aus deinen Belegen aus, wie viele Liter in einem m³ Gas stecken oder in einer Betriebsstunde durch den Brenner gehen
- **Verbrauch** je Monat, Jahr und Heizperiode, mit Vorjahr und Außentemperatur
- **Kosten** für Gas oder Öl und alles, was sonst zum Heizen gehört, zum Beispiel Gerätemiete und Betriebsstrom
- **Dein Anteil** im Mehrfamilienhaus, geschätzt über deinen Wärmezähler
- **Zwei Warnsensoren:** Füllstand niedrig, und Verbrauch höher, als das Wetter erklärt

| Verbrauch | Kosten |
|---|---|
| ![Verbrauch](docs/bilder/verbrauch.png) | ![Kosten](docs/bilder/kosten.png) |

### Mit Heizöl

![Öltank ohne Zähler](docs/bilder/oel.png)

## Installieren

[![TankSpotter im Marketplace öffnen](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Piiisler&repository=TankSpotter&category=integration)

Oder von Hand: **Einstellungen › Marketplace › Über Link hinzufügen**, `Piiisler/TankSpotter` eintragen, installieren und Home Assistant neu starten. Du brauchst Home Assistant 2026.11 oder neuer.

## Einrichten

**Einstellungen › Geräte & Dienste › Integration hinzufügen › TankSpotter.** Zuerst wählst du Flüssiggas oder Heizöl, dann führt dich ein Assistent durch sechs Schritte:

1. **Tank:** Größe und wann du gewarnt werden möchtest
2. **Verbrauch:** Gaszähler, beim Öl Füllstand, Betriebsstunden oder Ölzähler
3. **Bekannter Füllstand:** zum Beispiel vom letzten Beleg
4. **Wetter:** Außentemperatur und Wetterdienst (empfohlen)
5. **Kosten:** Preis, Jahresverbrauch und weitere Heizkosten (freiwillig)
6. **Dein Anteil:** nur für Häuser mit mehreren Wohnungen (freiwillig)

Danach im Dashboard die Karte **TankSpotter** hinzufügen (`type: custom:tankspotter-card`). Am schönsten sieht sie in voller Breite aus. Ohne die Kacheln geht es auch: `tiles: false`. Alle Angaben änderst du später über **Konfigurieren** an der Integration.

## Im Alltag

- **Lieferung bekommen?** In der Karte auf **Beleg** tippen, Liter und Füllstand danach eintragen. Den Zählerstand findet TankSpotter selbst im Verlauf.
- **Öltank ohne Zähler?** Ab und zu ablesen und auf **Füllstand** tippen. Alle zwei bis vier Wochen reicht. Die Art der Messung lässt sich später nicht wechseln, dafür richtest du den Tank neu ein.
- **Zähler ohne Sensor?** Ab und zu auf **Zählerstand** tippen. Alle ein bis zwei Wochen reicht, dazwischen wird gerechnet.
- **Zähler mit Impulssensor?** Ein Eintrag unter **Zählerstand** gleicht ihn mit dem echten Zählwerk ab.
- **Sensor erst später gekauft?** Unter **Konfigurieren › Gaszähler** umstellen, dein Tankbuch bleibt.
- **Zähler getauscht?** Im Tankbuch auf **Zähler getauscht** tippen.
- **Meldungen:** Dafür liegt eine Vorlage unter `blueprints/automation/tankspotter`.

## Wie genau ist das?

Kurz nach einer Lieferung etwa ± 2 % der Tankgröße, danach langsam weniger. Am meisten hängt am Füllstand auf dem Beleg. Mit Betriebsstunden ist die Rechnung am Anfang grob und wird mit jedem bekannten Füllstand besser. Zwei Lieferungen bis zur gleichen Marke machen die Rechnung deutlich besser.

In einer Simulation mit 600 erfundenen Häusern mit Gastank lag der Füllstand im Mittel rund einen Prozentpunkt neben der Wahrheit. Bei 300 erfundenen Öltanks war es beim Ablesen alle zwei bis vier Wochen genauso, mit Betriebsstunden rund fünf Prozentpunkte. Echte Häuser können stärker abweichen.

## Aktionen für eigene Automationen

`tankspotter.add_delivery`, `tankspotter.set_meter`, `tankspotter.swap_meter` und `tankspotter.get_statistics`

Mehr zum Rechenweg: [So rechnet TankSpotter](docs/rechenweg.md)

## Fehler, Wünsche, Feedback

[**Hier melden**](https://github.com/Piiisler/TankSpotter/issues/new/choose) und aussuchen, was passt. Du brauchst nur ein kostenloses GitHub-Konto. Den Link findest du auch in der Karte im Tankbuch.

Bei Fehlern hilft die Diagnose: **Einstellungen › Geräte & Dienste › TankSpotter › drei Punkte › Diagnose herunterladen**. Namen von Entitäten stehen nicht darin, deine Einstellungen, Zählerstände und Lieferungen schon.

## Datenschutz

TankSpotter rechnet komplett in deinem Home Assistant, ohne Konto und ohne Cloud.

[Änderungen](CHANGELOG.md) · [MIT-Lizenz](LICENSE)
