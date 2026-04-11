import pytest
from PIL import Image, ImageDraw, ImageFont
from video import (
    _word_wrap, _calculate_duration, calc_subtitle_height,
    render_subtitle, apply_transitions, FONT_SIZE_PRESETS, FONT_PATH,
)


class TestFontSizePresets:
    def test_all_presets_exist(self):
        assert "small" in FONT_SIZE_PRESETS
        assert "medium" in FONT_SIZE_PRESETS
        assert "large" in FONT_SIZE_PRESETS

    def test_small_is_smallest(self):
        assert FONT_SIZE_PRESETS["small"] < FONT_SIZE_PRESETS["medium"] < FONT_SIZE_PRESETS["large"]

    def test_values(self):
        assert FONT_SIZE_PRESETS["small"] == 42
        assert FONT_SIZE_PRESETS["medium"] == 56
        assert FONT_SIZE_PRESETS["large"] == 72


class TestWordWrap:
    def _make_draw(self):
        img = Image.new("RGBA", (1, 1))
        return ImageDraw.Draw(img)

    def _get_font(self):
        try:
            return ImageFont.truetype(FONT_PATH, 42)
        except OSError:
            return ImageFont.load_default()

    def test_short_text_single_line(self):
        draw = self._make_draw()
        font = self._get_font()
        lines = _word_wrap(draw, "Hello", font, 1000)
        assert lines == ["Hello"]

    def test_long_text_wraps(self):
        draw = self._make_draw()
        font = self._get_font()
        text = "This is a very long subtitle text that should definitely wrap across multiple lines"
        lines = _word_wrap(draw, text, font, 400)
        assert len(lines) > 1

    def test_explicit_line_breaks(self):
        draw = self._make_draw()
        font = self._get_font()
        text = "Line one\nLine two\nLine three"
        lines = _word_wrap(draw, text, font, 1000)
        assert len(lines) == 3
        assert lines[0] == "Line one"
        assert lines[1] == "Line two"
        assert lines[2] == "Line three"

    def test_empty_text(self):
        draw = self._make_draw()
        font = self._get_font()
        lines = _word_wrap(draw, "", font, 1000)
        assert lines == [""]

    def test_explicit_break_with_wrap(self):
        draw = self._make_draw()
        font = self._get_font()
        text = "Short\nThis is a much longer second line that might need to wrap"
        lines = _word_wrap(draw, text, font, 300)
        assert lines[0] == "Short"
        assert len(lines) >= 2


class TestCalculateDuration:
    def test_manual_override(self):
        slide = {"duration": 5.0}
        tts = {"audio_duration": 0.0}
        assert _calculate_duration(slide, tts, "image", "") == 5.0

    def test_manual_extended_by_tts(self):
        slide = {"duration": 2.0}
        tts = {"audio_duration": 4.0}
        # Manual is shorter than TTS, so use exact TTS duration
        result = _calculate_duration(slide, tts, "image", "")
        assert result == 4.0

    def test_tts_auto_duration(self):
        slide = {"duration": None}
        tts = {"audio_duration": 3.0}
        result = _calculate_duration(slide, tts, "image", "")
        assert result == 3.0  # exact tts duration, no padding

    def test_fallback_duration(self):
        from video import FALLBACK_DURATION
        slide = {"duration": None}
        tts = {"audio_duration": 0.0}
        result = _calculate_duration(slide, tts, "image", "")
        assert result == FALLBACK_DURATION

    def test_no_duration_no_tts(self):
        from video import FALLBACK_DURATION
        slide = {}
        tts = {"audio_duration": 0.0}
        result = _calculate_duration(slide, tts, "image", "")
        assert result == FALLBACK_DURATION


class TestCalcSubtitleHeight:
    def test_empty_text_returns_zero(self):
        assert calc_subtitle_height("", 1080, 42) == 0

    def test_whitespace_returns_zero(self):
        assert calc_subtitle_height("   ", 1080, 42) == 0

    def test_single_line_returns_positive(self):
        h = calc_subtitle_height("Hello world", 1080, 42)
        assert h > 0

    def test_larger_font_is_taller(self):
        h_small = calc_subtitle_height("Test", 1080, 42)
        h_large = calc_subtitle_height("Test", 1080, 72)
        assert h_large > h_small

    def test_multiline_is_taller(self):
        h_single = calc_subtitle_height("One line", 1080, 42)
        h_multi = calc_subtitle_height("Line one\nLine two\nLine three", 1080, 42)
        assert h_multi > h_single


class TestRenderSubtitle:
    def test_returns_rgba_image(self):
        img = render_subtitle("Test", 1080, 1920, 42, "#FFFFFF", True)
        assert img.mode == "RGBA"
        assert img.size == (1080, 1920)

    def test_empty_text_is_transparent(self):
        img = render_subtitle("", 1080, 1920, 42, "#FFFFFF", True)
        # Empty text should still return an image (with no visible content)
        assert img.size == (1080, 1920)

    def test_position_bottom(self):
        img = render_subtitle("Test", 1080, 1920, 42, "#FFFFFF", True, position="bottom")
        assert img.size == (1080, 1920)

    def test_position_top(self):
        img = render_subtitle("Test", 1080, 1920, 42, "#FFFFFF", True, position="top")
        assert img.size == (1080, 1920)

    def test_position_center(self):
        img = render_subtitle("Test", 1080, 1920, 42, "#FFFFFF", True, position="center")
        assert img.size == (1080, 1920)

    def test_stroke_disabled(self):
        img = render_subtitle("Test", 1080, 1920, 42, "#FFFFFF", False)
        assert img.size == (1080, 1920)

    def test_gold_color(self):
        img = render_subtitle("Test", 1080, 1920, 42, "#FFD700", True)
        assert img.size == (1080, 1920)


class TestApplyTransitions:
    def test_none_returns_same_clips(self):
        clips = ["clip1", "clip2", "clip3"]
        result = apply_transitions(clips, "none")
        assert result == clips

    def test_single_clip_unchanged(self):
        clips = ["clip1"]
        result = apply_transitions(clips, "none")
        assert result == ["clip1"]

    def test_empty_clips(self):
        result = apply_transitions([], "none")
        assert result == []

    def test_unknown_transition_returns_clips(self):
        clips = ["a", "b"]
        result = apply_transitions(clips, "unknown_future_transition")
        assert result == clips
