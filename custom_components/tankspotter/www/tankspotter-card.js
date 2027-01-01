/* TankSpotter card: level, consumption, costs and deliveries of one tank.
 * type: custom:tankspotter-card
 * Optional: title, entry_id (only needed with more than one tank), tiles: false (without headline and tiles) */
const TEXT = {
  de: {
    tabs: { now: "Übersicht", use: "Verbrauch", cost: "Kosten", book: "Tankbuch" }, of: (a, b) => `etwa ${a} von ${b} Litern`, setup: "TankSpotter ist noch nicht eingerichtet oder startet gerade.",
    perDay: "Verbrauch", lDay: (n) => `${n} Liter am Tag`, week: "Letzte 7 Tage", reach: (p) => `${p} % erreicht`, between: (a, b) => `zwischen ${a} und ${b}`, reached: "Jetzt", never: "Noch nicht absehbar",
    meter: "Zählerstand", conv: "Umrechnung", lm3: (n) => `${n} Liter je m³`, own: "Aus deinen Belegen berechnet", guess: "Angenommen, wird ab der zweiten Lieferung genauer", low: "Füllstand niedrig", high: (n) => `${n} % mehr Verbrauch, als das Wetter erklärt`, highNote: "TankSpotter ist kein Gaswarner. Bei Gasgeruch sofort raus und Hilfe rufen.",
    topline: (n) => [`${n} ist zu `, " voll"], headNone: (n) => `${n}: Füllstand noch unbekannt`, tank: "Der Gastank", lit: "Liter", litDay: "Liter am Tag", kLevel: "Füllstand", kReach: "Reicht noch", kYear: "Kosten im Jahr", kUse: "Verbrauch im Jahr", inTank: "Im Tank", exact: "Genauigkeit", until: (p) => `Bis ${p} %`, span: "Spanne", to: (a, b) => `${a} bis ${b}`, dayN: (n) => (n === 1 ? "Tag" : "Tage"), expect: "Erwartet", odd: "Auffällig", yes: "Ja, bitte prüfen", no: "Nein", inMonth: (m) => `Im ${m}`, mineShort: "Dein Anteil", nowLow: "Nachfüllen", warnAt: "Warnstand",
    curve: "Füllstand", past: "berechnet", ahead: "Prognose", warn: "Warnstand", enter: "Eintragen", addFill: "Beleg", addMeter: "Zählerstand",
    units: { liters: "Liter", m3: "m³", kwh: "kWh" }, year: "Jahr", before: "Vorjahr", days: "Tage", total: "Gesamt", month: "Pro Monat", none: "Für dieses Jahr gibt es noch keine Werte.", temp: "Verbrauch und Außentemperatur", tempNote: "Jeder Punkt ist ein Tag, die Linie ist das, was TankSpotter erwartet.", noTemp: "Dafür braucht TankSpotter einen Außensensor oder das Wetter und ein paar Tage Geduld. Beides wählst du unter „Einstellungen“ im Tankbuch aus.", dayL: "Liter am Tag", season: "Heizperiode", seasonNote: "Juli bis Juni", co2: "CO₂", part: (n) => `${n} Tage erfasst`,
    gas: "Gas", extra: "Weitere Heizkosten", all: "Zusammen", perKwh: "Alles in allem je kWh", mine: "Dein Anteil (geschätzt)", mineNote: "Ersetzt keine Heizkostenabrechnung", noPrice: "Trag einen Gaspreis ein, dann rechnet TankSpotter die Kosten aus.", editCost: "Preise und Nebenkosten",
    fill: "Lieferung", first: "Bekannter Füllstand", after: (n) => `danach ${n} %`, noFills: "Noch keine Lieferung eingetragen.", est: "Zählerstand berechnet", doubtful: "Passt nicht zum Zähler, bitte prüfen", back: "Zurück", save: "Speichern", cancel: "Abbrechen", del: "Löschen", sure: "Wirklich löschen?", edit: "Bearbeiten",
    f: { time: "Datum und Uhrzeit", liters: "Gelieferte Liter", percent: "Füllstand danach in %", meter: "Zählerstand in m³", meterHint: "Leer lassen, dann rechnet TankSpotter ihn aus dem Verlauf", cost: "Preis der Lieferung", costHint: "Freiwillig, der ganze Betrag", value: "Was zeigt der Zähler?", valueHint: "In m³, gern mit Nachkommastellen", price: "Gaspreis in ct je kWh", since: "Gültig ab", forYear: "Weitere Heizkosten für", hist: "Bisherige Preise", from: (d) => `ab ${d}`, extraNote: "Beträge für das ganze Jahr und das ganze Haus. TankSpotter verteilt sie auf die Tage und rechnet damit weiter, bis du ein neues Jahr einträgst." },
    silent: (n) => `Der Gaszähler meldet seit ${n} Tagen nichts`, silentNote: "Bis dahin rechnet TankSpotter mit dem erwarteten Verbrauch weiter.", readings: "Abgelesene Zählerstände", swap: "Zähler getauscht", settings: "Einstellungen", tell: "Fehler oder Idee melden", csv: "Als Tabelle speichern", swapEnd: "Letzter Stand des alten Zählers", swapStart: "Stand des neuen Zählers", swapHint: "Leer lassen, dann rechnet TankSpotter ihn aus", head: ["Monat", "m³", "Liter", "kWh", "Außentemperatur", "Gas", "Weitere Heizkosten", "Dein Anteil"], headFill: ["Lieferung", "Liter", "Füllstand danach %", "Zählerstand m³", "Preis"],
    kinds: { billing: "Verbrauchsabrechnung", rental: "Gerätemiete", power: "Betriebsstrom", maintenance: "Wartung", other: "Sonstiges" },
    e: { future: "Das liegt in der Zukunft.", meter_order: "Der Zählerstand passt nicht zu den Einträgen davor oder danach.", meter_jump: "So viel kann in dieser Zeit nicht verbraucht worden sein. Vielleicht vertippt?", percent_needed: "Der Füllstand danach fehlt noch.", meter_needed: "Für diesen Zeitpunkt fehlt der Zählerstand.", last_reading: "Dieser Zählerstand wird noch für eine Lieferung gebraucht.", last_fill: "Ein bekannter Füllstand muss bleiben.", unauthorized: "Das dürfen nur Administratoren.", number: "Bitte Zahlen prüfen.", failed: "Das hat nicht geklappt.", no_meter: "Dieser Tank läuft ohne Zähler.", too_much: "So viel passt nicht in den Tank." },
    /* Only what is different with heating oil */
    oil: {
      tank: "Der Öltank", highNote: "TankSpotter ist kein Leckwarner. Riecht es nach Öl oder siehst du Ölspuren, hol bitte einen Fachbetrieb.", gas: "Heizöl", noPrice: "Trag einen Ölpreis ein, dann rechnet TankSpotter die Kosten aus.", after: (n) => `danach ${n} Liter`,
      lm3: (n) => `${n} Liter je Stunde`, guess: "Angenommen. Trag unter „Beleg“ ab und zu ein, wie viel im Tank ist, dann wird es genauer", silent: (n) => `Der Zähler meldet seit ${n} Tagen nichts`,
      f: { percent: "Liter im Tank danach", percentHint: "Freiwillig, macht die Rechnung genauer", price: "Ölpreis in ct je Liter", meter: "Zählerstand", valueHint: "Gern mit Nachkommastellen" },
    },
    level: { addMeter: "Füllstand", last: "Zuletzt abgelesen", levels: "Abgelesene Füllstände", doubtful: "Mehr Öl als vorher. Fehlt davor eine Lieferung?", f: { value: "Wie viele Liter sind im Tank?", valueHint: "Vom Peilstab, Schlauch oder der Skala am Tank" } },
  },
  en: {
    tabs: { now: "Overview", use: "Consumption", cost: "Costs", book: "Book" }, of: (a, b) => `about ${a} of ${b} litres`, setup: "TankSpotter is not set up yet or still starting.",
    perDay: "Consumption", lDay: (n) => `${n} litres per day`, week: "Last 7 days", reach: (p) => `${p} % reached`, between: (a, b) => `between ${a} and ${b}`, reached: "Now", never: "Not foreseeable yet",
    meter: "Meter", conv: "Conversion", lm3: (n) => `${n} litres per m³`, own: "Calculated from your receipts", guess: "Assumed, gets better from the second delivery on", low: "Level low", high: (n) => `${n} % more consumption than the weather explains`, highNote: "TankSpotter is no gas detector. If you smell gas, get out and call for help.",
    topline: (n) => [`${n} is `, " full"], headNone: (n) => `${n}: level not known yet`, tank: "The gas tank", lit: "litres", litDay: "litres per day", kLevel: "Level", kReach: "Lasts for", kYear: "Costs this year", kUse: "Used this year", inTank: "In the tank", exact: "Accuracy", until: (p) => `Down to ${p} %`, span: "Range", to: (a, b) => `${a} to ${b}`, dayN: (n) => (n === 1 ? "day" : "days"), expect: "Expected", odd: "Unusual", yes: "Yes, please check", no: "No", inMonth: (m) => `In ${m}`, mineShort: "Your part", nowLow: "Refill", warnAt: "Warning level",
    curve: "Level", past: "calculated", ahead: "forecast", warn: "warning level", enter: "Enter", addFill: "Receipt", addMeter: "Meter",
    units: { liters: "Litres", m3: "m³", kwh: "kWh" }, year: "Year", before: "Year before", days: "days", total: "Total", month: "Per month", none: "No values for this year yet.", temp: "Consumption and outdoor temperature", tempNote: "Each dot is a day, the line is what TankSpotter expects.", noTemp: "TankSpotter needs an outdoor sensor or the weather for this, and a few days. Choose both under “Settings” in the book.", dayL: "Litres per day", season: "Heating season", seasonNote: "July to June", co2: "CO₂", part: (n) => `${n} days recorded`,
    gas: "Gas", extra: "Other heating costs", all: "Together", perKwh: "All in all per kWh", mine: "Your part (estimated)", mineNote: "Does not replace a heating bill", noPrice: "Enter a gas price and TankSpotter calculates the costs.", editCost: "Prices and other costs",
    fill: "Delivery", first: "Known level", after: (n) => `then ${n} %`, noFills: "No delivery entered yet.", est: "meter calculated", doubtful: "Does not match the meter, please check", back: "Back", save: "Save", cancel: "Cancel", del: "Delete", sure: "Really delete?", edit: "Edit",
    f: { time: "Date and time", liters: "Litres delivered", percent: "Level afterwards in %", meter: "Meter in m³", meterHint: "Leave empty and TankSpotter takes it from the history", cost: "Price of the delivery", costHint: "Optional, the whole amount", value: "What does the meter show?", valueHint: "In m³, decimals are welcome", price: "Gas price in ct per kWh", since: "Valid from", forYear: "Other heating costs for", hist: "Prices so far", from: (d) => `from ${d}`, extraNote: "Amounts for the whole year and the whole house. TankSpotter spreads them over the days and goes on with them until you enter a new year." },
    silent: (n) => `The gas meter has been silent for ${n} days`, silentNote: "Until then TankSpotter goes on with the expected consumption.", readings: "Meter readings", swap: "Meter replaced", settings: "Settings", tell: "Report a bug or idea", csv: "Save as a table", swapEnd: "Last reading of the old meter", swapStart: "Reading of the new meter", swapHint: "Leave empty and TankSpotter calculates it", head: ["Month", "m³", "Litres", "kWh", "Outdoor temperature", "Gas", "Other heating costs", "Your part"], headFill: ["Delivery", "Litres", "Level afterwards %", "Meter m³", "Price"],
    kinds: { billing: "Billing service", rental: "Meter rental", power: "Electricity", maintenance: "Maintenance", other: "Other" },
    e: { future: "That is in the future.", meter_order: "The reading does not fit the entries before or after it.", meter_jump: "That much cannot have been used in this time. Maybe a typo?", percent_needed: "The level afterwards is missing.", meter_needed: "The meter reading for that moment is missing.", last_reading: "This reading is still needed for a delivery.", last_fill: "One known level has to stay.", unauthorized: "Only administrators may do this.", number: "Please check the numbers.", failed: "That did not work.", no_meter: "This tank has no meter.", too_much: "That much does not fit into the tank." },
    oil: {
      tank: "The oil tank", highNote: "TankSpotter is no leak detector. If you smell oil or see traces of it, please call a specialist.", gas: "Heating oil", noPrice: "Enter an oil price and TankSpotter calculates the costs.", after: (n) => `then ${n} litres`,
      lm3: (n) => `${n} litres per hour`, guess: "Assumed. Enter now and then under “Receipt” how much is in the tank and it gets better", silent: (n) => `The meter has been silent for ${n} days`,
      f: { percent: "Litres in the tank afterwards", percentHint: "Optional, makes the calculation more precise", price: "Oil price in ct per litre", meter: "Meter", valueHint: "Decimals are welcome" },
    },
    level: { addMeter: "Level", last: "Last read off", levels: "Levels read off", doubtful: "More oil than before. Is a delivery missing?", f: { value: "How many litres are in the tank?", valueHint: "From the dipstick, the tube or the scale on the tank" } },
  },
};
const BLUE = "#3f8cff", AMBER = "#ffb02e", GREEN = "#30d158", RED = "#ff5d6c", GREY = "#8e8e93", ORANGE = "#ff9f4a", VIOLET = "#bf6bf5";
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

const CSS = `
:host{display:block;container-type:inline-size;--line:var(--divider-color,rgba(127,127,127,.3));--dim:var(--secondary-text-color,#a5a5aa);--fill:rgba(127,127,127,.14)}
*{box-sizing:border-box}ha-card{overflow:hidden;font-size:14px;line-height:1.35}
button,input,select{font:inherit;color:inherit}button{background:none;border:0;padding:0;margin:0;cursor:pointer;text-align:left;-webkit-tap-highlight-color:transparent}
button:focus-visible,input:focus-visible,select:focus-visible{outline:2px solid var(--primary-color,#0091ff);outline-offset:2px}
.kopf{display:flex;align-items:center;gap:12px;padding:14px 16px;border-bottom:1px solid var(--line)}.kopf>ha-icon{color:${BLUE};--mdc-icon-size:26px;flex:none}.kopf .t{flex:1;min-width:0}.kopf b{display:block;font-size:1.05rem}.dim{color:var(--dim);font-size:.86rem}
a.pill{color:inherit;text-decoration:none}.pill{border:1px solid var(--line);border-radius:999px;min-height:36px;padding:0 14px;font-weight:600;font-size:.86rem;white-space:nowrap;display:inline-flex;align-items:center;gap:7px;--mdc-icon-size:18px}.pill.voll{background:var(--primary-color,#0091ff);border-color:transparent;color:#fff}.pill.rot{border-color:${RED};color:${RED}}.pill:disabled{opacity:.5}
.wahl{display:flex;flex-wrap:wrap;gap:8px;padding:14px 16px 0}.wahl .pill[aria-pressed=true]{background:var(--fill);border-color:var(--dim)}
.gross{display:flex;align-items:baseline;gap:10px;padding:16px 16px 0}.gross b{font-size:2.3rem;line-height:1;font-variant-numeric:tabular-nums}
.bar{position:relative;height:12px;border-radius:6px;background:var(--fill);margin:12px 16px 22px}.bar i{position:absolute;inset:0 auto 0 0;border-radius:6px}.bar u{position:absolute;top:-3px;width:2px;height:18px;background:${RED}}.bar small{position:absolute;top:17px;transform:translateX(-50%);color:var(--dim);font-size:.75rem;white-space:nowrap}
.hin{display:flex;gap:10px;margin:14px 16px 0;padding:10px 14px;border-radius:12px;border:1px solid ${RED}88;background:${RED}22;--mdc-icon-size:22px}.hin b{display:block}
.z{display:flex;justify-content:space-between;align-items:center;gap:14px;margin:0 16px;padding:10px 0;border-top:1px solid var(--line)}.z:first-child{border-top:0}.z>div:last-child{text-align:right;font-weight:600;font-variant-numeric:tabular-nums}.z .dim{display:block;font-weight:400}.z.sum b,.z.sum>div:last-child{font-size:1.05rem}
.di{padding:16px 16px 8px}.di>.k{display:flex;justify-content:space-between;align-items:baseline;flex-wrap:wrap;gap:4px 12px;margin-bottom:8px}.di svg{display:block;width:100%;overflow:visible}.di text{fill:var(--dim);font-size:11px}
.leg{display:flex;flex-wrap:wrap;gap:4px 14px;font-size:.8rem;color:var(--dim)}.leg span::before{content:"";display:inline-block;width:14px;height:3px;border-radius:2px;background:var(--c);margin-right:6px;vertical-align:middle}.leg span.q::before{width:9px;height:9px}
.kz{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;padding:14px 16px 0}.kz div{background:var(--fill);border-radius:12px;padding:10px 14px;min-width:0}.kz b{display:block;font-size:1.2rem;font-variant-numeric:tabular-nums;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.kz small{color:var(--dim);font-size:.78rem}
.mon{display:flex;justify-content:center;align-items:center;gap:10px;padding:14px 0 0;font-weight:600}.mon span{min-width:90px;text-align:center}.mon button{width:36px;height:36px;border:1px solid var(--line);border-radius:50%;text-align:center;font-size:1.15rem;line-height:1}.mon button:disabled{opacity:.35;cursor:default}
.leer{padding:26px 18px;text-align:center;color:var(--dim)}.fuss{display:flex;flex-wrap:wrap;gap:10px;padding:14px 16px 16px}.ab{height:12px}
.li button{display:flex;width:100%;justify-content:space-between;gap:12px;align-items:center;text-align:left}.warn{color:${AMBER}}
.fo{padding:4px 16px 16px}.f{display:block;margin-top:14px}.f b{display:block;font-size:.92rem}.f em{display:block;font-style:normal;color:var(--dim);font-size:.82rem}.f input,.f select{width:100%;height:42px;margin-top:6px;padding:0 12px;border-radius:10px;border:1px solid var(--line);background:var(--fill);font-size:16px}.f option{color:#111;background:#fff}
.zwei{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 16px;align-items:end}.fehl{margin-top:14px;padding:10px 14px;border-radius:10px;border:1px solid ${RED};color:${RED}}h4{margin:20px 0 0;font-size:.95rem}
h1{margin:2px 0 16px;font-size:2rem;line-height:1.15;font-weight:700;letter-spacing:-.02em;color:var(--primary-text-color)}h1 span,.ka>b{color:color-mix(in srgb,var(--c) 82%,var(--primary-text-color))}
.kas{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px;margin-bottom:16px}.ka{--c:${GREY};display:flex;flex-direction:column;justify-content:flex-start;min-width:0;padding:16px 18px;border-radius:16px;border:1px solid color-mix(in srgb,var(--c) 50%,transparent);background:linear-gradient(150deg,color-mix(in srgb,var(--c) 23%,transparent),color-mix(in srgb,var(--c) 4%,transparent) 70%),var(--ha-card-background,var(--card-background-color,#1c1c1e));color:var(--primary-text-color);font-size:14px;line-height:1.35}
.ka em{display:flex;align-items:center;gap:8px;font-style:normal;font-size:12px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:var(--dim)}.ka em::before{content:"";width:8px;height:8px;flex:none;border-radius:50%;background:var(--c)}.ka>b{display:block;margin:6px 0 8px;font-size:38px;line-height:1.1;font-weight:800;letter-spacing:-.02em;white-space:nowrap}.ka>b small{font-size:17px}
.ka>span{display:flex;gap:10px;padding:2px 0;color:var(--dim)}.ka>span>i{flex:1;font-style:normal}.ka>span>b{text-align:right;font-weight:700;color:var(--primary-text-color)}.ka>span>b.rot{color:${RED}}
@container (max-width:760px){h1{font-size:1.65rem}.kas{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}.ka{padding:13px 14px}.ka>b{font-size:31px;margin:5px 0 4px}.ka>b small{font-size:15px}.ka>span{font-size:13px;gap:6px}}
@container (max-width:460px){.wahl{gap:6px}.wahl .pill{padding:0 11px;font-size:.82rem}.zwei{grid-template-columns:1fr}.kz{gap:8px}.kz div{padding:9px 10px}.kz b{font-size:1.02rem}.kopf .pill span{display:none}.kopf .pill{padding:0 9px}}`;

/* "2.450" is two thousand in German, "4321.75" and "4321,75" are decimals everywhere */
export function parseNumber(text) {
  let s = String(text ?? "").replace(/[\s'’]/g, "");
  if (!s) return null;
  const comma = s.lastIndexOf(","), dot = s.lastIndexOf(".");
  if (comma >= 0 && dot >= 0) s = comma > dot ? s.replace(/\./g, "").replace(",", ".") : s.replace(/,/g, "");
  else if (/^\d{1,3}([.,]\d{3})+$/.test(s)) s = s.replace(/[.,]/g, "");
  else s = s.replace(",", ".");
  return /^\d+(\.\d*)?$/.test(s) ? Number(s) : NaN;
}

class TankSpotterCard extends HTMLElement {
  static getStubConfig() { return {}; }
  setConfig(config) {
    this._c = config || {}; this._tab = "now"; this._unit = "liters"; this._form = null; this._year = null;
    if (!this.shadowRoot) {
      this.attachShadow({ mode: "open" });
      this.shadowRoot.addEventListener("click", (e) => this._click(e));
      this.shadowRoot.addEventListener("change", (e) => { if (e.target.name === "year") { this._keep(); this._form.year = e.target.value; this._form.values = this._extras(e.target.value); this._draw(); } });
      this.shadowRoot.addEventListener("keydown", (e) => { if (e.key === "Enter" && e.target.tagName === "INPUT") this._save(); });
    }
    this._start();
  }
  set hass(h) { this._h = h; this._start(); }
  connectedCallback() {
    this._size ??= new ResizeObserver(() => { if (Math.abs((this._w || 0) - this.offsetWidth) > 8 && !this._form) this._draw(); });
    this._size.observe(this); this._start();
  }
  disconnectedCallback() { this._size?.disconnect(); this._drop()?.then((off) => off()).catch(() => {}); }
  getCardSize() { return 9; }
  getGridOptions() { return { columns: 12, min_columns: 6, rows: "auto" }; }

  /* The connection came back: subscribe afresh, TankSpotter may still be starting */
  _ready = () => { this._drop(); this._start(); };
  _drop() { clearTimeout(this._again); this._link?.removeEventListener?.("ready", this._ready); this._link = null; const s = this._sub; this._sub = null; return s; }
  _start() {
    if (this._sub || !this._h || !this._c || !this.isConnected) return;
    const msg = { type: "tankspotter/subscribe", ...(this._c.entry_id && { entry_id: this._c.entry_id }) };
    const sub = (this._sub = this._h.connection.subscribeMessage((d) => { if (this._sub === sub) { this._d = d; if (!this._form) this._draw(); } }, msg, { resubscribe: false }));
    this._link = this._h.connection; this._link.addEventListener?.("ready", this._ready);
    sub.catch(() => {
      if (this._sub !== sub) return;
      this._drop(); if (!this._d) this._html(`<div class="leer">${this._t.setup}</div>`);
      this._again = setTimeout(() => this._start(), 10000);
    });
  }

  get _lang() { return this._h?.locale?.language || this._h?.language || "en"; }
  get _oil() { return this._d?.fuel === "oil"; }
  get _level() { return this._d?.count === "level"; }
  /* What the meter counts, null without a meter */
  get _mu() { return { m3: "m³", liters: this._t.units.liters, hours: "h" }[this._d.count]; }
  get _t() {
    const t = TEXT[this._lang.slice(0, 2)] || TEXT.en, key = `${this._lang}${this._d?.fuel}${this._d?.count}`;
    if (!this._oil) return t;
    if (this._tk !== key) { this._tk = key; const more = this._level ? t.level : {}; this._tt = { ...t, ...t.oil, ...more, f: { ...t.f, ...t.oil.f, ...more.f } }; }
    return this._tt;
  }
  /* Levels are percent in the book. Owners of an oil tank think in litres. */
  _lv(percent) { return percent == null || !this._oil ? percent : (percent / 100) * this._d.capacity; }
  get _zone() { return this._h?.config?.time_zone; }
  _n(v, n = 0) { return v == null ? "–" : Number(v).toLocaleString(this._lang, { minimumFractionDigits: n, maximumFractionDigits: n }); }
  _money(v, n = 2) { return v == null ? "–" : Number(v).toLocaleString(this._lang, { style: "currency", currency: this._d.currency || "EUR", minimumFractionDigits: n, maximumFractionDigits: n }); }
  _date(v, o = { day: "2-digit", month: "2-digit", year: "numeric" }) { return typeof v === "string" ? new Date(`${v}T12:00:00Z`).toLocaleDateString(this._lang, { ...o, timeZone: "UTC" }) : new Date(v * 1000).toLocaleDateString(this._lang, { ...o, timeZone: this._zone }); }
  _mon(i) { return new Date(Date.UTC(2030, i, 15)).toLocaleDateString(this._lang, { month: "narrow", timeZone: "UTC" }); }
  _local(ts) { return new Date(ts * 1000).toLocaleString("sv-SE", { timeZone: this._zone }).slice(0, 16).replace(" ", "T"); }

  _html(body) {
    const d = this._d, t = this._t;
    const sub = d?.liters != null ? t.of(this._n(d.liters), this._n(d.capacity)) : "";
    this.shadowRoot.innerHTML = `<style>${CSS}</style>${d && !this._form && this._c.tiles !== false ? this._top() : ""}<ha-card><div class="kopf"><ha-icon icon="${this._oil ? "mdi:barrel" : "mdi:propane-tank"}"></ha-icon><div class="t"><b>${esc(this._c.title || d?.name || "TankSpotter")}</b><span class="dim">${sub}</span></div>${d && !this._form ? `<button class="pill" data-do="meter" aria-label="${t.addMeter}"><ha-icon icon="${this._level ? "mdi:waves-arrow-up" : "mdi:counter"}"></ha-icon><span>${t.addMeter}</span></button><button class="pill" data-do="fill" aria-label="${t.addFill}"><ha-icon icon="mdi:receipt-text-plus-outline"></ha-icon><span>${t.addFill}</span></button>` : ""}</div>${body}</ha-card>`;
  }
  _draw() {
    if (!this._d) return;
    this._w = this.offsetWidth;
    if (this._form) return this._html(this[`_form_${this._form.kind}`]());
    const t = this._t;
    this._html(`<div class="wahl">${Object.entries(t.tabs).map(([k, v]) => `<button class="pill" data-do="tab" data-v="${k}" aria-pressed="${this._tab === k}">${v}</button>`).join("")}</div>${this[`_tab_${this._tab}`]()}`);
  }
  _row(a, b, sub, right, cls = "") { return `<div class="z ${cls}"><div>${cls === "sum" ? `<b>${a}</b>` : a}${sub ? `<span class="dim">${sub}</span>` : ""}</div><div>${b}${right ? `<span class="dim">${right}</span>` : ""}</div></div>`; }

  /* --- headline and tiles --- */
  _top() {
    const d = this._d, t = this._t, p = d.percent, r = d.reach, low = p != null && p <= d.warn, name = this._c.title ? esc(this._c.title) : t.tank;
    const color = p == null ? GREY : low ? RED : p <= d.warn + 10 ? AMBER : GREEN, short = { day: "2-digit", month: "2-digit" }, L = t.lit;
    const head = p == null ? t.headNone(name) : t.topline(name).join(`<span style="--c:${color}">${this._n(p)} %</span>`);
    const tile = (tab, c, label, value, unit, rows) => `<button class="ka" data-do="tab" data-v="${tab}" style="--c:${c}"><em>${label}</em><b>${value}${unit ? ` <small>${unit}</small>` : ""}</b>${rows.filter(Boolean).map(([a, b, bad]) => `<span><i>${a}</i><b${bad ? ' class="rot"' : ""}>${b}</b></span>`).join("")}</button>`;
    const today = this._local(Date.now() / 1000).slice(0, 10), days = r.likely ? Math.max(0, Math.round((Date.parse(r.likely) - Date.parse(today)) / 864e5)) : null, far = (v) => this._date(v, v.slice(0, 4) === today.slice(0, 4) || days < 300 ? short : { ...short, year: "2-digit" });
    const u = d.unusual;
    /* The running year and month, whatever year is chosen below */
    const y = today.slice(0, 4), keys = this._keys(y), money = d.price != null, m = d.months[today.slice(0, 7)], month = this._date(today, { month: "long" }), own = this._sum(keys, "own_cost"), all = this._sum(keys, money ? "cost" : "liters");
    return `<h1>${head}</h1><div class="kas">${tile("now", color, t.kLevel, p == null ? "–" : this._n(p), p == null ? "" : "%", [[t.inTank, d.liters == null ? "–" : `${this._n(d.liters)} ${L}`], p != null && [t.exact, `± ${this._n(Math.max(1, d.spread || 0))} %`]])}${tile("now", low ? RED : days != null && days < 21 ? AMBER : BLUE, t.kReach, low ? t.nowLow : days == null ? "–" : this._n(days), low || days == null ? "" : t.dayN(days), low ? [[t.warnAt, `${this._n(d.warn)} %`]] : [[t.until(this._n(d.warn)), r.likely ? far(r.likely) : t.never], r.early && r.late && r.early !== r.late && [t.span, t.to(far(r.early), far(r.late))]])}${tile("use", u?.high ? RED : ORANGE, t.perDay, d.per_day == null ? "–" : this._n(d.per_day), d.per_day == null ? "" : t.litDay, [u && [t.expect, `${this._n(u.expected * d.factor)} ${L}`], u && [t.odd, u.high ? t.yes : t.no, u.high]])}${tile(money ? "cost" : "use", VIOLET, money ? t.kYear : t.kUse, all == null ? "–" : this._n(all), all == null ? "" : money ? this._sign : L, [m && [t.inMonth(month), money ? this._money(m.cost, 0) : `${this._n(m.liters)} ${L}`], money && own != null && [t.mineShort, `≈ ${this._money(own, 0)}`]])}</div>`;
  }
  get _sign() { return (0).toLocaleString(this._lang, { style: "currency", currency: this._d.currency || "EUR", maximumFractionDigits: 0 }).replace(/[\d\s\u00a0]/g, ""); }

  /* --- overview --- */
  _tab_now() {
    const d = this._d, t = this._t, r = d.reach, p = d.percent, low = p != null && p <= d.warn;
    const color = low ? RED : p <= d.warn + 10 ? AMBER : GREEN;
    let h = "";
    if (d.unusual?.high) h += `<div class="hin"><ha-icon icon="mdi:fire-alert"></ha-icon><div><b>${t.high(this._n(d.unusual.percent))}</b><span class="dim">${t.highNote}</span></div></div>`;
    if (d.silent) h += `<div class="hin"><ha-icon icon="mdi:counter"></ha-icon><div><b>${t.silent(d.silent)}</b><span class="dim">${t.silentNote}</span></div></div>`;
    if (low) h += `<div class="hin"><ha-icon icon="mdi:tanker-truck"></ha-icon><div><b>${t.low}</b></div></div>`;
    h += `<div class="gross"><b>${this._n(p)} %</b><span class="dim">± ${this._n(Math.max(1, d.spread || 0))}</span></div><div class="bar"><i style="width:${Math.min(100, p || 0)}%;background:${color}"></i><u style="left:${d.warn}%"></u><small style="left:${d.warn}%">${this._n(d.warn)} %</small></div>`;
    const span = r.early && r.late && r.early !== r.late ? t.between(...[r.early, r.late].map((v) => this._date(v, { day: "2-digit", month: "2-digit", ...(r.early.slice(0, 4) !== r.late.slice(0, 4) && { year: "2-digit" }) }))) : "";
    h += `<div>${this._row(t.reach(this._n(d.warn)), low ? t.reached : r.likely ? this._date(r.likely) : t.never, low ? "" : span)}${this._row(t.perDay, d.per_day == null ? "–" : t.lDay(this._n(d.per_day)), t.week)}${this._level ? this._last() : d.meter ? this._row(t.meter, `${this._n(d.meter[1], this._oil ? 0 : 2)} ${this._mu}`, this._date(d.meter[0])) : ""}${["level", "liters"].includes(d.count) ? "" : this._row(t.conv, t.lm3(this._n(d.factor, 2)), d.calibrated ? t.own : t.guess)}</div>`;
    return h + this._curve() + `<div class="ab"></div>`;
  }
  _last() { const f = this._d.fills.find((x) => x.percent != null); return f ? this._row(this._t.last, `${this._n(this._lv(f.percent))} ${this._t.units.liters}`, this._date(f.ts)) : ""; }
  _curve() {
    const d = this._d, t = this._t, all = [...d.curve, ...d.path];
    if (all.length < 3) return "";
    const W = Math.max(260, (this._w || 500) - 34), H = 170, L = 30, B = 18, a = all[0][0], z = all[all.length - 1][0];
    const x = (v) => L + ((v - a) / (z - a || 1)) * (W - L), y = (v) => 6 + (1 - v / 100) * (H - B - 6);
    const line = (pts) => pts.map((p, i) => `${i ? "L" : "M"}${x(p[0]).toFixed(1)} ${y(p[1]).toFixed(1)}`).join("");
    const past = line(d.curve), last = d.curve[d.curve.length - 1];
    let grid = "";
    for (const v of [0, 50, 100]) grid += `<path d="M${L} ${y(v)}H${W}" stroke="var(--line)"/><text x="${L - 6}" y="${y(v) + 4}" text-anchor="end">${v}</text>`;
    const n = W < 420 ? 3 : 5;
    for (let i = 0; i < n; i++) { const v = a + ((z - a) * i) / (n - 1); grid += `<text x="${x(v)}" y="${H - 2}" text-anchor="${i === 0 ? "start" : i === n - 1 ? "end" : "middle"}">${this._date(v, z - a > 3e7 ? { month: "short", year: "2-digit" } : { day: "numeric", month: "short" })}</text>`; }
    return `<div class="di"><div class="k"><b>${t.curve} in %</b><div class="leg"><span style="--c:${BLUE}">${t.past}</span><span style="--c:${AMBER}">${t.ahead}</span><span style="--c:${RED}">${t.warn}</span></div></div><svg viewBox="0 0 ${W} ${H}" height="${H}" role="img" aria-label="${t.curve}">${grid}<path d="${past}L${x(last[0])} ${y(0)}L${x(a)} ${y(0)}Z" fill="${BLUE}" opacity=".16"/><path d="${past}" fill="none" stroke="${BLUE}" stroke-width="2.5" stroke-linejoin="round"/>${d.path.length ? `<path d="${line([last, ...d.path])}" fill="none" stroke="${AMBER}" stroke-width="2.5" stroke-dasharray="6 5"/>` : ""}<path d="M${L} ${y(d.warn)}H${W}" stroke="${RED}" stroke-dasharray="3 4"/></svg></div>`;
  }

  /* --- consumption --- */
  _years() { return [...new Set(Object.keys(this._d.months).map((k) => +k.slice(0, 4)))].sort(); }
  _pick() { const y = this._years(); if (!y.includes(this._year)) this._year = y[y.length - 1]; return this._year; }
  _sum(keys, k) { let s = null; for (const m of keys) { const v = this._d.months[m]?.[k]; if (v != null) s = (s || 0) + v; } return s; }
  _keys(y) { return Array.from({ length: 12 }, (_, i) => `${y}-${String(i + 1).padStart(2, "0")}`); }
  _switch() { const y = this._pick(), all = this._years(); return `<div class="mon"><button data-do="year" data-v="-1" aria-label="${y - 1}" ${all.includes(y - 1) ? "" : "disabled"}>‹</button><span>${y ?? ""}</span><button data-do="year" data-v="1" aria-label="${y + 1}" ${all.includes(y + 1) ? "" : "disabled"}>›</button></div>`; }
  /* Bars per month: parts are stacked, the year before stands beside them */
  _bars(y, parts, before, unit) {
    const W = Math.max(260, (this._w || 500) - 34), H = 150, B = 18, T = 14, m = this._d.months, keys = this._keys(y);
    const own = keys.map((k) => parts.map(([p]) => m[k]?.[p] || 0)), old = before ? this._keys(y - 1).map((k) => m[k]?.[before] || 0) : [];
    const top = Math.max(1e-9, ...own.map((v) => v.reduce((a, b) => a + b, 0)), ...old), slot = W / 12, some = old.some((v) => v > 0), bw = Math.min(26, slot * (some ? 0.36 : 0.62));
    let s = `<path d="M0 ${H - B}H${W}" stroke="var(--line)"/><text x="0" y="10">${unit(top)}</text>`;
    keys.forEach((k, i) => {
      const c = slot * (i + 0.5); let y0 = H - B;
      if (some && old[i]) { const h = (old[i] / top) * (H - B - T); s += `<rect x="${c - bw - 1}" y="${y0 - h}" width="${bw}" height="${h}" rx="3" fill="${GREY}" opacity=".55"><title>${unit(old[i])}</title></rect>`; }
      own[i].forEach((v, j) => { const h = (v / top) * (H - B - T); if (h > 0) { y0 -= h; s += `<rect x="${some ? c + 1 : c - bw / 2}" y="${y0}" width="${bw}" height="${Math.max(1, h)}" rx="3" fill="${parts[j][1]}"><title>${unit(v)}</title></rect>`; } });
      s += `<text x="${c}" y="${H - 3}" text-anchor="middle">${this._mon(i)}</text>`;
    });
    return [`<svg viewBox="0 0 ${W} ${H}" height="${H}" role="img" aria-label="${this._t.month}">${s}</svg>`, some];
  }
  _tab_use() {
    const t = this._t, d = this._d, y = this._pick();
    if (!y) return `<div class="leer">${t.none}</div>`;
    const units = { ...t.units }; if (d.count === "hours") units.m3 = "h"; else if (this._oil) delete units.m3;
    const u = units[this._unit] ? this._unit : "liters", name = units[u], keys = this._keys(y), fmt = (v) => `${this._n(v)} ${name}`;
    const [svg, some] = this._bars(y, [[u, BLUE]], u, fmt);
    const seasons = {};
    for (const k of Object.keys(d.months)) { const yy = +k.slice(0, 4), s = +k.slice(5) >= 7 ? yy : yy - 1; (seasons[s] ||= []).push(k); }
    const rows = Object.entries(seasons).reverse().slice(0, 4).map(([s, ks]) => this._row(`${s}/${String(+s + 1).slice(2)}`, fmt(this._sum(ks, u)), t.part(this._n(this._sum(ks, "days"))))).join("");
    return `${this._switch()}<div class="kz"><div><small>${name}</small><b>${this._n(this._sum(keys, u))}</b></div><div><small>${t.before}</small><b>${this._n(this._sum(this._keys(y - 1), u))}</b>${(this._sum(this._keys(y - 1), "days") ?? 365) < 360 ? `<small>${this._n(this._sum(this._keys(y - 1), "days"))} ${t.days}</small>` : ""}</div><div><small>${t.co2}</small><b>${this._n(this._sum(keys, "co2"))} kg</b></div></div>
<div class="wahl">${Object.entries(units).map(([k, v]) => `<button class="pill" data-do="unit" data-v="${k}" aria-pressed="${u === k}">${v}</button>`).join("")}</div>
<div class="di"><div class="k"><b>${t.month}</b><div class="leg"><span class="q" style="--c:${BLUE}">${y}</span>${some ? `<span class="q" style="--c:${GREY}">${y - 1}</span>` : ""}</div></div>${svg}</div>${this._cloud()}
<div class="di" style="padding-bottom:0"><div class="k"><b>${t.season}</b><span class="dim">${t.seasonNote}</span></div></div><div>${rows}</div><div class="ab"></div>`;
  }
  _cloud() {
    const t = this._t, d = this._d, pts = d.days.filter((p) => p[2] !== false && p[3] > 0.99);
    const head = `<div class="di"><div class="k"><b>${t.temp}</b></div>`;
    if (pts.length < 2 || !d.model) return `${head}<div class="dim">${t.noTemp}</div></div>`;
    const W = Math.max(260, (this._w || 500) - 34), H = 180, L = 30, B = 32, f = (c) => d.model[0] + d.model[1] * Math.max(0, 15 - c);
    const lo = Math.floor(Math.min(0, ...pts.map((p) => p[2])) / 5) * 5, hi = Math.max(20, Math.ceil(Math.max(...pts.map((p) => p[2])) / 5) * 5), top = Math.max(f(lo), ...pts.map((p) => p[1])) * 1.05;
    const x = (v) => L + ((v - lo) / (hi - lo)) * (W - L - 8), y = (v) => 6 + (1 - v / top) * (H - B - 6);
    let s = "";
    for (let c = lo; c <= hi; c += 5) s += `<text x="${x(c)}" y="${H - B + 15}" text-anchor="middle">${c}°</text>`;
    for (const v of [0, top / 2, top]) s += `<path d="M${L} ${y(v)}H${W}" stroke="var(--line)"/><text x="${L - 6}" y="${y(v) + 4}" text-anchor="end">${this._n(v)}</text>`;
    s += `<path d="M${x(lo)} ${y(f(lo))}L${x(15)} ${y(f(15))}L${x(hi)} ${y(f(hi))}" fill="none" stroke="${AMBER}" stroke-width="2.5"/>`;
    s += pts.map((p) => `<circle cx="${x(p[2]).toFixed(1)}" cy="${y(p[1]).toFixed(1)}" r="4" fill="${BLUE}" opacity=".75"><title>${this._date(p[0])}: ${this._n(p[2], 1)} °C, ${this._n(p[1])} l</title></circle>`).join("");
    return `${head}<svg viewBox="0 0 ${W} ${H}" height="${H}" role="img" aria-label="${t.temp}">${s}</svg><div class="dim">${t.dayL}. ${t.tempNote}</div></div>`;
  }

  /* --- costs --- */
  _tab_cost() {
    const t = this._t, d = this._d, y = this._pick(), foot = `<div class="fuss"><button class="pill" data-do="costs"><ha-icon icon="mdi:cash-edit"></ha-icon>${t.editCost}</button></div>`;
    if (d.price == null || !y) return `<div class="leer">${t.noPrice}</div>${foot}`;
    const keys = this._keys(y), gas = this._sum(keys, "gas"), extra = this._sum(keys, "extra"), all = this._sum(keys, "cost"), kwh = this._sum(keys, "kwh"), own = this._sum(keys, "own_cost");
    const [svg] = this._bars(y, [["gas", BLUE], ["extra", AMBER]], null, (v) => this._money(v, 0));
    return `${this._switch()}<div class="di"><div class="k"><b>${t.month}</b><div class="leg"><span class="q" style="--c:${BLUE}">${t.gas}</span><span class="q" style="--c:${AMBER}">${t.extra}</span></div></div>${svg}</div>
<div>${this._row(t.gas, this._money(gas), `${this._n(kwh)} kWh`)}${this._row(t.extra, this._money(extra))}${this._row(t.all, this._money(all), "", "", "sum")}${kwh ? this._row(t.perKwh, `${this._n((all / kwh) * 100, 1)} ct`) : ""}${own != null ? this._row(t.mine, this._money(own), t.mineNote) : ""}</div>${foot}`;
  }

  /* --- book --- */
  _tab_book() {
    const t = this._t, d = this._d;
    const line = (f) => `<div class="z li"><button data-do="fill" data-v="${esc(f.id)}"><span>${f.liters ? `${this._n(f.liters)} ${t.units.liters}` : this._oil ? `${this._n(this._lv(f.percent))} ${t.units.liters}` : t.first}<span class="dim">${this._date(f.ts)}${f.percent != null ? `, ${f.liters ? t.after(this._n(this._lv(f.percent))) : `${this._oil && !this._level ? `${t.first}, ` : ""}${this._n(f.percent)} %`}` : ""}</span>${f.doubtful ? `<span class="dim warn">${t.doubtful}</span>` : ""}</span><span style="text-align:right;font-weight:600">${f.cost != null ? this._money(f.cost) : ""}${this._level ? "" : `<span class="dim">${this._n(f.meter, this._oil ? 0 : 2)} ${this._mu}${f.read ? "" : `<br>${t.est}`}</span>`}</span></button></div>`;
    /* Levels that were read off would bury the deliveries */
    const read = this._level ? d.fills.filter((f) => !f.liters) : [], rows = d.fills.filter((f) => !read.includes(f)).map(line).join("");
    const n = this._all ? 60 : 5, reads = d.readings.slice(0, n).map(([ts, v]) => `<div class="z"><div>${this._n(v, this._oil ? 1 : 2)} ${this._mu}<span class="dim">${this._date(ts)}</span></div><button class="pill ${this._gone === ts ? "rot" : ""}" data-do="unread" data-v="${ts}">${this._gone === ts ? t.sure : t.del}</button></div>`).join("");
    return `<div class="ab"></div><div>${rows || `<div class="leer">${t.noFills}</div>`}</div>${read.length ? `<div class="di" style="padding-bottom:0"><div class="k"><b>${t.levels}</b>${read.length > 5 ? `<button class="pill" data-do="all">${this._all ? "–" : "+"}</button>` : ""}</div></div><div>${(this._all ? read : read.slice(0, 5)).map(line).join("")}</div>` : ""}${this._oops ? `<div class="fehl" style="margin:14px 16px 0" role="alert">${esc(this._oops)}</div>` : ""}${reads ? `<div class="di" style="padding-bottom:0"><div class="k"><b>${t.readings}</b>${d.readings.length > 5 ? `<button class="pill" data-do="all">${this._all ? "–" : "+"}</button>` : ""}</div></div><div>${reads}</div>` : ""}
<div class="fuss">${this._level ? "" : `<button class="pill" data-do="swap">${t.swap}</button>`}<button class="pill" data-do="csv">${t.csv}</button><button class="pill" data-do="settings">${t.settings}</button><a class="pill" href="https://github.com/Piiisler/TankSpotter/issues/new/choose" target="_blank" rel="noreferrer">${t.tell}</a></div>`;
  }

  /* --- forms --- */
  _in(name, label, value, hint, type = "text") { return `<label class="f"><b>${label}</b>${hint ? `<em>${hint}</em>` : ""}<input name="${name}" type="${type}" ${type === "text" ? 'inputmode="decimal" autocomplete="off"' : ""} value="${esc(value ?? "")}"></label>`; }
  _val(v) { return v == null ? "" : Number(v).toLocaleString(this._lang, { useGrouping: false, maximumFractionDigits: 3 }); }
  _end(del) { const t = this._t, f = this._form; return `${f.error ? `<div class="fehl" role="alert">${esc(f.error)}</div>` : ""}<div class="fuss" style="padding:18px 0 0"><button class="pill voll" data-do="save" ${f.busy ? "disabled" : ""}>${t.save}</button><button class="pill" data-do="cancel">${t.cancel}</button>${del ? `<button class="pill rot" data-do="del">${f.sure ? t.sure : t.del}</button>` : ""}</div></div>`; }
  _form_fill() { const t = this._t.f, v = this._form.values; return `<div class="fo"><h4>${this._t.fill}</h4>${this._in("time", t.time, v.time, "", "datetime-local")}<div class="zwei">${this._in("liters", t.liters, v.liters)}${this._in("percent", t.percent, v.percent, t.percentHint)}${this._level ? "" : this._in("meter", t.meter, v.meter, t.meterHint)}${this._in("cost", t.cost, v.cost, t.costHint)}</div>${this._end(this._form.id)}`; }
  _form_meter() { const t = this._t.f, v = this._form.values; return `<div class="fo"><h4>${this._t.addMeter}</h4>${this._in("value", t.value, v.value, t.valueHint)}${this._in("time", t.time, v.time, "", "datetime-local")}${this._end()}`; }
  _form_swap() { const t = this._t, v = this._form.values; return `<div class="fo"><h4>${t.swap}</h4>${this._in("end", t.swapEnd, v.end, t.swapHint)}${this._in("start", t.swapStart, v.start)}${this._end()}`; }
  _extras(year) { return Object.fromEntries(Object.keys(this._t.kinds).map((k) => [k, this._val(this._d.extras[year]?.[k])])); }
  _form_costs() {
    const t = this._t, f = this._form, now = +this._local(Date.now() / 1000).slice(0, 4), v = f.values;
    const years = [...new Set([now + 1, now, now - 1, now - 2, ...Object.keys(this._d.extras).map(Number)])].sort((a, b) => b - a);
    const hist = Object.entries(this._d.prices).reverse().map(([k, p]) => `<button class="pill" data-do="unprice" data-v="${k}" aria-label="${t.del}">${this._n(p * 100, 2)} ct ${t.f.from(this._date(k))} ×</button>`).join(" ");
    return `<div class="fo"><h4>${t.editCost}</h4><div class="zwei">${this._in("price", t.f.price, f.price)}${this._in("since", t.f.since, f.since, "", "date")}</div>${hist ? `<div class="wahl" style="padding:10px 0 0;align-items:center"><span class="dim">${t.f.hist}</span>${hist}</div>` : ""}<label class="f"><b>${t.f.forYear}</b><select name="year">${years.map((y) => `<option ${String(y) === f.year ? "selected" : ""}>${y}</option>`).join("")}</select></label><div class="zwei">${Object.entries(t.kinds).map(([k, n]) => this._in(k, n, v[k])).join("")}</div><div class="dim" style="margin-top:10px">${t.f.extraNote}</div>${this._end()}`;
  }
  _fields() { return Object.fromEntries([...this.shadowRoot.querySelectorAll("input,select")].map((i) => [i.name, i.value])); }
  _keep() { const f = this._form, v = this._fields(); if (f.kind === "costs") Object.assign(f, { price: v.price, since: v.since }); f.values = { ...f.values, ...v }; }

  _click(e) {
    const b = e.composedPath().find((n) => n.dataset?.do); if (!b || b.disabled) return;
    const v = b.dataset.v, now = Date.now() / 1000;
    const act = {
      tab: () => { this._tab = v; }, unit: () => { this._unit = v; }, year: () => { this._year += +v; },
      meter: () => { this._form = { kind: "meter", values: { time: this._local(now) } }; },
      fill: () => {
        const f = this._d.fills.find((x) => x.id === v);
        this._form = { kind: "fill", id: f?.id, values: f ? { time: this._local(f.ts), liters: this._val(f.liters), percent: this._val(this._oil ? Math.round(this._lv(f.percent) * 10) / 10 : f.percent), meter: f.read ? this._val(f.meter) : "", cost: this._val(f.cost) } : { time: this._local(now) } };
      },
      costs: () => { const year = this._local(now).slice(0, 4), last = Object.entries(this._d.prices).pop(); this._form = { kind: "costs", year, price: last ? this._val(last[1] * 100) : "", since: last ? last[0] : `${year}-01-01`, values: this._extras(year) }; },
      swap: () => { this._form = { kind: "swap", values: { end: "", start: "0" } }; },
      all: () => { this._all = !this._all; },
      unread: () => { if (this._gone !== +v) { this._gone = +v; return; } this._gone = null; return this._quiet("unread", { ts: +v }); },
      unprice: () => { this._keep(); const { [v]: _, ...prices } = this._d.prices; this._d.prices = prices; },
      csv: () => this._csv(),
      settings: () => { history.pushState(null, "", "/config/integrations/integration/tankspotter"); window.dispatchEvent(new CustomEvent("location-changed")); },
      cancel: () => { this._form = null; },
      save: () => this._save(),
      del: () => { this._keep(); if (this._form.sure) return this._send("delete", { fill_id: this._form.id }); this._form.sure = true; },
    }[b.dataset.do];
    if (b.dataset.do === "tab") { this._gone = null; this._oops = null; }
    if (act && !(act() instanceof Promise)) this._draw();
  }
  async _save() {
    const f = this._form; if (!f || f.busy) return;
    this._keep(); const v = f.kind === "costs" ? { ...f.values, price: f.price, since: f.since } : f.values, out = {};
    for (const k of f.kind === "fill" ? ["liters", "percent", "meter", "cost"] : f.kind === "meter" ? ["value"] : f.kind === "swap" ? ["end", "start"] : ["price", ...Object.keys(this._t.kinds)]) {
      const n = parseNumber(v[k]);
      if (Number.isNaN(n) || ((k === "value" || k === "start") && n == null) || (k === "percent" && !this._oil && n > 100)) { f.error = this._t.e.number; return this._draw(); }
      if (n != null) out[k] = n;
    }
    if (f.kind === "costs") {
      const { price, ...extra } = out, prices = { ...this._d.prices }, extras = { ...this._d.extras, [f.year]: extra };
      if (price != null && f.since) prices[f.since] = price / 100;
      return this._send("costs", { prices, extras });
    }
    if (f.kind === "swap") return this._send("swap", out);
    if (!v.time) { f.error = this._t.e.number; return this._draw(); }
    if (f.kind === "fill" && !out.liters) delete out.liters;
    let kind = f.kind;
    if (this._oil && kind === "fill" && out.percent != null) out.percent = this._share(out.percent);
    if (this._level && kind === "meter") {
      /* A level is a line in the book like a delivery, only without litres */
      out.percent = this._share(out.value); delete out.value; kind = "fill";
    }
    if (out.percent > 100) { f.error = this._t.e.too_much; return this._draw(); }
    /* An unchanged "now" stays now, so that seconds do not matter */
    return this._send(kind, { ...out, ...(kind === "meter" && v.time === this._local(Date.now() / 1000) ? {} : { time: `${v.time}:00` }), ...(f.id && { fill_id: f.id }) });
  }
  _share(liters) { return (liters / this._d.capacity) * 100; }
  async _quiet(type, data) {
    this._oops = null;
    try { await this._h.callWS({ type: `tankspotter/${type}`, entry_id: this._d.entry_id, ...data }); }
    catch (err) { this._oops = this._t.e[err?.code] || this._t.e.failed; }
    this._draw();
  }
  _csv() {
    const d = this._d, t = this._t, n = (v, k = 2) => (v == null || v === false ? "" : Number(v).toLocaleString(this._lang, { useGrouping: false, maximumFractionDigits: k })), sep = n(1.5).includes(",") ? ";" : ",";
    /* The column of the meter only where there is one of its own */
    const own = d.count === "m3" || d.count === "hours", cut = (row, i, keep) => (keep ? row : row.filter((_, j) => j !== i));
    const head = t.head.map((h, i) => (i === 1 ? this._mu : i === 5 ? t.gas : h)), headFill = t.headFill.map((h) => h.replace("m³", this._mu));
    const rows = [cut(head, 1, own), ...Object.entries(d.months).map(([k, m]) => cut([k, n(m.m3), n(m.liters, 0), n(m.kwh, 0), n(m.temp, 1), n(m.gas), n(m.extra), n(m.own_cost)], 1, own)), [], cut(headFill, 3, !this._level), ...d.fills.map((f) => cut([this._date(f.ts), n(f.liters), n(f.percent), n(f.meter), n(f.cost)], 3, !this._level))];
    const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob(["\ufeff" + rows.map((r) => r.join(sep)).join("\r\n")], { type: "text/csv" })); a.download = "TankSpotter.csv"; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  }
  async _send(type, data) {
    const f = this._form; f.busy = true; this._draw();
    try { await this._h.callWS({ type: `tankspotter/${type}`, entry_id: this._d.entry_id, ...data }); this._form = null; }
    catch (err) { f.busy = false; f.sure = false; f.error = this._t.e[err?.code] || this._t.e.failed; }
    this._draw();
  }
}

if (!customElements.get("tankspotter-card")) {
  customElements.define("tankspotter-card", TankSpotterCard);
  (window.customCards ||= []).push({ type: "tankspotter-card", name: "TankSpotter", description: "Level, consumption, costs and deliveries of a gas or oil tank", preview: false });
}
