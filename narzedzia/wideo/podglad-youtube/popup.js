// Okienko rozszerzenia: serwer, tryb i licznik wyboru.
const $ = (id) => document.getElementById(id);
let tryb = DOMYSLNY_TRYB, glowna = null, port = DOMYSLNY_PORT, zapytanie = 0, przesuniecie = 0;

function rysuj() {
  $("tryb").value = tryb;
  $("nastepna").hidden = tryb === DOMYSLNY_TRYB || $("glowna").options.length < 3;
  $("glowna").value = glowna ?? "";
}

$("tryb").onchange = () => chrome.storage.local.set({ tryb: $("tryb").value });

function pobierzFilm() {
  const nr = ++zapytanie;
  $("film").textContent = "Łączenie…";
  $("glowna").replaceChildren();
  $("glowna").disabled = true;
  $("nastepna").hidden = true;
  $("st").textContent = "zaznaczone: —";
  $("bladGlownej").textContent = "";
  chrome.runtime.sendMessage({ typ: "okienko" }, (d) => {
    const blad = chrome.runtime.lastError;
    if (nr !== zapytanie) return;
    if (blad || !d) {
      $("film").textContent = "Brak połączenia";
      return;
    }
    $("film").textContent = d.tytul || "Brak tytułu";
    const ile = d.miniatury.length;
    $("st").textContent = "zaznaczone: " + ile;
    const pusta = new Option("—", "");
    pusta.disabled = true;
    $("glowna").replaceChildren(pusta, ...d.miniatury.map((k) => new Option(k, k)));
    glowna = d.glowna;
    $("glowna").disabled = !ile;
    rysuj();
  });
}

$("glowna").onchange = () => {
  const nr = zapytanie;
  const k = $("glowna").value;
  $("glowna").disabled = true;
  $("bladGlownej").textContent = "";
  chrome.runtime.sendMessage({ typ: "zmienGlowna", k, port }, (ok) => {
    const blad = chrome.runtime.lastError;
    if (nr !== zapytanie) return;
    if (blad || !ok) {
      $("glowna").disabled = false;
      $("bladGlownej").textContent = "Nie udało się zapisać głównej.";
      rysuj();
    }
  });
};
$("nastepna").onclick = () => chrome.storage.local.set({ przesuniecie: ++przesuniecie });

$("serwer").addEventListener("submit", async (e) => {
  e.preventDefault();
  const nowyPort = $("port").valueAsNumber;
  if (nowyPort === port) { pobierzFilm(); return; }
  try {
    const { glownaPort } = await chrome.storage.local.get("glownaPort");
    await chrome.storage.local.set({ port: nowyPort, glownaPort: glownaPort ?? port, status: null, przesuniecie: 0 });
  } catch (e) {
    $("film").textContent = "Nie udało się zapisać portu";
  }
});

chrome.storage.local.get(["tryb", "port", "przesuniecie"], (s) => {
  tryb = trybPodgladu(s.tryb);
  port = portSerwera(s.port);
  przesuniecie = s.przesuniecie || 0;
  $("port").value = port;
  rysuj();
  pobierzFilm();
});

chrome.storage.onChanged.addListener((zm, obszar) => {
  if (obszar !== "local") return;
  if (zm.tryb) { tryb = trybPodgladu(zm.tryb.newValue); rysuj(); }
  if (zm.przesuniecie) przesuniecie = zm.przesuniecie.newValue || 0;
  if (zm.port) {
    port = portSerwera(zm.port.newValue);
    $("port").value = port;
    pobierzFilm();
  } else if (zm.zmianaWyboru?.newValue?.port === port) {
    pobierzFilm();
  }
});
