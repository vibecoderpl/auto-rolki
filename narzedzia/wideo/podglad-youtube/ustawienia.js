const DOMYSLNY_PORT = 8798;
const DOMYSLNY_TRYB = "wszystkie";

function trybPodgladu(wartosc) {
  return wartosc === "porownaj" || wartosc === "szukaj" ? wartosc : DOMYSLNY_TRYB;
}

function portSerwera(wartosc) {
  const port = Number(wartosc);
  return Number.isInteger(port) && port >= 1 && port <= 65535 ? port : DOMYSLNY_PORT;
}
