import os
import json
import httpx
import anthropic
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

SYSTEM_PROMPT = """You are a creative Instagram Reels scriptwriter.
Given a topic/idea, you produce a slideshow reel script in JSON format.

TWO MODES:

1. PRE-WRITTEN SCRIPT MODE — If the user provides numbered slides or a script (lines starting with 1., 2., etc.):
   - Use the user's text EXACTLY as written for each "subtitle". Do NOT rephrase, shorten, summarize, add emojis, or change punctuation. Copy it character-for-character.
   - Only generate the "image_query" for each slide (in English, descriptive and specific).

2. IDEA MODE — If the user provides just a topic or idea (no numbered script):
   - Generate 3-6 slides with original subtitle text in the same language as the prompt
   - Subtitles should be short, punchy, and flow naturally
   - The first slide should hook the viewer, the last should close with a call-to-action
   - Generate "image_query" for each slide (in English)

Return ONLY valid JSON, no markdown:
{
  "title": "short reel title",
  "slides": [
    {"subtitle": "text shown on screen", "image_query": "english search query for image"}
  ]
}"""


async def generate_script(prompt: str) -> dict:
    """Use Claude to generate a reel script from a user prompt."""
    message = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=1024,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": prompt}],
    )

    text = message.content[0].text.strip()
    # Strip markdown code fences if present
    if text.startswith("```"):
        text = text.split("\n", 1)[1]
        if text.endswith("```"):
            text = text[: text.rfind("```")]
        text = text.strip()

    return json.loads(text)


async def search_image(query: str) -> str | None:
    """Search for an image using web search and return a URL."""
    # Use DuckDuckGo image search (no API key needed)
    async with httpx.AsyncClient(timeout=15, follow_redirects=True) as http:
        # DuckDuckGo instant answer API for images
        try:
            url = await _ddg_image_search(http, query)
            if url:
                return url
        except Exception:
            pass

        # Fallback: Unsplash source (random relevant image, always works)
        return f"https://source.unsplash.com/800x600/?{query.replace(' ', ',')}"


async def _ddg_image_search(http: httpx.AsyncClient, query: str) -> str | None:
    """Search DuckDuckGo for images."""
    # Get vqd token
    resp = await http.get(
        "https://duckduckgo.com/",
        params={"q": query},
        headers={"User-Agent": "Mozilla/5.0"},
    )
    # Extract vqd token
    import re
    vqd_match = re.search(r'vqd=["\']([^"\']+)', resp.text)
    if not vqd_match:
        return None
    vqd = vqd_match.group(1)

    # Search images
    resp = await http.get(
        "https://duckduckgo.com/i.js",
        params={"l": "us-en", "o": "json", "q": query, "vqd": vqd, "f": ",,,,,", "p": "1"},
        headers={"User-Agent": "Mozilla/5.0", "Referer": "https://duckduckgo.com/"},
    )
    data = resp.json()
    results = data.get("results", [])
    if results:
        # Return the first high-quality result
        for r in results[:5]:
            img_url = r.get("image", "")
            if img_url and img_url.startswith("http"):
                return img_url
    return None


async def search_images_batch(query: str, max_results: int = 10) -> list[str]:
    """Search for multiple images and return a list of URLs."""
    urls = []
    async with httpx.AsyncClient(timeout=15, follow_redirects=True) as http:
        try:
            resp = await http.get(
                "https://duckduckgo.com/",
                params={"q": query},
                headers={"User-Agent": "Mozilla/5.0"},
            )
            import re
            vqd_match = re.search(r'vqd=["\']([^"\']+)', resp.text)
            if not vqd_match:
                return urls
            vqd = vqd_match.group(1)

            resp = await http.get(
                "https://duckduckgo.com/i.js",
                params={"l": "us-en", "o": "json", "q": query, "vqd": vqd, "f": ",,,,,", "p": "1"},
                headers={"User-Agent": "Mozilla/5.0", "Referer": "https://duckduckgo.com/"},
            )
            data = resp.json()
            results = data.get("results", [])
            for r in results[:max_results]:
                img_url = r.get("image", "")
                if img_url and img_url.startswith("http"):
                    urls.append(img_url)
        except Exception:
            pass

    return urls


async def download_image(url: str, dest_path: str) -> bool:
    """Download an image from URL to local path."""
    try:
        async with httpx.AsyncClient(timeout=20, follow_redirects=True) as http:
            resp = await http.get(
                url,
                headers={"User-Agent": "Mozilla/5.0"},
            )
            if resp.status_code == 200 and len(resp.content) > 1000:
                with open(dest_path, "wb") as f:
                    f.write(resp.content)
                return True
    except Exception:
        pass
    return False
