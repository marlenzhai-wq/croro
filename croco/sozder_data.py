# -*- coding: utf-8 -*-
"""Негізгі сөздік: әр жолға бір сөз (немесе тұрақты тіркес). # жолдары елемейді."""

import os

_PATH = os.path.join(os.path.dirname(__file__), "words_base.txt")

if not os.path.isfile(_PATH):
    raise FileNotFoundError(
        "words_base.txt табылмады. Файлды жоба қалтасына қойыңыз немесе толтырыңыз."
    )

with open(_PATH, encoding="utf-8") as _f:
    SOZDER = [ln.strip() for ln in _f if ln.strip() and not ln.strip().startswith("#")]
