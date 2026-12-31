"""small.py FILE.png|bmp [WIDTH]: a smaller copy to look at: out/small.png"""
import sys, pathlib
from PIL import Image
i = Image.open(sys.argv[1]).convert("RGB"); w = int(sys.argv[2]) if len(sys.argv) > 2 else 900
i.resize((w, i.height * w // i.width), Image.LANCZOS).save(pathlib.Path(__file__).resolve().parents[1] / "out/small.png", optimize=True)
