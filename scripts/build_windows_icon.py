"""Generate Windows multi-resolution ICO from the original NIM Studio art.

Run with Pillow installed:
    python scripts/build_windows_icon.py
This is raster resampling only; source artwork is not modified.
"""
from pathlib import Path
from PIL import Image, ImageFilter

ASSETS = Path(__file__).resolve().parents[1] / "src" / "nim_studio" / "assets"
SIZES = (16, 20, 24, 32, 40, 48, 64, 96, 128, 256)


def build_icon(source=ASSETS / "NIMicon.png", target=ASSETS / "NIMicon-windows.ico"):
    with Image.open(source) as image:
        original = image.convert("RGBA")
    frames = []
    for size in SIZES:
        frame = original.resize((size, size), Image.Resampling.LANCZOS)
        if size <= 48:
            # Small-scale unsharp mask restores fine lines lost during downsampling.
            # Preserve the alpha channel so the original circular silhouette remains.
            rgb = frame.convert("RGB").filter(ImageFilter.UnsharpMask(
                radius=0.65, percent=135, threshold=2
            ))
            rgb.putalpha(frame.getchannel("A"))
            frame = rgb
        frames.append(frame)
    frames[-1].save(target, format="ICO", sizes=[(n, n) for n in SIZES],
                    append_images=frames[:-1])
    with Image.open(target) as ico:
        if set(ico.ico.sizes()) != {(n, n) for n in SIZES}:
            raise RuntimeError("The generated ICO is missing one or more requested sizes.")


if __name__ == "__main__":
    build_icon()
