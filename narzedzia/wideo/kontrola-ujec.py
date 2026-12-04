"""Kontrola ujęć shorta 3D przed renderem (proces shortów „Tempo”; powtórzony błąd = skrypt, część wspólna W1).
python kontrola-ujec.py <pozycje.json>      -> lista ujęć; kod 1, gdy zasada złamana (film.py wtedy nie renderuje)

Czyta pozycję kamery z każdej klatki (`_kam` w pozycje.json, zapisuje film.py) i sprawdza:
1. Przejście: kamera w każdej klatce albo płynie wolno, albo skacze w jednej klatce (twarde cięcie).
   Kilka klatek szybkiego ruchu = przejazd między kulami: obraz i dymki „jadą” i wyglądają na zbugowane.
2. Ujęcie min. ok. 1,8 s (ostrzeżenie), poniżej 1,5 s błąd („nigdy dwie zmiany bliżej niż ok. 1,5 s”).
   Wyjątek: ostatnie ujęcie (powrót do pętli) min. 0,8 s, koniec ok. 1 s po puencie.
3. Bez skoku na ten sam kadr: cięcie, po którym kamera stoi prawie tam, gdzie stała (zoom-uderzenie), to błąd.
"""
import sys, json, io, math
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

WOLNO = 0.12      # j./klatkę: płynny ruch w ujęciu (dojazd 1 j. przez 2 s = 0,017)
CIECIE = 0.8      # j./klatkę: skok kamery = cięcie
MIN_BLAD, MIN_OK, MIN_OSTATNIE = 1.5, 1.8, 0.8
TEN_SAM = 1.0     # cięcie krótsze niż tyle jednostek = ten sam kadr


def main():
    poz = json.load(open(sys.argv[1], encoding='utf-8'))
    fps = poz['fps']; kl = sorted(poz['klatki'], key=int)
    kam = [poz['klatki'][k].get('_kam') for k in kl]
    if any(k is None for k in kam): sys.exit('Brak _kam w pozycje.json: uruchom film.py ... pozycje')
    bledy, ostrz = [], []
    ciecia = [0]
    i = 1
    while i < len(kam):
        v = math.dist(kam[i][:3], kam[i - 1][:3]); dl = abs(kam[i][3] - kam[i - 1][3])
        if v > CIECIE or dl > 3:
            ciecia.append(i)
            if v < TEN_SAM and dl <= 3: bledy.append(f'{i / fps:5.2f} s: cięcie na prawie ten sam kadr ({v:.2f} j.)')
            i += 1; continue
        if v > WOLNO:   # szybki ruch przez kilka klatek = przejazd zamiast cięcia
            j = i
            while j < len(kam) and math.dist(kam[j][:3], kam[j - 1][:3]) > WOLNO: j += 1
            bledy.append(f'{i / fps:5.2f}–{j / fps:5.2f} s: przejazd kamery przez {j - i + 1} klatek (ma być twarde cięcie albo wolny ruch)')
            ciecia.append(i); i = j; continue
        i += 1
    ciecia.append(len(kam))
    print('Ujęcia:')
    for n, (a, b) in enumerate(zip(ciecia, ciecia[1:])):
        d = (b - a) / fps; ost = n == len(ciecia) - 2
        uw = ''
        if ost and d < MIN_OSTATNIE or not ost and d < MIN_BLAD: bledy.append(f'{a / fps:5.2f} s: ujęcie {d:.2f} s (min. {MIN_OSTATNIE if ost else MIN_BLAD} s)'); uw = '  BŁĄD'
        elif not ost and d < MIN_OK: ostrz.append(f'{a / fps:5.2f} s: ujęcie {d:.2f} s (zalecane ≥ {MIN_OK} s)'); uw = '  uwaga'
        print(f'  {a / fps:5.2f}–{b / fps:5.2f} s  {d:4.2f} s{uw}')
    for o in ostrz: print('UWAGA', o)
    for b in bledy: print('BŁĄD', b)
    print('KONTROLA UJĘĆ:', 'OK' if not bledy else f'{len(bledy)} błędów')
    sys.exit(1 if bledy else 0)


if __name__ == '__main__':
    main()
