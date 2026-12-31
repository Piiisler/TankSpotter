# So rechnet TankSpotter

**Füllstand** = Füllstand auf dem letzten Beleg − (Zähler jetzt − Zähler bei der Lieferung) × Liter je m³

**Liter je m³.** Am Anfang steht ein Wert für Propan bei 15 °C und 50 mbar, angepasst an die Höhe deines Hauses (dünnere Luft, weniger Gas je m³). Mit jeder weiteren Lieferung kommt eine Messung dazu: Zwischen zwei Belegen ist bekannt, wie viele Liter fehlten und wie viele m³ der Zähler gezählt hat. Belege, die mehr als 25 % danebenliegen, werden nicht verwendet und in der Karte markiert.

**Heizöl.** Hier zählt, was du hast:

- *Füllstand ablesen:* Verbrauch = vorheriger Füllstand + Lieferungen − neuer Füllstand. Zwischen zwei Ablesungen verteilt TankSpotter den Verbrauch nach dem Wetter. Steigt der Stand ohne Lieferung um mehr als 5 % der Tankgröße, fragt die Karte nach einer vergessenen Lieferung, kleinere Anstiege gelten als Ablesefehler.
- *Betriebsstunden:* Verbrauch = Stunden × Liter je Stunde. Am Anfang steht dein Wert (sonst 2 Liter), jeder bekannte Füllstand verbessert ihn.
- *Ölzähler:* Verbrauch = gezählte Liter, mit Lieferungen abgeglichen.

**Verbrauch pro Tag** = fester Teil (Warmwasser) + Teil je Grad unter 15 °C (Heizung). Beide Teile lernt TankSpotter aus deinen Zählerständen. Solange es wenige sind, hilft die Annahme, dass Warmwasser ein Viertel ausmacht, und auf Wunsch der Jahresverbrauch deiner letzten Abrechnung. So lassen sich auch wenige Zählerstände gerecht auf Tage und Monate verteilen.

**Prognose.** Für die nächsten Tage zählt die Wettervorhersage, danach die übliche Temperatur: aus deinem eigenen Außensensor, sobald er mehrere Jahre kennt, sonst Mittelwerte für Deutschland. Der Zeitraum ergibt sich aus einem 2 °C kälteren und einem 2 °C wärmeren Verlauf und der Genauigkeit des Füllstands.

**Ungewöhnlich hoch** ist der Verbrauch, wenn er an den letzten zwei gemessenen Tagen 30 % (einstellbar) über dem liegt, was bei dieser Temperatur zu erwarten war, und zugleich mindestens 10 kWh am Tag mehr. Bei abgelesenen Füllständen muss der Unterschied außerdem größer sein als der übliche Ablesefehler. Dafür braucht TankSpotter gemessene Außentemperaturen.

**Energie und CO₂.** 7,09 kWh (Brennwert) und 1,52 kg CO₂ je Liter Propan, 10 kWh und 2,68 kg CO₂ je Liter Heizöl. Steht auf deiner Rechnung ein anderer Wert je m³, trag ihn ein.

**Eigener Anteil.** Angelehnt an übliche Heizkostenabrechnungen: 30 % der Heizkosten nach Fläche, 70 % nach gemessener Wärme, Warmwasser nach Fläche. Eine Schätzung, keine Abrechnung.
