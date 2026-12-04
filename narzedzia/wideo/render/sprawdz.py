"""Druga kontrola lektorki (Gemini 3 Flash słucha i porównuje z pełnym tekstem sceny). python sprawdz.py <rozdz> nr ..."""
import json, sys
from pathlib import Path
from google import genai
from google.genai import types
F = Path(__file__).resolve().parents[2]
sc = {s["nr"]: s for s in json.loads((F / "04-scenariusz/sceny.json").read_text(encoding="utf-8"))["sceny"]}
c = genai.Client(vertexai=True, project="gen-lang-client-0534394568", location="global")
for n in sys.argv[2:]:
    p = F / "06-produkcja" / f"rozdz-{sys.argv[1]}" / "glos" / f"{n}.wav"
    r = c.models.generate_content(model="gemini-3-flash-preview", contents=[types.Part.from_bytes(data=p.read_bytes(), mime_type="audio/wav"),
        f"Expected Polish script: «{sc[n]['tekst']}». Listen carefully. Does the narrator say every word of the script, correctly and clearly "
        "(names recognisable, numbers in the right grammatical form, nothing extra like instructions)? First line: OK or PROBLEM: <what differs>."],
        config=types.GenerateContentConfig(temperature=0))
    print(n, "|", r.text.strip().splitlines()[0], flush=True)
