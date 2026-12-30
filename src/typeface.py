import os
import sys
from pathlib import Path

AVENIR = "/System/Library/Fonts/Avenir Next.ttc"
_WINDOWS_FONTS = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"

# Avenir Next only ships with macOS. Segoe UI stands in for it on Windows.
SEGOE = {
    "Regular": str(_WINDOWS_FONTS / "segoeui.ttf"),
    "Medium": str(_WINDOWS_FONTS / "seguisb.ttf"),
    "Demi Bold": str(_WINDOWS_FONTS / "segoeuib.ttf"),
}
ON_WINDOWS = sys.platform == "win32"
FONT = SEGOE["Demi Bold"] if ON_WINDOWS else AVENIR
