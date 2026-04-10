import pytest
from unittest.mock import AsyncMock, patch


@pytest.mark.asyncio
class TestGenerateAllTts:
    async def test_generates_for_each_subtitle(self):
        from tts import generate_all_tts

        slides = [
            {"subtitle": "First slide"},
            {"subtitle": "Second slide"},
            {"subtitle": ""},
        ]

        with patch("tts.generate_tts", new_callable=AsyncMock) as mock_tts:
            mock_tts.return_value = 2.5

            results = await generate_all_tts(slides, "pt-BR-FranciscaNeural", "/tmp")

            assert len(results) == 3
            # First two have audio
            assert results[0]["audio_duration"] == 2.5
            assert results[0]["audio_path"].endswith("tts_0.mp3")
            assert results[1]["audio_duration"] == 2.5
            # Third is empty, no TTS generated
            assert results[2]["audio_path"] is None
            assert results[2]["audio_duration"] == 0.0

            # generate_tts called only for non-empty subtitles
            assert mock_tts.call_count == 2

    async def test_empty_slides(self):
        from tts import generate_all_tts

        with patch("tts.generate_tts", new_callable=AsyncMock):
            results = await generate_all_tts([], "pt-BR-FranciscaNeural", "/tmp")
            assert results == []

    async def test_all_empty_subtitles(self):
        from tts import generate_all_tts

        slides = [{"subtitle": ""}, {"subtitle": "  "}]

        with patch("tts.generate_tts", new_callable=AsyncMock) as mock_tts:
            results = await generate_all_tts(slides, "pt-BR-FranciscaNeural", "/tmp")
            assert all(r["audio_path"] is None for r in results)
            mock_tts.assert_not_called()


@pytest.mark.asyncio
class TestListVoices:
    async def test_returns_formatted_voices(self):
        from tts import list_voices

        mock_voices = [
            {"ShortName": "pt-BR-FranciscaNeural", "Locale": "pt-BR", "Gender": "Female", "FriendlyName": "Francisca"},
            {"ShortName": "en-US-AriaNeural", "Locale": "en-US", "Gender": "Female", "FriendlyName": "Aria"},
        ]

        with patch("tts.edge_tts.list_voices", new_callable=AsyncMock, return_value=mock_voices):
            result = await list_voices()
            assert len(result) == 2
            assert result[0]["name"] == "pt-BR-FranciscaNeural"
            assert result[0]["locale"] == "pt-BR"

    async def test_fallback_on_error(self):
        from tts import list_voices

        with patch("tts.edge_tts.list_voices", new_callable=AsyncMock, side_effect=Exception("network")):
            result = await list_voices()
            assert len(result) >= 1
            assert any(v["locale"] == "pt-BR" for v in result)
