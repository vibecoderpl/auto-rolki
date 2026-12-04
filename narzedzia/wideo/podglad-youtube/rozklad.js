function losujRozklad(losuj = Math.random) {
  const liczba = (max) => Math.floor(losuj() * max);
  const startWszystkie = liczba(6);
  const odstepy = Array.from({ length: 12 }, () => 3 + liczba(3));
  const rzadPorownania = liczba(3);
  const poczatekPorownania = liczba(6);
  const odstepPorownania = 1 + liczba(2);
  const kolejnosc = new Map();

  function uporzadkuj(ids) {
    for (const id of ids) {
      if (!kolejnosc.has(id)) kolejnosc.set(id, losuj());
    }
    return [...ids].sort((a, b) => kolejnosc.get(a) - kolejnosc.get(b));
  }

  return { startWszystkie, odstepy, rzadPorownania, poczatekPorownania, odstepPorownania, uporzadkuj };
}
