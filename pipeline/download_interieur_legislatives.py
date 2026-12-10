"""Download the official first-round result of the French legislative election of 30 June 2024 by commune
(Ministère de l'Intérieur, data.gouv.fr), election mode (QUESTIONS.md Q164).

Writes  data/raw/france/interieur_legislatives/{resultats-definitifs-par-communes.csv, v_mvt_commune_2024.csv,
        SOURCE.md}
The CSV (~77 MB) is not versioned (size); regenerate it here.

Usage:  .venv\\Scripts\\python.exe pipeline/download_interieur_legislatives.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT = schema.RAW_DIR / "france" / "interieur_legislatives"
PAGE = ("https://www.data.gouv.fr/datasets/"
        "elections-legislatives-des-30-juin-et-7-juillet-2024-resultats-definitifs-du-1er-tour")
URL = ("https://static.data.gouv.fr/resources/elections-legislatives-des-30-juin-et-7-juillet-2024-resultats-"
       "definitifs-du-1er-tour/20240711-075056/resultats-definitifs-par-communes.csv")
NAME = "resultats-definitifs-par-communes.csv"
# INSEE, Code officiel géographique 2024: changes of communes since 1943 (to place the few election rows listed
# under an old commune code in the LAU 2024 commune they belong to now)
MVT_URL = "https://www.insee.fr/fr/statistiques/fichier/7766585/v_mvt_commune_2024.csv"
MVT = "v_mvt_commune_2024.csv"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    r = requests.get(URL, timeout=600)
    r.raise_for_status()
    (OUT / NAME).write_bytes(r.content)
    m = requests.get(MVT_URL, timeout=120, headers={"User-Agent": "Mozilla/5.0"})
    m.raise_for_status()
    (OUT / MVT).write_bytes(m.content)
    (OUT / "SOURCE.md").write_text(f"""# Legislative election 2024, first round — official results by commune (Ministère de l'Intérieur)

- **Publisher**: Ministère de l'Intérieur et des Outre-mer, on data.gouv.fr: "Élections législatives des 30 juin et
  7 juillet 2024 - Résultats définitifs du 1er tour" ({PAGE}).
- **File**: `{NAME}` ({URL}); {len(r.content)} bytes, SHA-256 {hashlib.sha256(r.content).hexdigest()}.
- **Also**: `{MVT}` ({MVT_URL}; {len(m.content)} bytes, SHA-256 {hashlib.sha256(m.content).hexdigest()}): INSEE,
  Code officiel géographique au 1er janvier 2024, changes of communes; Licence Ouverte 2.0 (INSEE). Used to place
  the few election rows listed under an old commune code (parts of communes voting in another département's
  constituency) in their LAU 2024 commune.
- **Content**: final first-round result: votes of every candidate in every commune, with the candidate's political
  "nuance" given by the ministry (RN, ENS, UG, LR...). The first round is the only one held everywhere: it is the
  national result by party as the ministry and EU-NED report it. French people abroad ("ZZ") and the overseas
  collectivities are part of the national total.
- **Kind of source**: official election result.
- **Reference date**: first round of 30 June 2024.
- **Download date**: {dt.date.today().isoformat()}
- **Licence**: Licence Ouverte / Open Licence 2.0 (Etalab), as stated on the dataset page; source "Ministère de
  l'Intérieur et des Outre-mer". The CSV is not versioned because of its size.
- **Reproduce**: `pipeline/download_interieur_legislatives.py`, then `pipeline/transform_interieur_legislatives.py`.
""", encoding="utf-8")
    print(OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
