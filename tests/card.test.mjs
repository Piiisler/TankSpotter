import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

globalThis.HTMLElement = class {};
globalThis.customElements = { get: () => undefined, define: () => {} };
globalThis.window = {};
const code = readFileSync(new URL("../custom_components/tankspotter/www/tankspotter-card.js", import.meta.url));
const { parseNumber } = await import(`data:text/javascript;base64,${code.toString("base64")}`);

test("numbers the way people write them", () => {
  for (const [text, value] of [["2.450", 2450], ["2,450", 2450], ["2450", 2450], ["4321.75", 4321.75], ["4321,75", 4321.75], ["4.321,75", 4321.75], ["4,321.75", 4321.75], ["12 345,6", 12345.6], ["1.234.567", 1234567], ["11,2", 11.2], ["80", 80], ["", null], [" ", null]]) assert.equal(parseNumber(text), value, text);
  for (const text of ["abc", "-5", "1,2,3", "12€"]) assert.ok(Number.isNaN(parseNumber(text)), text);
});
