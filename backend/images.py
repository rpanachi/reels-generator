from PIL import Image, ImageOps, ImageFilter
import pillow_heif

pillow_heif.register_heif_opener()

DIMENSIONS = {
    "9:16": (1080, 1920),
    "3:4": (1080, 1440),
    "1:1": (1080, 1080),
    "4:5": (1080, 1350),
}


def process_image(image_path: str, aspect_ratio: str, fit_mode: str, position: str) -> Image.Image:
    target_w, target_h = DIMENSIONS[aspect_ratio]
    img = Image.open(image_path).convert("RGB")

    if fit_mode == "fill":
        centering = _position_to_centering(position)
        return ImageOps.fit(img, (target_w, target_h), method=Image.LANCZOS, centering=centering)

    if fit_mode == "stretch":
        return img.resize((target_w, target_h), Image.LANCZOS)

    # Default: "fit" — contain image with blurred background
    return _fit_with_blur(img, target_w, target_h)


def _fit_with_blur(img: Image.Image, target_w: int, target_h: int) -> Image.Image:
    # Create blurred background
    bg = ImageOps.fit(img, (target_w, target_h), method=Image.LANCZOS)
    bg = bg.filter(ImageFilter.GaussianBlur(radius=30))
    bg = bg.point(lambda p: int(p * 0.5))  # darken

    # Contain the sharp image
    contained = ImageOps.contain(img, (target_w, target_h), method=Image.LANCZOS)

    # Center paste
    x = (target_w - contained.width) // 2
    y = (target_h - contained.height) // 2
    bg.paste(contained, (x, y))
    return bg


def _position_to_centering(position: str) -> tuple[float, float]:
    return {
        "center": (0.5, 0.5),
        "top": (0.5, 0.0),
        "bottom": (0.5, 1.0),
    }.get(position, (0.5, 0.5))
