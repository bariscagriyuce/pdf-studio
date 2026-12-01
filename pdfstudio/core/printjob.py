"""Yazdırma işine giden CUPS seçenekleri (Linux).

Qt'nin yazdırma penceresinde "Renkli" seçmek yalnızca QPrinter'ın renk
kipini değiştirir; CUPS'a giden işte sürücünün varsayılanı (çoğu Epson
sürücüsünde ``ColorModel=Gray``) ve sunucunun ``print-color-mode=monochrome``
varsayılanı kalır, çıktı gri basılır. Burada seçilen renk kipi CUPS'a açıkça
bildirilir.
"""
from __future__ import annotations

import re
import shutil
import subprocess

_GRAY_WORDS = ("gray", "grey", "mono", "black", "kgray", "bw")


def parse_color_choices(lpoptions_l: str) -> tuple[str | None, str | None]:
    """``lpoptions -p YAZICI -l`` çıktısından ColorModel'in renkli ve gri
    seçeneklerini bulur → (renkli, gri). Seçenek yoksa ``None``."""
    for line in lpoptions_l.splitlines():
        m = re.match(r"\s*ColorModel/[^:]*:\s*(.*)$", line)
        if not m:
            continue
        choices = [c.lstrip("*") for c in m.group(1).split()]
        gray = next((c for c in choices if c.lower().startswith(_GRAY_WORDS)), None)
        color = next((c for c in choices if not c.lower().startswith(_GRAY_WORDS)), None)
        return color, gray
    return None, None


def _lpoptions(printer_name: str) -> str:
    exe = shutil.which("lpoptions")
    if not exe or not printer_name:
        return ""
    try:
        r = subprocess.run([exe, "-p", printer_name, "-l"], capture_output=True,
                           text=True, timeout=5)
        return r.stdout if r.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def job_options(printer_name: str, color: bool, reversed_in_app: bool) -> dict[str, str]:
    """İşe eklenecek CUPS seçenekleri."""
    name = (printer_name or "").split("/")[0]
    opts = {"print-color-mode": "color" if color else "monochrome"}
    color_choice, gray_choice = parse_color_choices(_lpoptions(name))
    choice = color_choice if color else gray_choice
    if choice:
        opts["ColorModel"] = choice
    if reversed_in_app:
        # Sıra uygulamada ters çevrildi; CUPS bir daha çevirmesin.
        opts["outputorder"] = "normal"
    return opts


def merge(existing: list[str] | None, extra: dict[str, str]) -> list[str]:
    """Qt'nin [ad, değer, ad, değer, …] listesine seçenekleri ekler; aynı
    adlı eski değerleri atar."""
    items = list(existing or [])
    pairs = [(items[i], items[i + 1]) for i in range(0, len(items) - 1, 2)]
    lower = {k.lower() for k in extra}
    out: list[str] = []
    for k, v in pairs:
        if k.lower() not in lower:
            out += [k, v]
    for k, v in extra.items():
        out += [k, v]
    return out
