#!/usr/bin/env python3
"""Aide à la calibration de l'horloge SIM pour le tunnel.

Le tunnel MobileAtlas n'utilise PAS d'horloge externe : il mesure l'horloge que
le modem fournit à la carte SIM, puis règle le débit de l'UART en conséquence.
Pour un modem non caractérisé (SIM7600G-H notamment), cette fréquence est
inconnue et doit être mesurée à l'analyseur logique / oscilloscope.

Ce script ne mesure rien tout seul : il convertit une fréquence mesurée en
débits UART attendus et indique le profil le plus proche.

Procédure de mesure (sans rien connecter au Pi) :
  1. Insérer l'adaptateur SIM dans le porte-SIM, vraie SIM présente.
  2. Sonde de l'analyseur sur le contact CLK (C3) et la masse (C5/GND).
  3. Alimenter le modem et déclencher une init SIM (p. ex. AT+CPIN?).
  4. Relever la fréquence du signal d'horloge pendant l'ATR.
  5. `python3 calibrate_clock.py --measured <Hz>`

Référence : valeurs codées dans mobileatlas get_modem_clk() et registre
backend/simtunnel/profiles.py (source de vérité).
"""

from __future__ import annotations

import argparse

# Fréquences d'horloge connues (Hz). Doit rester cohérent avec profiles.py.
KNOWN = {
    "telit": 3_250_000,
    "huawei": 3_759_000,
    "simcom": 3_842_000,   # mesuré sur SIM7600E-H
    "quectel": 3_842_000,
    "rm520": 4_800_000,
}

# Paramètres ISO 7816-3.
F_DEFAULT, D_DEFAULT = 372, 1       # avant PPS (Fi=0/Di=1)
F_PPS96, D_PPS96 = 512, 32          # après PPS TA1=0x96 (utilisé par MobileAtlas)


def baud(clk_hz: float, f: int, d: int) -> float:
    return clk_hz * d / f


def report(clk_hz: float) -> None:
    print(f"\nHorloge mesurée : {clk_hz/1e6:.4f} MHz ({int(clk_hz)} Hz)")
    print(f"  Débit initial (F={F_DEFAULT}, D={D_DEFAULT}) : {baud(clk_hz, F_DEFAULT, D_DEFAULT):,.0f} bauds")
    print(f"  Débit après PPS 0x96 (F={F_PPS96}, D={D_PPS96}) : {baud(clk_hz, F_PPS96, D_PPS96):,.0f} bauds")

    best = min(KNOWN.items(), key=lambda kv: abs(kv[1] - clk_hz))
    key, ref = best
    err = (clk_hz - ref) / ref * 100
    print(f"\nProfil MobileAtlas le plus proche : --modem {key} ({ref/1e6:.3f} MHz)")
    print(f"  Écart : {err:+.2f} %  (tolérance observée ~ ±4 %)")
    if abs(err) <= 4:
        print("  => Compatible : utiliser ce profil tel quel.")
    else:
        print("  => Hors tolérance : définir un profil dédié avec cette horloge "
              f"exacte ({int(clk_hz)} Hz) dans profiles.py et modem_tunnel.")


def main() -> None:
    ap = argparse.ArgumentParser(description="Calibration de l'horloge SIM.")
    ap.add_argument("--measured", type=float, help="Fréquence mesurée en Hz (ou MHz si < 100).")
    ap.add_argument("--list", action="store_true", help="Lister les horloges connues.")
    args = ap.parse_args()

    if args.list or args.measured is None:
        print("Horloges connues (Hz) :")
        for k, v in KNOWN.items():
            print(f"  {k:<9} {v:>10,}  ({v/1e6:.3f} MHz)")
        if args.measured is None:
            print("\nFournir --measured <Hz> pour la conversion.")
            return

    clk = args.measured
    if clk < 100:  # saisi en MHz
        clk *= 1e6
    report(clk)


if __name__ == "__main__":
    main()
