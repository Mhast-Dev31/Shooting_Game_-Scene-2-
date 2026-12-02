"""Prepare tightly cropped transparent game sprites in assets/ from raw_photos/."""

from pathlib import Path

import pygame


ROOT = Path(__file__).resolve().parent
RAW_DIR = ROOT / "raw_photos"
ASSETS = ROOT / "assets"

SPRITE_NAMES = (
    "karen_idle.png",
    "karen_shoot.png",
    "karen_walk1.png",
    "karen_walk2.png",
    "ryza_boss.png",
    "gun_gauge.png",
    "mag_single.png",
    "mag_double.png",
    "shield.png",
    "bg_pycharm.png",
)

PHOTO_JOBS = (
    ("photo_2026-11-24_16-23-48 (2).jpg", "karen_idle.png", None),
    ("photo_2026-11-24_16-23-48.jpg", "karen_shoot.png", None),
    ("photo_2026-11-24_16-23-49 (2).jpg", "karen_walk1.png", "photo_2026-11-24_16-23-49.jpg"),
    ("photo_2026-11-24_16-23-50.jpg", "karen_walk2.png", None),
    ("912199365_1574391657825660_4498322059863111211_n.jpg", "ryza_boss.png", None),
    ("bb6fcf96-97f4-4829-a59f-8e358f793c52.jpg", "gun_gauge.png", None),
    ("1110c302-4cb5-44d9-bb2f-3cf660799db2.jpg", "mag_single.png", None),
    ("5d992f2d-799c-48d6-be4f-95513f193e01.jpg", "mag_double.png", None),
)


def _crop_to_alpha(surface: pygame.Surface, min_alpha: int = 16) -> pygame.Surface:
    """Crop a transparent surface tightly to pixels above min_alpha."""
    mask = pygame.mask.from_surface(surface, min_alpha)
    rects = mask.get_bounding_rects()
    if not rects:
        return surface.copy()
    bounds = rects[0].unionall(rects[1:])
    cropped = pygame.Surface(bounds.size, pygame.SRCALPHA)
    cropped.blit(surface, (0, 0), bounds)
    return cropped


def _scale_to_max(surface: pygame.Surface, max_width: int, max_height: int) -> pygame.Surface:
    w, h = surface.get_size()
    if w <= max_width and h <= max_height:
        return surface
    scale = min(max_width / w, max_height / h)
    new_size = (max(1, round(w * scale)), max(1, round(h * scale)))
    return pygame.transform.smoothscale(surface, new_size)


def prepare_png_sprite(source: Path, destination: Path) -> None:
    surface = pygame.image.load(str(source))
    if destination.name == "bg_pycharm.png":
        prepared = pygame.transform.smoothscale(surface, (1280, 720))
    else:
        prepared = _crop_to_alpha(surface)
        if destination.name == "gun_gauge.png":
            # Rotate counter-clockwise so the barrel sits horizontally for the HUD gauge.
            prepared = pygame.transform.rotozoom(prepared, 24, 1.0)
            prepared = _crop_to_alpha(prepared)
        prepared = _scale_to_max(prepared, 768, 768)

    destination.parent.mkdir(parents=True, exist_ok=True)
    pygame.image.save(prepared, str(destination))
    print(f"Created {destination.relative_to(ROOT)} ({prepared.get_width()}x{prepared.get_height()})")


def prepare_raw_jpg(source: Path, destination: Path) -> None:
    from PIL import Image
    from rembg import remove

    with Image.open(source) as image:
        image = image.convert("RGB")
        if destination.name == "ryza_boss.png":
            width, height = image.size
            image = image.crop(
                (int(width * 0.31), int(height * 0.33), int(width * 0.69), int(height))
            )

        result = remove(image).convert("RGBA")
        bounds = result.getchannel("A").getbbox()
        if bounds:
            result = result.crop(bounds)
        if destination.name == "gun_gauge.png":
            result = result.rotate(24, resample=Image.Resampling.BICUBIC, expand=True)
            rotated_bounds = result.getchannel("A").getbbox()
            if rotated_bounds:
                result = result.crop(rotated_bounds)

        destination.parent.mkdir(parents=True, exist_ok=True)
        result.save(destination, "PNG")
        print(f"Created {destination.relative_to(ROOT)}")


def main() -> None:
    pygame.init()
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS.mkdir(parents=True, exist_ok=True)

    processed = set()
    for name in SPRITE_NAMES:
        png_source = RAW_DIR / name
        if not png_source.is_file() and name == "shield.png":
            candidates = sorted(
                p for p in RAW_DIR.iterdir()
                if p.is_file() and "shield" in p.stem.lower() and p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")
            )
            if candidates:
                png_source = candidates[0]
        if png_source.is_file():
            try:
                if png_source.suffix.lower() == ".png":
                    prepare_png_sprite(png_source, ASSETS / name)
                else:
                    prepare_raw_jpg(png_source, ASSETS / name)
                processed.add(name)
            except (ImportError, pygame.error, OSError, ValueError, RuntimeError) as exc:
                print(f"Could not process {png_source.relative_to(ROOT)}: {exc}")

    for primary, output_name, fallback in PHOTO_JOBS:
        if output_name in processed:
            continue
        source = RAW_DIR / primary
        if not source.is_file() and fallback:
            source = RAW_DIR / fallback
        if not source.is_file():
            print(f"Skipping missing photo: {source.relative_to(ROOT)}")
            continue
        try:
            prepare_raw_jpg(source, ASSETS / output_name)
        except (ImportError, OSError, ValueError, RuntimeError) as exc:
            print(f"Could not process {source.relative_to(ROOT)}: {exc}")

    pygame.quit()


if __name__ == "__main__":
    main()
