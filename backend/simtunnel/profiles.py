"""Registre extensible de profils de modems et d'adaptateurs SIM.

Un « profil de modem » décrit tout ce que la plateforme et le tunnel ont besoin
de savoir pour piloter un module cellulaire donné : ses identifiants USB, la
fréquence d'horloge SIM à émuler, la méthode de coupure d'alimentation, et les
capacités (SMS, USSD, voix, data).

Un « adaptateur SIM » décrit le petit circuit physique inséré à la place de la
carte SIM, qui ramène les contacts I/O et RST vers le Raspberry Pi.

Pour ajouter un modem : copier un profil existant, ajuster les champs, et si
l'horloge SIM est inconnue la laisser à ``None`` puis la mesurer avec
``probe/calibrate_clock.py``.
"""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Optional


# --------------------------------------------------------------------------- #
# Profils de modems
# --------------------------------------------------------------------------- #

@dataclass
class ModemProfile:
    key: str                       # identifiant court et stable
    label: str                     # nom lisible
    vendor: str
    usb_ids: list[list[str]]       # [[vid, pid], ...] (hexa sans 0x)
    modem_clk_hz: Optional[int]    # horloge SIM à émuler ; None => à mesurer
    clk_tolerance: float = 0.04    # tolérance relative admise (~4 %)
    uart_dev: str = "/dev/ttyAMA2"
    power_method: str = "usb"      # "usb" (uhubctl) ou "gpio"
    power_gpios: list[int] = field(default_factory=list)  # BCM, si gpio
    offers_pps: bool = True        # le modem négocie-t-il un PPS (débit rapide) ?
    caps_sms: bool = True
    caps_ussd: bool = True
    caps_voice: bool = False
    caps_data: bool = True
    status: str = "experimental"   # "tested" | "experimental" | "generic"
    notes: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


# Référence : valeurs d'horloge mesurées dans le papier MobileAtlas et codées
# dans mobileatlas/probe/tunnel/modem_tunnel.py (get_modem_clk).
_PROFILES: list[ModemProfile] = [
    ModemProfile(
        key="quectel-eg25g",
        label="Quectel EG25-G (LTE Cat-4)",
        vendor="Quectel",
        usb_ids=[["2c7c", "0125"]],
        modem_clk_hz=3_842_000,
        power_method="gpio",
        power_gpios=[26],  # mPCIe (Sixfab LTE Base HAT)
        caps_voice=True,
        status="tested",
        notes="Modem de référence du probe 4G MobileAtlas. Tunnel validé.",
    ),
    ModemProfile(
        key="quectel-rm520n",
        label="Quectel RM520N-GL (5G)",
        vendor="Quectel",
        usb_ids=[["2c7c", "0801"], ["2c7c", "0800"]],
        modem_clk_hz=4_800_000,
        power_method="gpio",
        power_gpios=[16, 26],  # M.2 (Sixfab 5G kit)
        caps_voice=False,
        status="tested",
        notes="Modem de référence du probe 5G MobileAtlas.",
    ),
    ModemProfile(
        key="simcom-sim7600e",
        label="SIMCom SIM7600E-H (LTE Cat-4)",
        vendor="SIMCom",
        usb_ids=[["1e0e", "9001"]],
        modem_clk_hz=3_842_000,  # mesurée dans le papier (modem « M3 »)
        caps_voice=True,
        status="experimental",
        notes="Testé dans le papier MobileAtlas (tunnel OK avec/sans PPS). "
              "Horloge mesurée 3,842 MHz, tolérance -4,1 %/+4,5 %.",
    ),
    ModemProfile(
        key="simcom-sim7600g",
        label="SIMCom SIM7600G-H (LTE Cat-4, global)",
        vendor="SIMCom",
        usb_ids=[["1e0e", "9001"], ["1e0e", "9011"]],
        modem_clk_hz=None,  # INCONNU : à mesurer avec probe/calibrate_clock.py
        caps_voice=True,
        status="experimental",
        notes="Jamais testé par MobileAtlas. Interface USIM identique au E-H "
              "d'après les manuels SIMCom, mais horloge SIM non spécifiée : "
              "MESURER avant le premier tunnel. Démarrer avec le profil E-H "
              "(3,842 MHz) comme hypothèse si pas d'oscilloscope.",
    ),
    ModemProfile(
        key="simcom-generic",
        label="SIMCom générique (SIM7x00)",
        vendor="SIMCom",
        usb_ids=[["1e0e", "9001"]],
        modem_clk_hz=3_842_000,
        caps_voice=True,
        status="generic",
        notes="Repli pour les modules SIMCom non listés.",
    ),
    ModemProfile(
        key="huawei-generic",
        label="Huawei (ME909 et similaires)",
        vendor="Huawei",
        usb_ids=[["12d1", "15c1"]],
        modem_clk_hz=3_759_000,
        caps_voice=False,
        status="experimental",
        notes="Valeur d'horloge issue de MobileAtlas (get_modem_clk).",
    ),
    ModemProfile(
        key="telit-generic",
        label="Telit (LE910 et similaires)",
        vendor="Telit",
        usb_ids=[["1bc7", "1201"]],
        modem_clk_hz=3_250_000,
        caps_voice=False,
        status="experimental",
        notes="Valeur d'horloge issue de MobileAtlas (get_modem_clk).",
    ),
    ModemProfile(
        key="generic-measure",
        label="Générique — horloge à mesurer",
        vendor="—",
        usb_ids=[],
        modem_clk_hz=None,
        caps_sms=True,
        caps_ussd=True,
        caps_voice=False,
        status="generic",
        notes="Modem inconnu : détecté par ModemManager, horloge à calibrer. "
              "Point de départ pour ajouter un nouveau module.",
    ),
]

PROFILES: dict[str, ModemProfile] = {p.key: p for p in _PROFILES}


# --------------------------------------------------------------------------- #
# Adaptateurs SIM physiques (circuit inséré à la place de la carte)
# --------------------------------------------------------------------------- #

@dataclass
class SimAdapter:
    key: str
    label: str
    form_factor: str               # "nano" | "micro" | "standard"
    exposes: list[str]             # contacts ramenés vers le Pi
    rst_gpio: int = 5              # BCM, entrée RESET (défaut MobileAtlas)
    diode: str = "BAT41"           # diode Schottky I/O
    notes: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


_ADAPTERS: list[SimAdapter] = [
    SimAdapter(
        key="microsim-sniffer",
        label="PCB MobileAtlas (micro-SIM)",
        form_factor="micro",
        exposes=["IO", "RST", "GND"],
        notes="PCB KiCad officiel MobileAtlas (hardware/sim-adapter). "
              "Pour un porte-SIM standard (HAT Waveshare), ajouter un "
              "adaptateur plastique micro->standard.",
    ),
    SimAdapter(
        key="standard-flex",
        label="Rallonge SIM standard (flex) + carte à broches",
        form_factor="standard",
        exposes=["IO", "RST", "GND"],
        notes="Prolongateur de SIM au format standard, adapté au porte-SIM "
              "SMN-303 du Waveshare SIM7600X 4G HAT (B).",
    ),
    SimAdapter(
        key="nano-flex",
        label="Rallonge SIM nano (flex)",
        form_factor="nano",
        exposes=["IO", "RST", "GND"],
        notes="Pour les HAT à porte-SIM nano.",
    ),
    SimAdapter(
        key="solder-direct",
        label="Soudure directe sur le porte-SIM",
        form_factor="standard",
        exposes=["IO", "RST", "GND"],
        notes="Prototype MobileAtlas d'origine. Invasif : hors périmètre de "
              "l'audit, à n'envisager qu'en dernier recours.",
    ),
]

ADAPTERS: dict[str, SimAdapter] = {a.key: a for a in _ADAPTERS}


def profiles_payload() -> dict:
    """Payload JSON pour l'API /api/profiles."""
    return {
        "modems": [p.to_dict() for p in _PROFILES],
        "adapters": [a.to_dict() for a in _ADAPTERS],
    }
