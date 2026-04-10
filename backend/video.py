import os
from PIL import Image, ImageDraw, ImageFont
from moviepy import (
    ImageClip,
    VideoFileClip,
    AudioFileClip,
    CompositeVideoClip,
    concatenate_videoclips,
)

from images import DIMENSIONS

FONT_DIR = os.path.join(os.path.dirname(__file__), "fonts")
FONT_PATH = os.path.join(FONT_DIR, "Roboto-Bold.ttf")

FONT_SIZE_PRESETS = {
    "small": 42,
    "medium": 56,
    "large": 72,
}


def compose_video(
    media_paths: list[str],
    slides_metadata: list[dict],
    tts_results: list[dict],
    settings: dict,
    temp_dir: str,
    progress_callback=None,
) -> str:
    """Compose final video from processed images/videos, subtitles, and TTS audio."""
    aspect_ratio = settings["aspect_ratio"]
    target_w, target_h = DIMENSIONS[aspect_ratio]
    default_duration = settings["default_duration"]
    font_size_key = settings["font_size"]
    font_size = FONT_SIZE_PRESETS.get(font_size_key, FONT_SIZE_PRESETS["small"])
    font_color = settings["font_color"]
    stroke_enabled = settings["stroke_enabled"]
    transition = settings.get("transition", "none")
    total = len(media_paths)

    clips = []
    for i, media_path in enumerate(media_paths):
        slide = slides_metadata[i]
        tts = tts_results[i]
        media_type = slide.get("media_type", "image")

        # Calculate duration
        duration = _calculate_duration(
            slide, tts, default_duration, media_type, media_path
        )

        # Create base clip
        if media_type == "video":
            base_clip = _create_video_clip(media_path, target_w, target_h, duration)
        else:
            base_clip = ImageClip(media_path).with_duration(duration)

        # Add subtitle overlay
        subtitle = slide.get("subtitle", "")
        if subtitle.strip():
            subtitle_pos = slide.get("position", "bottom")
            subtitle_img = render_subtitle(
                subtitle, target_w, target_h, font_size, font_color, stroke_enabled, subtitle_pos
            )
            sub_path = os.path.join(temp_dir, f"subtitle_{i}.png")
            subtitle_img.save(sub_path)
            sub_clip = ImageClip(sub_path).with_duration(duration)
            base_clip = CompositeVideoClip([base_clip, sub_clip])

        # Attach TTS audio
        if tts["audio_path"] and os.path.exists(tts["audio_path"]):
            audio = AudioFileClip(tts["audio_path"])
            base_clip = base_clip.with_audio(audio)

        clips.append(base_clip)

        if progress_callback:
            progress_callback(int((i + 1) / total * 70))

    # Apply transitions between clips
    final_clips = apply_transitions(clips, transition)

    # Concatenate
    final = concatenate_videoclips(final_clips, method="compose")

    if progress_callback:
        progress_callback(80)

    # Write output
    output_path = os.path.join(temp_dir, "output.mp4")
    final.write_videofile(
        output_path,
        fps=30,
        codec="libx264",
        audio_codec="aac",
        preset="medium",
        bitrate="8000k",
        logger=None,
    )

    # Cleanup
    for clip in clips:
        clip.close()
    final.close()

    if progress_callback:
        progress_callback(100)

    return output_path


def _calculate_duration(
    slide: dict, tts: dict, default_duration: float, media_type: str, media_path: str
) -> float:
    """Calculate slide duration based on TTS, manual override, or default."""
    manual = slide.get("duration")
    tts_duration = tts.get("audio_duration", 0.0)

    if manual and manual > 0:
        return max(manual, tts_duration + 0.3) if tts_duration > 0 else manual

    if tts_duration > 0:
        return tts_duration + 0.5

    if media_type == "video":
        try:
            with VideoFileClip(media_path) as vc:
                return vc.duration
        except Exception:
            pass

    return default_duration


def _create_video_clip(
    path: str, target_w: int, target_h: int, duration: float
) -> VideoFileClip:
    """Create a resized, muted video clip trimmed to duration."""
    clip = VideoFileClip(path).without_audio()
    clip = clip.resized((target_w, target_h))

    if clip.duration > duration:
        clip = clip.subclipped(0, duration)
    elif clip.duration < duration:
        # Loop the video to fill duration
        loops = int(duration / clip.duration) + 1
        from moviepy import concatenate_videoclips as concat
        clip = concat([clip] * loops).subclipped(0, duration)

    return clip


def calc_subtitle_height(text: str, width: int, font_size: int) -> int:
    """Calculate the height a subtitle would occupy, without rendering it."""
    if not text or not text.strip():
        return 0

    img = Image.new("RGBA", (1, 1))
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype(FONT_PATH, font_size)
    except OSError:
        font = ImageFont.load_default()

    max_text_width = int(width * 0.88)
    lines = _word_wrap(draw, text, font, max_text_width)
    wrapped_text = "\n".join(lines)
    bbox = draw.multiline_textbbox((0, 0), wrapped_text, font=font, spacing=8)
    return bbox[3] - bbox[1]


def render_subtitle(
    text: str,
    width: int,
    height: int,
    font_size: int,
    font_color: str,
    stroke_enabled: bool,
    position: str = "center",
) -> Image.Image:
    """Render subtitle text as a transparent PNG overlay.
    Position controls vertical placement: center, top, bottom."""
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    try:
        font = ImageFont.truetype(FONT_PATH, font_size)
    except OSError:
        font = ImageFont.load_default()

    # Word wrap — respecting explicit \n line breaks
    max_text_width = int(width * 0.88)
    lines = _word_wrap(draw, text, font, max_text_width)
    wrapped_text = "\n".join(lines)

    bbox = draw.multiline_textbbox((0, 0), wrapped_text, font=font, spacing=8, align="center")
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]

    x = (width - text_w) // 2

    # Vertical position based on position parameter
    safe_top = 200
    safe_bottom = height - 320

    if position == "top":
        y = safe_top + 20
    elif position == "center":
        y = safe_top + (safe_bottom - safe_top - text_h) // 2
    else:  # bottom (default legacy behavior)
        y = safe_bottom - text_h

    # Draw text with stroke for readability
    stroke_width = max(2, font_size // 14) if stroke_enabled else 0
    stroke_color = "#000000"

    draw.multiline_text(
        (x, y),
        wrapped_text,
        font=font,
        fill=font_color,
        spacing=8,
        align="center",
        stroke_width=stroke_width,
        stroke_fill=stroke_color,
    )

    return img


def _word_wrap(draw: ImageDraw.ImageDraw, text: str, font, max_width: int) -> list[str]:
    """Wrap text into lines that fit within max_width.
    Respects explicit line breaks (\\n) in the input text."""
    lines = []

    # Split on explicit line breaks first
    for paragraph in text.split("\n"):
        words = paragraph.split()
        if not words:
            lines.append("")
            continue

        current_line = []
        for word in words:
            test_line = " ".join(current_line + [word])
            bbox = draw.textbbox((0, 0), test_line, font=font)
            if bbox[2] - bbox[0] <= max_width:
                current_line.append(word)
            else:
                if current_line:
                    lines.append(" ".join(current_line))
                current_line = [word]

        if current_line:
            lines.append(" ".join(current_line))

    return lines or [""]


def apply_transitions(
    clips: list, transition_type: str, duration: float = 0.5
) -> list:
    """Apply transitions between clips. Currently only 'none' is implemented.

    Hook point for future transitions: fade, slide-left, slide-right, zoom, etc.
    Each transition should overlap the end of clip_a with the start of clip_b
    by `duration` seconds.
    """
    if transition_type == "none" or len(clips) < 2:
        return clips

    # Future: implement transitions here
    # Example for fade:
    # if transition_type == "fade":
    #     result = [clips[0]]
    #     for i in range(1, len(clips)):
    #         result[-1] = result[-1].crossfadeout(duration)
    #         clips[i] = clips[i].crossfadein(duration)
    #         result.append(clips[i])
    #     return result

    return clips
