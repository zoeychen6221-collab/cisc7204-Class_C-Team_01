"""Assemble the Project Data + Jupyter Notebooks submission archive."""
import pathlib, zipfile, json

ROOT = pathlib.Path(__file__).resolve().parents[1]
import sys
LIGHT = len(sys.argv) > 1 and sys.argv[1] == "light"
OUT = ROOT / ("cisc7204-Class_C-Team_01-FinalProjectArchive_light.zip" if LIGHT
              else "cisc7204-Class_C-Team_01-FinalProjectArchive.zip")

DATA_NOTE = """# Data

The archive ships the three datasets the report uses, already laid out for the notebooks.

| File | Dataset | Note |
|---|---|---|
| `uci697.csv` | A, UCI 697 | 4,424 rows, utf-8 with BOM |
| `student-mat.csv`, `student-por.csv` | C, UCI 320 | 395 + 649 rows |
| `uci320.csv` | C, merged view | 1,044 rows, used by the audit |
| `oulad_uci.zip` | B, OULAD (UCI 349 mirror) | original archive, 45 MB |

Dataset B is kept as its original archive because the click table alone is 453 MB uncompressed.
Unzip it once before running the notebooks:

```bash
cd data/raw
unzip -o oulad_uci.zip -d oulad
```

That produces `oulad/studentVle.csv` and the six companion tables used by `src/wp2_features.py`.
No download is required; everything is in this archive.
"""

TOP = "cisc7204-Class_C-Team_01-FinalProjectArchive"

def add(zf, path, arc):
    zf.write(path, f"{TOP}/{arc}", compress_type=zipfile.ZIP_DEFLATED)

with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
    for f in ["README.md", "requirements.txt", "CODEBOOK.md"]:
        add(zf, ROOT / f, f)
    for folder in ["notebooks", "src", "figures", "assets"]:
        for p in sorted((ROOT / folder).rglob("*")):
            if p.is_file() and not p.name.startswith("."):
                add(zf, p, str(p.relative_to(ROOT)))
    for p in sorted((ROOT / "output").rglob("*")):
        if p.is_file() and p.suffix != ".pkl":
            add(zf, p, str(p.relative_to(ROOT)))
    for p in sorted((ROOT / "report").glob("*.pptx")):
        add(zf, p, str(p.relative_to(ROOT)))
    names = ["uci697.csv", "uci320.csv", "student-mat.csv", "student-por.csv"]
    if not LIGHT:
        names.append("oulad_uci.zip")
    for name in names:
        add(zf, ROOT / "data/raw" / name, f"data/raw/{name}")
    note = DATA_NOTE if not LIGHT else DATA_NOTE.replace(
        "| `oulad_uci.zip` | B, OULAD (UCI 349 mirror) | original archive, 45 MB |", "") + (
        "\nThis is the lightweight archive: fetch B with the command in the README.\n")
    zf.writestr(f"{TOP}/data/README.md", note)

size = OUT.stat().st_size
print(OUT.name, round(size / 1024 / 1024, 1), "MB")
with zipfile.ZipFile(OUT) as zf:
    print("entries:", len(zf.namelist()))
