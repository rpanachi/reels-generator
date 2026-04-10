from PIL import Image, ImageOps, ImageFilter
import pillow_heif

pillow_heif.register_heif_opener()

DIMENSIONS = {
    "9:16": (1080, 1920),
    "3:4": (1080, 1440),
    "1:1": (1080, 1080),
    "4:5": (1080, 1350),
}


def process_image(image_path: str, aspect_ratio: str, fit_mode: str, position: str, subtitle_reserve: int = 0, crop_x: float = 0.5, crop_y: float = 0.5) -> Image.Image:
    target_w, target_h = DIMENSIONS[aspect_ratio]
    img = Image.open(image_path).convert("RGB")

    if fit_mode == "fill":
        centering = (crop_x, crop_y)
        return ImageOps.fit(img, (target_w, target_h), method=Image.LANCZOS, centering=centering)

    if fit_mode == "stretch":
        return img.resize((target_w, target_h), Image.LANCZOS)

    # Default: "fit" — contain image with blurred background
    return _fit_with_blur(img, target_w, target_h, subtitle_reserve)


def _fit_with_blur(img: Image.Image, target_w: int, target_h: int, subtitle_reserve: int = 0) -> Image.Image:
    # Create blurred background
    bg = ImageOps.fit(img, (target_w, target_h), method=Image.LANCZOS)
    bg = bg.filter(ImageFilter.GaussianBlur(radius=30))
    bg = bg.point(lambda p: int(p * 0.5))  # darken

    # Safe zone: 200px from top, 320px from bottom (Instagram UI areas)
    safe_top = 200
    safe_bottom = 320
    safe_h = target_h - safe_top - safe_bottom

    # Contain the sharp image within the safe zone
    contained = ImageOps.contain(img, (target_w, safe_h), method=Image.LANCZOS)

    # Center within the safe zone by default
    x = (target_w - contained.width) // 2
    y = safe_top + (safe_h - contained.height) // 2

    # If subtitle would overlap the image, shift image up to clear it
    if subtitle_reserve > 0:
        subtitle_top = target_h - 320 - subtitle_reserve - 20  # 20px gap
        image_bottom = y + contained.height
        if image_bottom > subtitle_top:
            y = subtitle_top - contained.height
            # Don't go above the top safe zone
            y = max(safe_top, y)

    bg.paste(contained, (x, y))
    return bg


def _position_to_centering(position: str) -> tuple[float, float]:
    return {
        "center": (0.5, 0.5),
        "top": (0.5, 0.0),
        "bottom": (0.5, 1.0),
    }.get(position, (0.5, 0.5))
