# Änderungen

Alle nennenswerten Änderungen an TankSpotter. Die Versionen folgen [Semantic Versioning](https://semver.org/lang/de/), der Aufbau folgt [Keep a Changelog](https://keepachangelog.com/de/1.1.0/).

## [Unveröffentlicht]

## [0.4.0] – 2027-01-01

### Neu
- **Alles auf einen Blick:** Über der Karte stehen jetzt ein Satz wie „Der Gastank ist zu 75 % voll“ und vier farbige Kacheln: Füllstand, Reichweite, Verbrauch und Kosten im Jahr. Ohne Preis zeigt die vierte Kachel die verbrauchten Liter.
- Grün, Gelb und Rot richten sich nach deinem Warnstand. Ist der Verbrauch auffällig, wird seine Kachel rot.
- Ein Tipp auf eine Kachel öffnet den passenden Reiter.
- Wer es lieber wie bisher hat, schreibt `tiles: false` in die Einstellungen der Karte.

## [0.3.0] – 2026-12-31

### Neu
- **Heizöl:** TankSpotter führt jetzt auch Öltanks. Die Einrichtung fragt zuerst, ob Flüssiggas oder Heizöl im Tank ist.
- Drei Wege, den Ölverbrauch zu erfassen: Füllstand ablesen (ganz ohne Zähler), Betriebsstunden des Brenners oder Ölzähler in Litern. Stunden und Liter gehen von Hand oder mit Sensor.
- Bei Betriebsstunden rechnet TankSpotter aus bekannten Füllständen selbst aus, wie viele Liter der Brenner je Stunde braucht.
- Ölpreis je Liter, Füllstände in Litern statt Prozent, Hinweis bei einer vergessenen Lieferung.

### Geändert
- Mit eingetragenem Jahresverbrauch gibt es die Prognose schon am ersten Tag.
- Reicht der Zeitraum der Prognose über den Jahreswechsel, steht das Jahr dabei.

Bestehende Gastanks laufen unverändert weiter.

## [0.2.1] – 2026-12-30

### Geändert
- Anleitung und Formulare zeigen Deutsch zuerst, die englische Anleitung ist verlinkt.

## [0.2.0] – 2026-12-30

### Neu
- Einrichtung mit Assistent in sechs Schritten: Tank, Gaszähler, letzte Lieferung, Wetter, Kosten, eigener Anteil. Passende Zähler, Außensensoren und Wetterdienste werden vorgeschlagen.
- Alles lässt sich später unter **Konfigurieren** ändern, auch Gaspreise und weitere Heizkosten je Jahr.
- Wechsel zwischen Handeingabe und Sensor jederzeit möglich, das Tankbuch läuft weiter.
- Wettervorhersage der nächsten Tage fließt in die Prognose ein. Ohne Außensensor merkt sich TankSpotter die Temperatur vom Wetterdienst.
- Zählertausch: Der alte Stand wird abgeschlossen, der neue Zähler zählt weiter.
- Falsch eingetragene Zählerstände und Preise lassen sich löschen.
- Hinweis, wenn der Zähler drei Tage lang nichts meldet oder eine ausgewählte Entität fehlt.
- Tabelle mit Monaten und Lieferungen speichern (CSV) und Diagnosedaten herunterladen, ohne Namen von Entitäten.
- Fehler, Wünsche und Feedback lassen sich über einfache Formulare melden. Der Link steht in der Karte im Tankbuch.

### Geändert
- Die Warnung „Verbrauch ungewöhnlich hoch“ braucht jetzt echte Außentemperaturen. Ohne sie gab es zu oft falschen Alarm.
- Sensorwerte sind gerundet und das Tankbuch wird seltener geschrieben, das schont Datenbank und Speicherkarte.

### Behoben
- Zeigte ein Sensor nach einem Neustart kurz null, wurde der Zählerstand doppelt gezählt.
- Ein einzelner unsinniger Zählerwert konnte den Tank leer rechnen.
- Zählte ein neuer Sensor von einem anderen Wert aus als das Zählwerk, blieb die Rechnung ohne Hinweis stehen.

## [0.1.0] – 2026-12-30

- Erste Version: Füllstand aus Gaszähler und Lieferbelegen, Selbsteichung, Prognose, Verbrauch, Kosten, eigener Anteil, zwei Warnsensoren und Karte.

[Unveröffentlicht]: https://github.com/Piiisler/TankSpotter/compare/0.4.0...HEAD
[0.4.0]: https://github.com/Piiisler/TankSpotter/releases/tag/0.4.0
[0.3.0]: https://github.com/Piiisler/TankSpotter/releases/tag/0.3.0
[0.2.1]: https://github.com/Piiisler/TankSpotter/releases/tag/0.2.1
[0.2.0]: https://github.com/Piiisler/TankSpotter/releases/tag/0.2.0
[0.1.0]: https://github.com/Piiisler/TankSpotter/commit/bb8dccf
