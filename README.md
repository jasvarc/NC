# NC

Webové nástroje na programovanie CNC strojov, zverejnené na GitHub Pages: https://jasvarc.github.io/NC/

- `tnc640-programovacia_stanica/` – programovacia stanica Heidenhain TNC 640 (Klartext .H editor, cykly, FK, simulácia).
  Ukážkové programy sú v `programy/` a dajú sa otvoriť cez `?pgm=programy/NAZOV.H`.

## Pridanie novej aplikácie

1. Vytvor priečinok `<system>-<nazov>/` (napr. `tnc640-vypocet_rezov/`) s `index.html`.
2. Voliteľne pridaj ukážkové programy do `<priečinok>/programy/`.
3. Pushni do `main` – GitHub Actions spustí `generate_index.py`, vygeneruje úvodný `index.html` a nasadí stránku.

Lokálny náhľad indexu: `python generate_index.py`
