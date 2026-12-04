// „Otwórz na YouTube” na stronie oceny dopisuje do adresu #pv-port=<port>. Zapisujemy go jak ręczne ustawienie
// z okienka i czyścimy adres, żeby odświeżenie karty nie nadpisało portu zmienionego później ręcznie.
// Działa od document_start, zanim YouTube przepisze adres.
(() => {
  const trafienie = /^#pv-port=(\d{1,5})$/.exec(location.hash);
  if (!trafienie) return;
  const nowy = Number(trafienie[1]);
  if (nowy < 1 || nowy > 65535) return;
  history.replaceState(history.state, "", location.pathname + location.search);
  chrome.storage.local.get(["port", "glownaPort"], (s) => {
    if (s.port === nowy) return;
    chrome.storage.local.set({ port: nowy, glownaPort: s.glownaPort ?? portSerwera(s.port), status: null, przesuniecie: 0 });
  });
})();
