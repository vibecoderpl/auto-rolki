// Na stronie głównej „Wszystkie” rozkłada wybór po feedzie, „Porównaj” grupuje
// do trzech miniaturek, a „Szukaj” pokazuje jedną. W wynikach i polecanych jest jeden kafelek.
(() => {
  if (window.__pvYouTube) return;
  window.__pvYouTube = true;

  const SEL = [
    ["home", "ytd-rich-item-renderer"],
    ["search", "ytd-video-renderer"],
    ["side", "ytd-compact-video-renderer"],
    ["side", "yt-lockup-view-model"],
  ];
  const MAX_POZYCJA = 30;                     // tryb „szukaj”: dolna granica losowania pozycji kafelka
  const rozklad = losujRozklad();
  const miejscaWszystkie = new Map();
  let miejscaPorownania = null;
  let dane = null, tryb = DOMYSLNY_TRYB, glowna = null, hosty = [], cel = null, zegar = null;
  let port = DOMYSLNY_PORT, zapytanie = 0, przesuniecie = 0;
  let adresStrony = location.href;

  const css = `
[data-pv-host] > :not(.pv-tile){display:none !important}
.pv-tile{box-sizing:border-box;cursor:default;user-select:none;font-family:Roboto,Arial,sans-serif;color:var(--pv-t)}
html{--pv-t:#0f0f0f;--pv-s:#606060}
html[data-pv-dark]{--pv-t:#f1f1f1;--pv-s:#aaaaaa}
.pv-thumb{position:relative;display:block;aspect-ratio:16/9;border-radius:12px;overflow:hidden;background:#222}
.pv-thumb img{width:100%;height:100%;object-fit:cover;display:block}
.pv-akcja,.pv-stan{position:absolute;top:6px;border:0;border-radius:4px;padding:4px 6px;background:#161616;color:#fff;font:500 12px/16px Roboto,Arial,sans-serif}
.pv-akcja{right:6px;opacity:0;pointer-events:none;cursor:pointer}
.pv-thumb:hover .pv-akcja,.pv-akcja:focus-visible,.pv-odznaczona .pv-akcja{opacity:1;pointer-events:auto}
.pv-akcja:focus-visible{outline:2px solid #fff;outline-offset:-2px}
.pv-akcja:disabled{cursor:wait}
.pv-stan{left:6px;max-width:calc(100% - 12px);top:auto;bottom:6px}
.pv-odznaczona .pv-thumb img{opacity:.36}
.pv-ava{flex:none;border-radius:50%;background:#7a3cff;color:#fff;font-weight:500;display:flex;align-items:center;justify-content:center;text-transform:lowercase}
.pv-tyt{font-weight:600;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.pv-sec{color:var(--pv-s)}
.pv-menu{flex:none;width:24px;height:24px;margin-left:auto;fill:var(--pv-t);opacity:.9}
.pv-home .pv-txt{flex:1;min-width:0}
.pv-home .pv-info{display:flex;flex-wrap:wrap;column-gap:6px}
.pv-home{width:100%}
.pv-home .pv-row{display:flex;gap:12px;margin-top:12px}
.pv-home .pv-ava{width:36px;height:36px;font-size:14px}
.pv-home .pv-tyt{font-size:16px;line-height:22px}
.pv-home .pv-sec{font-size:14px;line-height:20px}
.pv-search{display:flex;gap:16px;margin:16px 0}
.pv-search .pv-thumb{width:500px;max-width:42%;flex:none}
.pv-search .pv-tyt{font-size:18px;line-height:26px}
.pv-search .pv-sec{font-size:12px;line-height:18px}
.pv-search .pv-kan{display:flex;align-items:center;gap:6px;margin-top:10px}
.pv-search .pv-ava{width:24px;height:24px;font-size:10px}
.pv-side{display:flex;gap:8px;margin-bottom:8px}
.pv-side .pv-thumb{width:168px;flex:none;border-radius:8px}
.pv-side .pv-tyt{font-size:14px;line-height:20px}
.pv-side .pv-sec{font-size:12px;line-height:18px}
`;
  const st = document.createElement("style");
  st.textContent = css;
  document.documentElement.appendChild(st);

  const el = (tag, cls, txt) => {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (txt != null) e.textContent = txt;
    return e;
  };
  const inicjaly = (n) => ((n || "").trim().split(/\s+/).map((x) => x[0] || "").join("").slice(0, 2) || "?");
  const glownaMini = () => dane.miniatury.includes(glowna) ? glowna : dane.miniatury[0];
  const miniaturaOd = (i) => dane.miniatury[(i + przesuniecie) % dane.miniatury.length];
  const pojedynczaMini = () => miniaturaOd(dane.miniatury.indexOf(glownaMini()));

  function wstawPorownanie(reg) {
    const ids = rozklad.uporzadkuj(dane.miniatury);
    for (const [i, pozycja] of miejscaPorownania.slice(0, ids.length).entries()) {
      if (reg[pozycja]) wstaw(reg[pozycja], "home", ids[(i + przesuniecie) % ids.length], true);
    }
  }

  function stanKafelka(t) {
    const odznaczona = !dane.miniatury.includes(t.dataset.pvk);
    t.classList.toggle("pv-odznaczona", odznaczona);
    t.querySelector(".pv-akcja").textContent = odznaczona ? "Cofnij" : "✕ Odznacz";
    const stan = t.querySelector(".pv-stan");
    stan.textContent = odznaczona ? "Odznaczona" : "";
    stan.hidden = !odznaczona;
  }

  function zbuduj(uklad, k) {
    const t = el("div", "pv-tile pv-" + uklad);
    t.dataset.pvk = k;
    const th = el("div", "pv-thumb");
    const im = el("img");
    im.alt = "";
    chrome.runtime.sendMessage({ typ: "miniatura", k }, (url) => {
      if (!chrome.runtime.lastError && url) im.src = url;
      else im.alt = "Brak miniaturki " + k;
    });
    th.appendChild(im);
    const akcja = el("button", "pv-akcja");
    akcja.type = "button";
    const stan = el("span", "pv-stan");
    stan.setAttribute("role", "status");
    th.append(akcja, stan);
    const txt = el("div", "pv-txt");
    txt.appendChild(el("div", "pv-tyt", dane.tytul));
    if (uklad === "search") {
      txt.appendChild(el("div", "pv-sec", dane.kiedy));
      const k = el("div", "pv-kan pv-sec");
      k.appendChild(el("div", "pv-ava", inicjaly(dane.kanal)));
      k.appendChild(el("span", null, dane.kanal));
      txt.appendChild(k);
      t.appendChild(th);
      t.appendChild(txt);
    } else if (uklad === "home") {
      const row = el("div", "pv-row");
      row.appendChild(el("div", "pv-ava", inicjaly(dane.kanal)));
      const info = el("div", "pv-sec pv-info");
      info.appendChild(el("span", null, dane.kanal));
      info.appendChild(el("span", null, dane.wyswietlenia + " wyświetleń · " + dane.kiedy));
      txt.appendChild(info);
      row.appendChild(txt);
      const NS = "http://www.w3.org/2000/svg";
      const sv = document.createElementNS(NS, "svg");
      sv.setAttribute("viewBox", "0 0 24 24");
      sv.setAttribute("class", "pv-menu");
      const pa = document.createElementNS(NS, "path");
      pa.setAttribute("d", "M12 16.5c.83 0 1.5.67 1.5 1.5s-.67 1.5-1.5 1.5-1.5-.67-1.5-1.5.67-1.5 1.5-1.5zM10.5 12c0 .83.67 1.5 1.5 1.5s1.5-.67 1.5-1.5-.67-1.5-1.5-1.5-1.5.67-1.5 1.5zm0-6c0 .83.67 1.5 1.5 1.5s1.5-.67 1.5-1.5-.67-1.5-1.5-1.5-1.5.67-1.5 1.5z");
      sv.appendChild(pa);
      row.appendChild(sv);
      t.appendChild(th);
      t.appendChild(row);
    } else {
      txt.appendChild(el("div", "pv-sec", dane.kanal));
      txt.appendChild(el("div", "pv-sec", dane.kiedy));
      t.appendChild(th);
      t.appendChild(txt);
    }
    const stop = (e) => {
      e.stopImmediatePropagation();
      if (e.target !== akcja || e.type === "click") e.preventDefault();
    };
    ["mousedown", "mouseup", "auxclick", "dblclick"].forEach((z) => t.addEventListener(z, stop, true));
    ["keydown", "keyup"].forEach((z) => akcja.addEventListener(z, (e) => e.stopPropagation()));
    t.addEventListener("click", (e) => {
      stop(e);
      if (e.target !== akcja || akcja.disabled || !dane) return;
      const zaznacz = !dane.miniatury.includes(k);
      akcja.disabled = true;
      const zakoncz = (ok) => {
        akcja.disabled = false;
        if (!ok) {
          stan.textContent = "Błąd zapisu. Spróbuj ponownie.";
          stan.hidden = false;
        }
      };
      try {
        chrome.runtime.sendMessage({ typ: "zmienWybor", k, zaznacz, port }, (ok) => {
          zakoncz(!chrome.runtime.lastError && ok);
        });
      } catch {
        zakoncz(false);
      }
    }, true);
    stanKafelka(t);
    return t;
  }

  // kafelki prawdziwych filmów (z linkiem /watch; bez reklam, shortsów i naszych)
  function kafelki() {
    const out = [];
    for (const [uklad, sel] of SEL) {
      document.querySelectorAll(sel).forEach((e) => {
        if (e.hasAttribute("data-pv-host")) return;
        if (uklad === "side" && e.closest("ytd-rich-item-renderer, ytd-video-renderer")) return;
        if (e.closest("ytd-ad-slot-renderer, ytd-display-ad-renderer, ytd-rich-section-renderer, ytd-reel-shelf-renderer")) return;
        if (!e.querySelector('a[href^="/watch"]')) return;
        if (e.querySelector('a[href^="/shorts"]')) return;
        out.push([uklad, e]);
      });
    }
    return out;
  }

  const gora = (e) => Math.round((e.getBoundingClientRect().top + window.scrollY) / 4);

  const zwykly = (e) => e.hasAttribute("data-pv-host") ||
    (!e.closest("ytd-ad-slot-renderer, ytd-display-ad-renderer, ytd-rich-section-renderer, ytd-reel-shelf-renderer") &&
     !!e.querySelector('a[href^="/watch"]') && !e.querySelector('a[href^="/shorts"]'));

  // widoczny = nie ukryty (`hidden`, display:none, visibility:hidden) i ma rozmiar; ukryte elementy NIE liczą się do rzędów
  const widoczny = (e) => {
    if (e.hidden || e.closest("[hidden]")) return false;
    const r = e.getBoundingClientRect();
    if (r.height < 20 || r.width < 20) return false;
    const cs = getComputedStyle(e);
    return cs.display !== "none" && cs.visibility !== "hidden";
  };

  // widoczne zwykłe kafelki filmów strony głównej w kolejności DOM (także już podmienione przez nas)
  const zwykleHome = () => [...document.querySelectorAll("ytd-rich-item-renderer")].filter((e) => widoczny(e) && zwykly(e));

  // Diagnostyka w pamięci rozszerzenia i w konsoli z prefiksem [podglad].
  let ostatniStatus = "";
  function status(tekst, szczegoly) {
    if (tekst === ostatniStatus) return;
    ostatniStatus = tekst;
    console.log("[podglad]", tekst, szczegoly || "");
    try { chrome.storage.local.set({ status: { tekst, czas: Date.now(), strona: location.pathname === "/" ? "strona główna" : location.pathname, tryb, port } }); } catch (e) { /* brak storage */ }
  }
  const poczekaj = (ms) => setTimeout(planuj, ms);
  let czekaOd = null;       // po 3 s można rozłożyć porównanie na kilka rzędów

  function wstaw(e, uklad, m, porownanie) {
    e.setAttribute("data-pv-host", uklad);
    e.appendChild(zbuduj(uklad, m));
    hosty.push([e, uklad, m, porownanie]);
  }

  function motyw() {   // ciemny motyw: atrybut `dark` na <html>, kolor tytułu prawdziwego kafelka albo ciemne tło strony
    let ciemny = document.documentElement.hasAttribute("dark");
    if (!ciemny) {
      for (const e of [document.querySelector("ytd-app"), document.body, document.documentElement]) {
        const m = e && (getComputedStyle(e).backgroundColor || "").match(/[\d.]+/g);
        if (m && m.length >= 3 && (m[3] === undefined || +m[3] > 0.5)) { ciemny = (+m[0] + +m[1] + +m[2]) / 3 < 110; break; }
      }
    }
    document.documentElement.toggleAttribute("data-pv-dark", ciemny);
    const rt = document.querySelector("ytd-video-renderer #video-title, ytd-rich-item-renderer #video-title, ytd-compact-video-renderer #video-title, yt-lockup-view-model h3, yt-lockup-view-model a[href^='/watch']");
    const c = rt && !rt.closest("[data-pv-host]") && getComputedStyle(rt).color;
    const m = c && c.match(/[\d.]+/g);
    if (m && m.length >= 3 && (m[3] === undefined || +m[3] > 0.5)) {
      document.documentElement.style.setProperty("--pv-t", `rgb(${m[0]},${m[1]},${m[2]})`);
      document.documentElement.style.setProperty("--pv-s", `rgba(${m[0]},${m[1]},${m[2]},0.7)`);
    }
  }

  function rozlozWszystkie() {
    hosty = hosty.filter(([e, uklad, m]) => {
      if (!e.isConnected) {
        e.querySelector(":scope > .pv-tile")?.remove();
        e.removeAttribute("data-pv-host");
        return false;
      }
      if (!e.querySelector(":scope > .pv-tile")) e.appendChild(zbuduj(uklad, m));
      return true;
    });

    // Odznaczone kafelki nadal zajmują miejsce i zachowują przycisk „Cofnij”.
    const wystawione = new Set(hosty.map(([, , m]) => m));
    const przydzielone = new Set(miejscaWszystkie.values());
    const brakujace = rozklad.uporzadkuj(dane.miniatury).filter((m) => !przydzielone.has(m));
    if (brakujace.length || wystawione.size < przydzielone.size) {
      const reg = zwykleHome();
      let i = 0;
      for (let pozycja = rozklad.startWszystkie, krok = 0; pozycja < reg.length; krok++) {
        const e = reg[pozycja];
        if (!e.hasAttribute("data-pv-host")) {
          const m = miejscaWszystkie.get(pozycja) ?? brakujace[i++];
          if (m && !wystawione.has(m)) {
            miejscaWszystkie.set(pozycja, m);
            wstaw(e, "home", m, false);
          }
        }
        pozycja += rozklad.odstepy[krok % rozklad.odstepy.length];
      }
    }
    const zaznaczone = new Set(dane.miniatury);
    const pokazane = hosty.filter(([, , m]) => zaznaczone.has(m)).length;
    status(`Wszystkie: ${pokazane} z ${zaznaczone.size} zaznaczonych na feedzie`);
  }

  function tick() {
    zegar = null;
    if (!dane?.tytul) return;
    motyw();
    const naHome = location.pathname === "/" ||
      (!!document.querySelector("ytd-rich-grid-renderer") && !/^\/(results|watch|shorts)/.test(location.pathname));
    if (tryb === DOMYSLNY_TRYB && naHome) { rozlozWszystkie(); return; }
    if (hosty.length && hosty.every((h) => h[0].isConnected)) {   // przerysowane przez YouTube? odtwórz nasze kafelki
      for (const [e, uklad, m] of hosty) if (!e.querySelector(":scope > .pv-tile")) e.appendChild(zbuduj(uklad, m));
      return;
    }
    if (hosty.length) wyczyscKafelki();                            // coś zniknęło z DOM: rozmieść od nowa
    if (!dane.miniatury.length) return;
    const T = tryb === "szukaj" ? "Szukaj" : "Porównaj";
    if (naHome) {
      const reg = zwykleHome();
      const wszystkich = document.querySelectorAll("ytd-rich-item-renderer").length;
      if (reg.length === 0) { status(T + ": brak kafelków (w DOM " + wszystkich + ", zwykłych widocznych 0)"); poczekaj(1500); return; }
      const gory = reg.map(gora);
      const n = Math.max(2, gory.filter((g) => g === gory[0]).length);   // liczba kafelków w rzędzie z układu (te same top)
      const start = 2 * n;                                               // nie w pierwszych 2 rzędach
      const k = Math.min(dane.miniatury.length, 3);
      const duzyWybor = dane.miniatury.length > k;
      console.log("[podglad] kafelków w DOM", wszystkich, "zwykłych widocznych", reg.length, "w rzędzie", n, "start od pozycji", start + 1);
      if (tryb === "porownaj") {
        if (miejscaPorownania) { wstawPorownanie(reg); return; }
        if (!duzyWybor && reg.length < start + k) { status(T + ": czekam na doczytanie (zwykłych " + reg.length + ", potrzeba " + (start + k) + ")"); poczekaj(1500); return; }
        const grupy = new Map();
        for (let i = start; i < reg.length; i++) {
          const g = gory[i];
          if (!grupy.has(g)) grupy.set(g, []);
          grupy.get(g).push(i);
        }
        const rzedy = [...grupy.values()].filter((lista) => lista.length >= k);
        if (rzedy.length) {
          czekaOd = null;
          const rzad = rzedy[Math.floor(rozklad.rzadPorownania * Math.min(3, rzedy.length) / 3)];
          const przerwa = k > 1 && rzad.length > k && rozklad.odstepPorownania === 2 ? 1 : 0;
          const od = rozklad.poczatekPorownania % (rzad.length - k - przerwa + 1);
          miejscaPorownania = rzad.slice(od, od + k + przerwa);
          if (przerwa) miejscaPorownania.splice(1 + rozklad.poczatekPorownania % (k - 1), 1);
          wstawPorownanie(reg);
          status(T + ": postawione od pozycji " + (miejscaPorownania[0] + 1));
          return;
        }
        // Przy krótkim feedzie duży wybór można przeglądać nawet na jednym kafelku.
        if (czekaOd == null) czekaOd = Date.now();
        const zostalo = 3000 - (Date.now() - czekaOd);
        if (zostalo > 0) { status(T + ": brak rzędu z " + k + " kafelkami, czekam do 3 s"); poczekaj(zostalo + 100); return; }
        const od = reg.length > start ? start : 0;
        const ile = Math.min(k, reg.length - od);
        const odstep = Math.min(rozklad.odstepPorownania, Math.max(1, Math.floor((reg.length - od - 1) / Math.max(1, ile - 1))));
        const luz = reg.length - od - 1 - (ile - 1) * odstep;
        const pierwsza = od + rozklad.poczatekPorownania % (luz + 1);
        miejscaPorownania = Array.from({ length: ile }, (_, i) => pierwsza + i * odstep);
        wstawPorownanie(reg);
        status(T + ": rozłożone od pozycji " + (pierwsza + 1));
      } else {
        if (cel == null) cel = start + Math.floor(Math.random() * Math.max(1, MAX_POZYCJA - start));
        if (!duzyWybor && reg.length <= cel) { status(T + ": czekam na doczytanie (pozycja " + (cel + 1) + ", zwykłych " + reg.length + ")"); poczekaj(1500); return; }
        const i = Math.min(cel, reg.length - 1);
        wstaw(reg[i], "home", pojedynczaMini(), false);
        status(T + ": postawione na pozycji " + (i + 1) + " (" + pojedynczaMini() + ")");
      }
      return;
    }
    const k = kafelki();
    if (k.length < 2) { status("brak kafelków (wyniki/polecane: znaleziono " + k.length + ")"); poczekaj(1500); return; }
    const min = k.length >= 6 ? 3 : 1;                             // wyniki/polecane: jeden kafelek, nie pierwszy
    const i = min + Math.floor(Math.random() * (k.length - min));
    wstaw(k[i][1], k[i][0], pojedynczaMini(), false);
    status("Wyniki/polecane: postawione (kafelek " + (i + 1) + " z " + k.length + ", " + pojedynczaMini() + ")");
  }

  const planuj = () => { if (zegar == null) zegar = setTimeout(tick, 250); };

  function wyczyscKafelki() {
    document.querySelectorAll(".pv-tile").forEach((n) => n.remove());
    document.querySelectorAll("[data-pv-host]").forEach((n) => n.removeAttribute("data-pv-host"));
    hosty = [];
  }

  function reset() {
    wyczyscKafelki();
    miejscaWszystkie.clear();
    miejscaPorownania = null;
    cel = null;
    czekaOd = null;
    ostatniStatus = "";
    dane = null;
    zapytaj();
  }

  function zapytaj() {
    const nr = ++zapytanie;
    try {
      chrome.storage.local.get(["tryb", "port", "przesuniecie"], (s) => {
        if (nr !== zapytanie) return;
        tryb = trybPodgladu(s?.tryb);
        przesuniecie = s?.przesuniecie || 0;
        port = portSerwera(s?.port);
        chrome.runtime.sendMessage({ typ: "podglad" }, (d) => {
          const blad = chrome.runtime.lastError;
          if (nr !== zapytanie) return;
          if (blad || !d) { status("brak serwera na porcie " + port); return; }
          dane = d;
          glowna = d.glowna;
          if (!d.tytul || !d.miniatury.length) { status("brak tytułu lub miniaturek w wyborze"); return; }
          planuj();
        });
      });
    } catch (e) { /* kontekst rozszerzenia zniknął */ }
  }

  try {
    chrome.storage.onChanged.addListener((zm, obszar) => {
      if (obszar !== "local") return;
      if (zm.tryb) { location.reload(); return; }                  // zmiana trybu: strona odświeża się sama
      if (zm.port) { reset(); return; }
      if (zm.przesuniecie) przesuniecie = zm.przesuniecie.newValue || 0;
      if (!dane) return;
      const wybor = zm.zmianaWyboru?.newValue;
      const zmianaGlownej = wybor?.port === port && glowna !== wybor.glowna;
      if (zmianaGlownej) glowna = wybor.glowna;
      if (wybor?.port === port && wybor.miniatury) {
        dane.miniatury = wybor.miniatury;
        document.querySelectorAll(".pv-tile").forEach(stanKafelka);
        if (tryb === DOMYSLNY_TRYB || !hosty.length) planuj();
      }
      if (tryb === DOMYSLNY_TRYB && hosty[0]?.[1] === "home") return;
      if (zm.przesuniecie || (zmianaGlownej && hosty.length && !hosty[0][3] && !wybor.miniatury)) {
        wyczyscKafelki();
        planuj();
      }
    });
  } catch (e) { /* brak storage */ }

  new MutationObserver(planuj).observe(document.body || document.documentElement, {
    childList: true, subtree: true, attributes: true, attributeFilter: ["hidden", "href"],
  });
  window.addEventListener("yt-navigate-finish", () => {
    if (location.href === adresStrony) return;
    adresStrony = location.href;
    reset();
  });
  zapytaj();
})();
