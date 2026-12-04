"""Sprawdza losowanie w dwóch dokumentach z odtwarzalnym strumieniem liczb."""
import subprocess
from pathlib import Path


subprocess.run(
    ["node", "-e", """
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const kod = fs.readFileSync("rozklad.js", "utf8");
const ids = [..."ABCDEFGHIJKLMNOPQRSTUVW"];
let ziarno = 42;
const losuj = () => {
  ziarno = (Math.imul(1664525, ziarno) + 1013904223) >>> 0;
  return ziarno / 2 ** 32;
};
function dokument() {
  const rozklad = vm.runInNewContext(kod + "\\nlosujRozklad(losuj)", { losuj });
  const kolejnosc = [...rozklad.uporzadkuj(ids)];
  assert.equal(new Set(kolejnosc).size, ids.length);
  assert.deepEqual([...rozklad.uporzadkuj([...ids].reverse())], kolejnosc);
  assert.deepEqual([...rozklad.uporzadkuj(ids.slice(1))], kolejnosc.filter(id => id !== ids[0]));
  return { kolejnosc, rozklad };
}
const a = dokument();
const b = dokument();
assert.notDeepEqual(a.kolejnosc.slice(0, 3), b.kolejnosc.slice(0, 3));
assert.notEqual(a.rozklad.startWszystkie, b.rozklad.startWszystkie);
assert.notDeepEqual(a.rozklad.odstepy, b.rozklad.odstepy);
assert.notDeepEqual(
  [a.rozklad.rzadPorownania, a.rozklad.poczatekPorownania, a.rozklad.odstepPorownania],
  [b.rozklad.rzadPorownania, b.rozklad.poczatekPorownania, b.rozklad.odstepPorownania],
);
"""],
    cwd=Path(__file__).resolve().parent,
    check=True,
)
print("OK: dwa losowania z ustalonym ziarnem, różne układy i brak duplikatów")
