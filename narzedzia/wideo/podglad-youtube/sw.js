// Service worker: podaje wybór i pobiera obrazy dopiero na żądanie kafelków.
importScripts("ustawienia.js");

// Samoprzeładowanie (od 3.7): przy każdym wybudzeniu porównujemy wersję z pliku na dysku z wczytaną.
// Inna wersja → rozszerzenie przeładowuje się samo, a potem odświeża otwarte karty YouTube (poza /watch).
// Bez tego po zmianie plików trzeba było klikać ↻ w brave://extensions.
(async () => {
  try {
    const r = await fetch(chrome.runtime.getURL("manifest.json"), { cache: "no-store" });
    const naDysku = (await r.json()).version;
    const wczytana = chrome.runtime.getManifest().version;
    if (!naDysku || naDysku === wczytana) return;
    const { proba } = await chrome.storage.local.get("proba");
    if (proba === naDysku) return;                 // ta wersja już raz nie weszła: bez pętli
    await chrome.storage.local.set({ proba: naDysku });
    chrome.runtime.reload();
  } catch (e) { /* zły plik w trakcie zapisu: spróbujemy przy następnym wybudzeniu */ }
})();

chrome.runtime.onInstalled.addListener(async ({ reason }) => {
  await chrome.storage.local.remove("proba");
  if (reason !== "update") return;
  const karty = await chrome.tabs.query({ url: "https://www.youtube.com/*" }).catch(() => []);
  for (const k of karty) {
    if (!k.url?.startsWith("https://www.youtube.com/watch")) chrome.tabs.reload(k.id).catch(() => {});   // nie przerywamy oglądanego filmu
  }
});

// Przykładowe informacje pod tytułem na kafelku.
const KANAL = "twój kanał";
const KIEDY = "2 godziny temu";
const WYSWIETLENIA = "214";

async function zapytanie(serwer, sciezka, opcje, odczyt) {
  const ctl = new AbortController();
  const t = setTimeout(() => ctl.abort(), 2500);
  try {
    const r = await fetch(serwer + sciezka, { cache: "no-store", signal: ctl.signal, redirect: "error", ...opcje });
    return await odczyt(r);
  } catch (e) {
    return null;                       // serwer nie działa: cicho, bez zmian na stronie
  } finally {
    clearTimeout(t);
  }
}

function naBase64(buf) {
  const b = new Uint8Array(buf);
  let s = "";
  for (let i = 0; i < b.length; i += 0x8000) s += String.fromCharCode.apply(null, b.subarray(i, i + 0x8000));
  return btoa(s);
}

const poprawnyId = (k) => typeof k === "string" && /^[A-Z][0-9]{0,2}$/.test(k);

async function adresSerwera() {
  const { port } = await chrome.storage.local.get("port");
  return `http://127.0.0.1:${portSerwera(port)}`;
}

async function dane(migruj = false) {
  const s = await chrome.storage.local.get(["port", "glowna", "glownaPort", "glowneLokalne"]);
  const port = portSerwera(s.port);
  const serwer = `http://127.0.0.1:${port}`;
  let odczyt = await wybor(serwer);
  if (!odczyt) return null;
  const staraGlowna = portSerwera(s.glownaPort ?? s.port) === port ? s.glowna : null;
  if (migruj && odczyt.wersja && poprawnyId(staraGlowna)) {
    if (!Object.hasOwn(odczyt.w, "glowna") && Array.isArray(odczyt.w.miniatury) && odczyt.w.miniatury.includes(staraGlowna)) {
      await zmienGlowna({ k: staraGlowna, port }, true);
      odczyt = await wybor(serwer) || odczyt;
    }
    if (Object.hasOwn(odczyt.w, "glowna")) {
      await chrome.storage.local.set({ glowna: null });
    }
  }
  const { w } = odczyt;

  const tekst = (wartosc) => typeof wartosc === "string" ? wartosc.trim() : "";
  const tytul = tekst(w.wlasny) || tekst(w.tytul);
  const miniatury = Array.isArray(w.miniatury) && tytul
    ? [...new Set(w.miniatury.filter(poprawnyId))]
    : [];
  const kandydat = Object.hasOwn(w, "glowna") ? w.glowna
    : odczyt.wersja ? staraGlowna : s.glowneLokalne?.[port] ?? staraGlowna;
  const glowna = miniatury.includes(kandydat) ? kandydat : null;
  return { tytul, miniatury, glowna, kanal: KANAL, kiedy: KIEDY, wyswietlenia: WYSWIETLENIA };
}

function wybor(serwer) {
  return zapytanie(serwer, "/wybory", {}, async (r) => {
    const w = r.ok && await r.json();
    if (!w || typeof w !== "object" || Array.isArray(w)) return null;
    return { w, wersja: r.headers.get("ETag") };
  });
}

// Jeden zapis naraz w rozszerzeniu. If-Match wykrywa zapis z innej karty lub strony oceny.
let kolejka = Promise.resolve();

function zapiszWybor(serwer, wersja, zmiana) {
  return zapytanie(serwer, "/wybory", {
    method: "POST",
    headers: { "Content-Type": "application/json", "If-Match": wersja },
    body: JSON.stringify(zmiana),
  }, async (r) => ({ kod: r.status, zapis: r.ok ? await r.json() : null }));
}

async function zmienGlowna({ k, port }, migracja = false) {
  if (!poprawnyId(k) || !Number.isInteger(port)) return false;
  const serwer = await adresSerwera();
  if (serwer !== `http://127.0.0.1:${port}`) return false;
  for (let proba = 0; proba < 3; proba++) {
    const aktualny = await wybor(serwer);
    const miniatury = aktualny?.w.miniatury;
    if (!Array.isArray(miniatury) || !miniatury.includes(k)) return false;
    if (migracja && Object.hasOwn(aktualny.w, "glowna")) return true;
    if (aktualny.wersja) {
      const wynik = await zapiszWybor(serwer, aktualny.wersja, { glowna: k });
      if (wynik?.kod === 412) continue;
      if (wynik?.kod !== 200) return false;
    } else {
      if (migracja || Object.hasOwn(aktualny.w, "glowna")) return false;
      const { glowneLokalne } = await chrome.storage.local.get("glowneLokalne");
      await chrome.storage.local.set({ glowneLokalne: { ...glowneLokalne, [port]: k } });
    }
    const zmiana = { zmianaWyboru: { port, glowna: k, czas: Date.now() } };
    if (!migracja && serwer === await adresSerwera()) zmiana.przesuniecie = 0;
    await chrome.storage.local.set(zmiana);
    return true;
  }
  return false;
}

async function zmienWybor({ k, zaznacz, port }) {
  if (!poprawnyId(k) || typeof zaznacz !== "boolean" || !Number.isInteger(port)) return false;
  const serwer = await adresSerwera();
  if (serwer !== `http://127.0.0.1:${port}`) return false;
  for (let proba = 0; proba < 3; proba++) {
    const aktualny = await wybor(serwer);
    if (!aktualny?.wersja || !Array.isArray(aktualny.w.miniatury)) return false;
    const ids = aktualny.w.miniatury;
    const miniatury = zaznacz ? [...new Set([...ids, k])] : ids.filter((id) => id !== k);
    const wynik = await zapiszWybor(serwer, aktualny.wersja, { miniatury });
    if (wynik?.kod === 412) continue;
    if (wynik?.kod !== 200) return false;
    const glowna = wynik.zapis?.glowna ?? null;
    await chrome.storage.local.set({ zmianaWyboru: { port, miniatury, glowna, czas: Date.now() } });
    return true;
  }
  return false;
}

async function obraz(k) {
  if (!poprawnyId(k)) return null;
  const buf = await zapytanie(await adresSerwera(), `/miniatura_${k}.jpg`, {}, (r) => r.ok ? r.arrayBuffer() : null);
  return buf?.byteLength ? "data:image/jpeg;base64," + naBase64(buf) : null;
}

chrome.runtime.onMessage.addListener((msg, _nadawca, odp) => {
  let zadanie;
  if (msg?.typ === "podglad") zadanie = dane();
  else if (msg?.typ === "miniatura") zadanie = obraz(msg.k);
  else if (["okienko", "zmienWybor", "zmienGlowna"].includes(msg?.typ)) {
    zadanie = kolejka.then(() => {
      if (msg.typ === "okienko") return dane(true);
      return msg.typ === "zmienGlowna" ? zmienGlowna(msg) : zmienWybor(msg);
    });
    kolejka = zadanie.catch(() => false);
  }
  else return;
  zadanie.then(odp, () => odp(null));
  return true;
});
