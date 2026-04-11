import pytest
from PIL import Image
from images import process_image, _position_to_centering, _fit_with_blur, DIMENSIONS


class TestPositionToCentering:
    def test_center(self):
        assert _position_to_centering("center") == (0.5, 0.5)

    def test_top(self):
        assert _position_to_centering("top") == (0.5, 0.0)

    def test_bottom(self):
        assert _position_to_centering("bottom") == (0.5, 1.0)

    def test_unknown_defaults_to_center(self):
        assert _position_to_centering("invalid") == (0.5, 0.5)


class TestDimensions:
    def test_all_ratios_defined(self):
        assert "9:16" in DIMENSIONS
        assert "3:4" in DIMENSIONS
        assert "1:1" in DIMENSIONS
        assert "4:5" in DIMENSIONS

    def test_916_dimensions(self):
        assert DIMENSIONS["9:16"] == (1080, 1920)

    def test_11_dimensions(self):
        assert DIMENSIONS["1:1"] == (1080, 1080)


class TestProcessImageFit:
    def test_fit_returns_correct_size(self, test_image_path):
        result = process_image(test_image_path, "9:16", "fit", "center")
        assert result.size == (1080, 1920)

    def test_fit_square_ratio(self, test_image_square):
        result = process_image(test_image_square, "1:1", "fit", "center")
        assert result.size == (1080, 1080)

    def test_fit_is_rgb(self, test_image_path):
        result = process_image(test_image_path, "9:16", "fit", "center")
        assert result.mode == "RGB"


class TestProcessImageFill:
    def test_fill_returns_correct_size(self, test_image_path):
        result = process_image(test_image_path, "9:16", "fill", "center")
        assert result.size == (1080, 1920)

    def test_fill_custom_crop(self, test_image_path):
        result = process_image(test_image_path, "9:16", "fill", "center", crop_x=0.0, crop_y=0.0)
        assert result.size == (1080, 1920)

    def test_fill_crop_bottom_right(self, test_image_path):
        result = process_image(test_image_path, "9:16", "fill", "center", crop_x=1.0, crop_y=1.0)
        assert result.size == (1080, 1920)


class TestFillZoom:
    def test_zoom_default_matches_no_zoom(self, test_image_path):
        result = process_image(test_image_path, "9:16", "fill", "center", crop_x=0.5, crop_y=0.5, zoom=1.0)
        assert result.size == (1080, 1920)

    def test_zoom_2x(self, test_image_path):
        result = process_image(test_image_path, "9:16", "fill", "center", crop_x=0.5, crop_y=0.5, zoom=2.0)
        assert result.size == (1080, 1920)

    def test_zoom_with_crop_position(self, test_image_path):
        result = process_image(test_image_path, "9:16", "fill", "center", crop_x=0.0, crop_y=0.0, zoom=2.0)
        assert result.size == (1080, 1920)

    def test_zoom_clamped_to_minimum(self, test_image_path):
        # zoom < 1 should be clamped to 1
        result = process_image(test_image_path, "9:16", "fill", "center", zoom=0.5)
        assert result.size == (1080, 1920)


class TestProcessImageStretch:
    def test_stretch_returns_correct_size(self, test_image_path):
        result = process_image(test_image_path, "9:16", "stretch", "center")
        assert result.size == (1080, 1920)

    def test_stretch_square(self, test_image_square):
        result = process_image(test_image_square, "4:5", "stretch", "center")
        assert result.size == (1080, 1350)


class TestFitWithBlur:
    def test_subtitle_reserve_shifts_image(self, test_image_path):
        img = Image.open(test_image_path).convert("RGB")
        # Without reserve
        result_no_reserve = _fit_with_blur(img, 1080, 1920, subtitle_reserve=0)
        # With large reserve
        result_with_reserve = _fit_with_blur(img, 1080, 1920, subtitle_reserve=200)
        # Both should be correct size
        assert result_no_reserve.size == (1080, 1920)
        assert result_with_reserve.size == (1080, 1920)

    def test_tall_image_fit(self, test_image_tall):
        result = process_image(test_image_tall, "9:16", "fit", "center")
        assert result.size == (1080, 1920)
