#!/usr/bin/env python3
"""Ajoute le support SIMCom SIM7600 au probe MobileAtlas, de façon idempotente.

MobileAtlas ne reconnaît par défaut que les modems Quectel (VID:PID 2c7c:0125 et
2c7c:0800). Ce script insère les identifiants USB SIMCom dans la liste des
modems supportés de ``probe.py`` sans rien casser d'autre. Il est réexécutable
sans effet de bord.

Usage :
    python3 apply_sim7600_support.py /chemin/vers/mobile-atlas

L'horloge SIMCom (3,842 MHz) est déjà présente dans get_modem_clk() du probe ;
le choix du profil se fait avec --modem simcom. Pour le SIM7600G-H, mesurer
d'abord l'horloge (voir calibrate_clock.py).
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

# Identifiants à garantir présents (VID, PID, commentaire).
SIMCOM_IDS = [
    ("1e0e", "9001", "SIMCom SIM7600 (composition par défaut)"),
    ("1e0e", "9011", "SIMCom SIM7600 (composition alternative)"),
]


def patch_probe(repo: Path) -> int:
    probe = repo / "probe.py"
    if not probe.exists():
        # Disposition alternative du dépôt.
        cands = list(repo.rglob("probe.py"))
        if not cands:
            print(f"probe.py introuvable sous {repo}", file=sys.stderr)
            return 2
        probe = cands[0]

    text = probe.read_text()
    # Repère la ligne Quectel EG25-G pour insérer juste après.
    anchor = re.search(r'\n(\s*)\("2c7c",\s*"0125"\)\s*,.*\n', text)
    if not anchor:
        print("Ancre Quectel 2c7c:0125 non trouvée : insertion manuelle requise.",
              file=sys.stderr)
        return 3

    indent = anchor.group(1)
    additions = ""
    for vid, pid, note in SIMCOM_IDS:
        if f'"{vid}", "{pid}"' in text:
            continue  # déjà présent
        additions += f'{indent}("{vid}", "{pid}"),  # {note}\n'

    if not additions:
        print(f"{probe} : identifiants SIMCom déjà présents, rien à faire.")
        return 0

    pos = anchor.end()
    new_text = text[:pos] + additions + text[pos:]
    backup = probe.with_suffix(".py.bak")
    if not backup.exists():
        backup.write_text(text)
    probe.write_text(new_text)
    print(f"{probe} : SIMCom ajouté.\n{additions}", end="")
    print(f"Sauvegarde : {backup}")
    return 0


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 1
    return patch_probe(Path(sys.argv[1]).expanduser().resolve())


if __name__ == "__main__":
    raise SystemExit(main())
