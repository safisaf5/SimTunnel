#!/usr/bin/env python3
"""Liste les lecteurs PC/SC et l'ATR de la carte présente (diagnostic).

À lancer sur le Mac (ou toute machine « SIM provider ») pour vérifier que le
lecteur de carte à puce et la vraie SIM sont bien vus avant de démarrer le
partage.

Prérequis : ``pip install pyscard``. Sur macOS, le service PC/SC est intégré.
"""

from __future__ import annotations

import sys


def main() -> int:
    try:
        from smartcard.System import readers
        from smartcard.util import toHexString
    except ImportError:
        print("pyscard manquant : pip install pyscard", file=sys.stderr)
        return 1

    rlist = readers()
    if not rlist:
        print("Aucun lecteur PC/SC détecté. Brancher le lecteur et réessayer.")
        return 2

    print(f"{len(rlist)} lecteur(s) PC/SC :")
    for r in rlist:
        print(f"  • {r}")
        try:
            conn = r.createConnection()
            conn.connect()
            atr = conn.getATR()
            print(f"      ATR : {toHexString(atr)}")
            conn.disconnect()
        except Exception as exc:  # noqa: BLE001
            print(f"      (pas de carte ou lecture impossible : {exc})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
