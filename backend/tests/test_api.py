import io
import json
import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from fastapi.testclient import TestClient
from PIL import Image


@pytest.fixture
def client():
    from main import app
    return TestClient(app)


class TestStatusEndpoint:
    def test_not_found(self, client):
        resp = client.get("/api/status/nonexistent-id")
        assert resp.status_code == 404

    def test_existing_task(self, client):
        from main import tasks
        from models import TaskStatus

        tasks["test-123"] = TaskStatus(task_id="test-123", status="processing", progress=50)
        resp = client.get("/api/status/test-123")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "processing"
        assert data["progress"] == 50

        del tasks["test-123"]


class TestDownloadEndpoint:
    def test_not_found(self, client):
        resp = client.get("/api/download/nonexistent-id")
        assert resp.status_code == 404

    def test_not_ready(self, client):
        from main import tasks
        from models import TaskStatus

        tasks["test-dl"] = TaskStatus(task_id="test-dl", status="processing")
        resp = client.get("/api/download/test-dl")
        assert resp.status_code == 400

        del tasks["test-dl"]


class TestThumbnailEndpoint:
    def test_converts_image_to_jpeg(self, client):
        img = Image.new("RGB", (400, 300), "red")
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        buf.seek(0)

        resp = client.post(
            "/api/thumbnail",
            files={"file": ("test.png", buf, "image/png")},
        )
        assert resp.status_code == 200
        assert resp.headers["content-type"] == "image/jpeg"

        # Verify the response is a valid JPEG
        result = Image.open(io.BytesIO(resp.content))
        assert result.format == "JPEG"
        assert max(result.size) <= 200

    def test_rejects_invalid_file(self, client):
        resp = client.post(
            "/api/thumbnail",
            files={"file": ("test.txt", io.BytesIO(b"not an image"), "text/plain")},
        )
        assert resp.status_code == 400


class TestVoicesEndpoint:
    def test_returns_voices(self, client):
        mock_voices = [
            {"name": "pt-BR-FranciscaNeural", "locale": "pt-BR", "gender": "Female", "friendly_name": "Francisca"},
        ]

        with patch("main.list_voices", new_callable=AsyncMock, return_value=mock_voices):
            from main import _voices_cache
            import main
            main._voices_cache = None  # Reset cache

            resp = client.get("/api/voices")
            assert resp.status_code == 200
            data = resp.json()
            assert len(data) >= 1


class TestPreviewEndpoint:
    def test_returns_slides(self, client):
        mock_script = {
            "title": "Test Reel",
            "slides": [
                {"subtitle": "Slide 1", "image_query": "test"},
            ]
        }

        with patch("main.generate_script", new_callable=AsyncMock, return_value=mock_script), \
             patch("main.search_images_batch", new_callable=AsyncMock, return_value=["https://img.com/1.jpg"]):

            resp = client.post("/api/preview", json={"prompt": "test reel"})
            assert resp.status_code == 200
            data = resp.json()
            assert data["title"] == "Test Reel"
            assert len(data["slides"]) == 1
            assert data["slides"][0]["subtitle"] == "Slide 1"
            assert data["slides"][0]["image_url"] == "https://img.com/1.jpg"


class TestSearchImagesEndpoint:
    def test_returns_image_urls(self, client):
        mock_urls = ["https://img.com/1.jpg", "https://img.com/2.jpg"]

        with patch("main.search_images_batch", new_callable=AsyncMock, return_value=mock_urls):
            resp = client.post("/api/search-images", data={"query": "cars"})
            assert resp.status_code == 200
            data = resp.json()
            assert len(data["image_urls"]) == 2


class TestGenerateEndpoint:
    def test_returns_task_id(self, client, temp_dir):
        img = Image.new("RGB", (100, 100), "blue")
        buf = io.BytesIO()
        img.save(buf, format="JPEG")
        buf.seek(0)

        metadata = {
            "slides": [{"subtitle": "Test", "image_url": None}],
            "settings": {"aspect_ratio": "9:16"},
        }

        resp = client.post(
            "/api/generate",
            files=[("media", ("test.jpg", buf, "image/jpeg"))],
            data={"metadata": json.dumps(metadata)},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "task_id" in data

    def test_url_based_image(self, client):
        metadata = {
            "slides": [{"subtitle": "Test", "image_url": "https://example.com/img.jpg"}],
            "settings": {"aspect_ratio": "9:16"},
        }

        with patch("main.download_image", new_callable=AsyncMock, return_value=True):
            resp = client.post(
                "/api/generate",
                data={"metadata": json.dumps(metadata)},
            )
            assert resp.status_code == 200
            assert "task_id" in resp.json()
