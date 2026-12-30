<p align="center"><img src="custom_components/tankspotter/brand/icon.png" width="120" alt=""></p>

# TankSpotter

**Deutsch** · [English](README.en.md)

**Weiß, wie voll dein Gastank ist. Ganz ohne Sensor im Tank.**

TankSpotter ist eine Integration für Home Assistant. Sie führt deinen Tank wie ein Konto: Jede Lieferung ist eine Einzahlung, der Gaszähler die Abbuchung, der Füllstand der Kontostand.

> [!WARNING]
> TankSpotter rechnet, es misst nicht. Es ist **kein Gaswarner** und ersetzt keine vorgeschriebene Anzeige. Bei Gasgeruch: raus und Hilfe rufen.

![Übersicht](docs/bilder/uebersicht.png)

*Alle Bilder zeigen ein erfundenes Haus.*

## Was du brauchst

- einen Flüssiggastank (Propan) und seine Größe
- einen Gaszähler dahinter, abgelesen von Hand oder als Sensor in Home Assistant
- einen bekannten Füllstand als Start, zum Beispiel vom letzten Lieferbeleg

## Was es kann

- **Füllstand** in Prozent und Litern, mit ehrlicher Genauigkeit
- **Prognose**, wann dein Warnstand erreicht ist. Sie weiß, dass im Januar mehr geheizt wird als im Mai
- **Eicht sich selbst:** Ab der zweiten Lieferung rechnet TankSpotter aus deinen Belegen aus, wie viele Liter in einem m³ stecken
- **Verbrauch** je Monat, Jahr und Heizperiode, mit Vorjahr und Außentemperatur
- **Kosten** für Gas und alles, was sonst zum Heizen gehört, zum Beispiel Gerätemiete und Betriebsstrom
- **Dein Anteil** im Mehrfamilienhaus, geschätzt über deinen Wärmezähler
- **Zwei Warnsensoren:** Füllstand niedrig, und Verbrauch höher, als das Wetter erklärt

| Verbrauch | Kosten |
|---|---|
| ![Verbrauch](docs/bilder/verbrauch.png) | ![Kosten](docs/bilder/kosten.png) |

## Installieren

[![TankSpotter im Marketplace öffnen](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Piiisler&repository=TankSpotter&category=integration)

Oder von Hand: **Einstellungen › Marketplace › Über Link hinzufügen**, `Piiisler/TankSpotter` eintragen, installieren und Home Assistant neu starten. Du brauchst Home Assistant 2026.11 oder neuer.

## Einrichten

**Einstellungen › Geräte & Dienste › Integration hinzufügen › TankSpotter.** Ein Assistent führt dich durch sechs Schritte:

1. **Tank:** Größe und wann du gewarnt werden möchtest
2. **Gaszähler:** ein Sensor aus der Liste oder Eingabe von Hand
3. **Letzte Lieferung:** Füllstand, Datum und Zählerstand vom Beleg
4. **Wetter:** Außentemperatur und Wetterdienst (empfohlen)
5. **Kosten:** Gaspreis und weitere Heizkosten (freiwillig)
6. **Dein Anteil:** nur für Häuser mit mehreren Wohnungen (freiwillig)

Danach im Dashboard die Karte **TankSpotter** hinzufügen (`type: custom:tankspotter-card`). Alle Angaben änderst du später über **Konfigurieren** an der Integration.

## Im Alltag

- **Lieferung bekommen?** In der Karte auf **Beleg** tippen, Liter und Füllstand danach eintragen. Den Zählerstand findet TankSpotter selbst im Verlauf.
- **Zähler ohne Sensor?** Ab und zu auf **Zählerstand** tippen. Alle ein bis zwei Wochen reicht, dazwischen wird gerechnet.
- **Zähler mit Impulssensor?** Ein Eintrag unter **Zählerstand** gleicht ihn mit dem echten Zählwerk ab.
- **Sensor erst später gekauft?** Unter **Konfigurieren › Gaszähler** umstellen, dein Tankbuch bleibt.
- **Gaszähler getauscht?** Im Tankbuch auf **Zähler getauscht** tippen.
- **Meldungen:** Dafür liegt eine Vorlage unter `blueprints/automation/tankspotter`.

## Wie genau ist das?

Kurz nach einer Lieferung etwa ± 2 % der Tankgröße, danach langsam weniger. Am meisten hängt am Füllstand auf dem Beleg. Zwei Lieferungen bis zur gleichen Marke machen die Rechnung deutlich besser.

In einer Simulation mit 600 erfundenen Häusern lag der Füllstand im Mittel rund einen Prozentpunkt neben der Wahrheit. Echte Häuser können stärker abweichen.

## Aktionen für eigene Automationen

`tankspotter.add_delivery`, `tankspotter.set_meter`, `tankspotter.swap_meter` und `tankspotter.get_statistics`

Mehr zum Rechenweg: [So rechnet TankSpotter](docs/rechenweg.md)

## Fehler, Wünsche, Feedback

[**Hier melden**](https://github.com/Piiisler/TankSpotter/issues/new/choose) und aussuchen, was passt. Du brauchst nur ein kostenloses GitHub-Konto. Den Link findest du auch in der Karte im Tankbuch.

Bei Fehlern hilft die Diagnose: **Einstellungen › Geräte & Dienste › TankSpotter › drei Punkte › Diagnose herunterladen**. Namen von Entitäten stehen nicht darin, deine Einstellungen, Zählerstände und Lieferungen schon.

## Datenschutz

TankSpotter rechnet komplett in deinem Home Assistant, ohne Konto und ohne Cloud.

[Änderungen](CHANGELOG.md) · [MIT-Lizenz](LICENSE)
