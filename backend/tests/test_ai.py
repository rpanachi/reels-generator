import json
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


@pytest.mark.asyncio
class TestGenerateScript:
    async def test_parses_json_response(self):
        from ai import generate_script

        mock_response = MagicMock()
        mock_response.content = [MagicMock(
            text=json.dumps({
                "title": "Test Reel",
                "slides": [
                    {"subtitle": "Slide 1", "image_query": "test image"},
                ]
            })
        )]

        with patch("ai.client") as mock_client:
            mock_client.messages.create.return_value = mock_response
            result = await generate_script("test prompt")

            assert result["title"] == "Test Reel"
            assert len(result["slides"]) == 1
            assert result["slides"][0]["subtitle"] == "Slide 1"

    async def test_strips_markdown_fences(self):
        from ai import generate_script

        mock_response = MagicMock()
        mock_response.content = [MagicMock(
            text='```json\n{"title": "Test", "slides": []}\n```'
        )]

        with patch("ai.client") as mock_client:
            mock_client.messages.create.return_value = mock_response
            result = await generate_script("test")

            assert result["title"] == "Test"
            assert result["slides"] == []


@pytest.mark.asyncio
class TestSearchImagesBatch:
    async def test_returns_urls(self):
        from ai import search_images_batch

        mock_ddg_response_token = MagicMock()
        mock_ddg_response_token.text = 'vqd="abc123"'

        mock_ddg_response_images = MagicMock()
        mock_ddg_response_images.json.return_value = {
            "results": [
                {"image": "https://example.com/1.jpg"},
                {"image": "https://example.com/2.jpg"},
                {"image": "https://example.com/3.jpg"},
            ]
        }

        with patch("ai.httpx.AsyncClient") as MockClient:
            mock_http = AsyncMock()
            mock_http.get.side_effect = [mock_ddg_response_token, mock_ddg_response_images]
            mock_http.__aenter__ = AsyncMock(return_value=mock_http)
            mock_http.__aexit__ = AsyncMock(return_value=False)
            MockClient.return_value = mock_http

            urls = await search_images_batch("test query", max_results=10)
            assert len(urls) == 3
            assert urls[0] == "https://example.com/1.jpg"

    async def test_returns_empty_on_failure(self):
        from ai import search_images_batch

        with patch("ai.httpx.AsyncClient") as MockClient:
            mock_http = AsyncMock()
            mock_http.get.side_effect = Exception("network error")
            mock_http.__aenter__ = AsyncMock(return_value=mock_http)
            mock_http.__aexit__ = AsyncMock(return_value=False)
            MockClient.return_value = mock_http

            urls = await search_images_batch("test")
            assert urls == []


@pytest.mark.asyncio
class TestDownloadImage:
    async def test_downloads_to_path(self, temp_dir):
        import os
        from ai import download_image

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.content = b"\xff\xd8" + b"\x00" * 2000  # fake JPEG > 1000 bytes

        with patch("ai.httpx.AsyncClient") as MockClient:
            mock_http = AsyncMock()
            mock_http.get = AsyncMock(return_value=mock_response)
            mock_http.__aenter__ = AsyncMock(return_value=mock_http)
            mock_http.__aexit__ = AsyncMock(return_value=False)
            MockClient.return_value = mock_http

            dest = os.path.join(temp_dir, "downloaded.jpg")
            result = await download_image("https://example.com/img.jpg", dest)
            assert result is True
            assert os.path.exists(dest)

    async def test_fails_on_small_response(self, temp_dir):
        import os
        from ai import download_image

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.content = b"\x00" * 100  # too small

        with patch("ai.httpx.AsyncClient") as MockClient:
            mock_http = AsyncMock()
            mock_http.get = AsyncMock(return_value=mock_response)
            mock_http.__aenter__ = AsyncMock(return_value=mock_http)
            mock_http.__aexit__ = AsyncMock(return_value=False)
            MockClient.return_value = mock_http

            dest = os.path.join(temp_dir, "small.jpg")
            result = await download_image("https://example.com/img.jpg", dest)
            assert result is False
