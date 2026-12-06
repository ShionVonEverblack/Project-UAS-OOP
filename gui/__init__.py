"""Package antarmuka grafis (GUI Tkinter) aplikasi BagBugBag (Tugas Ibnu — Muhammad Ibnu Reza)."""

from .app import BagBugBagApp, jalankan_gui
from .tab_deck import TabDeck
from .tab_stats import TabStats
from .tab_study import TabStudy

__all__ = [
    "BagBugBagApp",
    "TabDeck",
    "TabStats",
    "TabStudy",
    "jalankan_gui",
]
