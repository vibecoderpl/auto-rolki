# AI-balls: silnik 3D (Blender)

Kule-postacie w Blenderze, dymki i napisy w Pillow. Proces: `procesy/wideo/proces-ai-balls.md`.

1. Zainstaluj Blender (zmienna `BLENDER` = ścieżka do programu).
2. Modele 3D pobierz sam do `assets/` (repo ich nie zawiera, licencja CC BY 4.0, autora podajesz w opisie filmu):
   - `glove.glb`: „Glove”, LucineStudio, https://sketchfab.com/3d-models/glove-537b54ae49be4c32a00512cf13149578
   - `kuchnia-pl.glb`: „Old Kitchen - The grandma's kitchen.”, Orlando Vallés, https://sketchfab.com/3d-models/old-kitchen-the-grandmas-kitchen-9cf1f9177c554799bc09bbc8a77efe76
   - `restauracja-jp.glb`: „Japanese Restaurant”, annzep, https://sketchfab.com/3d-models/japanese-restaurant-9b3c5076541148fca229edeb1a1b07ef
   - loga modeli AI (`logo-<model>-rgba.png`) przygotujesz sam.
3. `plan_shorta.py` planuje short, `film.py` renderuje klatki (`blender -b -P film.py -- <nazwa>`), `nakladki.py` dokłada dymki i napisy.
