import pytest
from pydantic import ValidationError
from models import (
    SlideMetadata, GenerateSettings, GenerateRequest,
    TaskStatus, PreviewRequest, PreviewSlide, PreviewResponse,
)


class TestSlideMetadata:
    def test_defaults(self):
        s = SlideMetadata()
        assert s.subtitle == ""
        assert s.duration is None
        assert s.fit_mode == "fit"
        assert s.position == "center"
        assert s.media_type == "image"
        assert s.image_url is None
        assert s.image_query is None
        assert s.crop_x == 0.5
        assert s.crop_y == 0.5

    def test_custom_values(self):
        s = SlideMetadata(
            subtitle="Hello", duration=3.5, fit_mode="fill",
            position="top", crop_x=0.2, crop_y=0.8,
        )
        assert s.subtitle == "Hello"
        assert s.duration == 3.5
        assert s.fit_mode == "fill"
        assert s.crop_x == 0.2
        assert s.crop_y == 0.8

    def test_optional_image_fields(self):
        s = SlideMetadata(image_url="https://example.com/img.jpg", image_query="test")
        assert s.image_url == "https://example.com/img.jpg"
        assert s.image_query == "test"


class TestGenerateSettings:
    def test_defaults(self):
        s = GenerateSettings()
        assert s.aspect_ratio == "9:16"
        assert s.default_duration == 5.0
        assert s.font_size == "large"
        assert s.font_color == "#FFD700"
        assert s.stroke_enabled is True
        assert s.tts_enabled is True
        assert s.tts_voice == "pt-BR-FranciscaNeural"
        assert s.transition == "none"

    def test_custom_values(self):
        s = GenerateSettings(aspect_ratio="1:1", font_size="small", font_color="#FFFFFF")
        assert s.aspect_ratio == "1:1"
        assert s.font_size == "small"
        assert s.font_color == "#FFFFFF"


class TestGenerateRequest:
    def test_with_slides_and_settings(self):
        r = GenerateRequest(
            slides=[SlideMetadata(subtitle="Test")],
            settings=GenerateSettings(),
        )
        assert len(r.slides) == 1
        assert r.slides[0].subtitle == "Test"
        assert r.settings.aspect_ratio == "9:16"

    def test_empty_slides(self):
        r = GenerateRequest(slides=[], settings=GenerateSettings())
        assert len(r.slides) == 0


class TestTaskStatus:
    def test_defaults(self):
        t = TaskStatus(task_id="abc-123")
        assert t.task_id == "abc-123"
        assert t.status == "queued"
        assert t.progress == 0
        assert t.error is None

    def test_done_status(self):
        t = TaskStatus(task_id="x", status="done", progress=100)
        assert t.status == "done"
        assert t.progress == 100

    def test_error_status(self):
        t = TaskStatus(task_id="x", status="error", error="Something failed")
        assert t.error == "Something failed"


class TestPreviewModels:
    def test_preview_request(self):
        r = PreviewRequest(prompt="make a reel about cars")
        assert r.prompt == "make a reel about cars"

    def test_preview_slide_defaults(self):
        s = PreviewSlide(subtitle="Test")
        assert s.subtitle == "Test"
        assert s.image_url is None
        assert s.image_urls == []
        assert s.image_query == ""

    def test_preview_slide_with_images(self):
        s = PreviewSlide(
            subtitle="Test",
            image_url="https://a.com/1.jpg",
            image_urls=["https://a.com/1.jpg", "https://a.com/2.jpg"],
            image_query="cars",
        )
        assert len(s.image_urls) == 2

    def test_preview_response(self):
        r = PreviewResponse(
            title="My Reel",
            slides=[PreviewSlide(subtitle="Slide 1")],
        )
        assert r.title == "My Reel"
        assert len(r.slides) == 1
