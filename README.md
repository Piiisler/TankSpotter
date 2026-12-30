<p align="center"><img src="custom_components/tankspotter/brand/icon.png" width="120" alt=""></p>

# TankSpotter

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

## Einrichten

1. Den Ordner `custom_components/tankspotter` in den gleichnamigen Ordner von Home Assistant kopieren und neu starten.
2. **Einstellungen › Geräte & Dienste › Integration hinzufügen › TankSpotter**
3. Tankgröße, bekannten Füllstand und Zählerstand eintragen.
4. Im Dashboard die Karte **TankSpotter** hinzufügen (`type: custom:tankspotter-card`).

**Tipp:** Trag unter „Genauer rechnen“ einen Außensensor ein. Ohne ihn rechnet TankSpotter mit üblichen Temperaturen für Deutschland.

## Im Alltag

- **Lieferung bekommen?** In der Karte auf **Beleg** tippen, Liter und Füllstand danach eintragen. Den Zählerstand findet TankSpotter selbst im Verlauf.
- **Zähler ohne Sensor?** Ab und zu auf **Zählerstand** tippen. Alle ein bis zwei Wochen reicht, dazwischen wird gerechnet.
- **Zähler mit Impulssensor?** Ein Eintrag unter **Zählerstand** gleicht ihn mit dem echten Zählwerk ab.
- **Meldungen:** Dafür liegt eine Vorlage unter `blueprints/automation/tankspotter`.

## Wie genau ist das?

Kurz nach einer Lieferung etwa ± 2 % der Tankgröße, danach langsam weniger. Am meisten hängt am Füllstand auf dem Beleg. Zwei Lieferungen bis zur gleichen Marke machen die Rechnung deutlich besser.

## Aktionen für eigene Automationen

`tankspotter.add_delivery`, `tankspotter.set_meter` und `tankspotter.get_statistics`

Mehr zum Rechenweg: [So rechnet TankSpotter](docs/rechenweg.md)
