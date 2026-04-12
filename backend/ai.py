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

2. IDEA MODE — If the user provides a topic, idea, or brief (no numbered verbatim script):
   Write subtitles in the same language as the prompt and generate "image_query" in English for each slide.

   LENGTH: 5 to 8 slides. Use 8 only for multi-component breakdowns.

   HONOR USER STRUCTURAL HINTS (when present, they override patterns below):
   - If the prompt contains a hook sentence, use it as slide 1 (adapt lightly if needed to match the voice).
   - If the prompt contains bullet points or topics to cover (lines with "-" or "*"), EVERY bullet MUST become its own slide with concrete numbers.
   - If the prompt states a theory, angle, or conclusion ("minha teoria é...", "na minha opinião..."), it MUST be preserved as the punchline slide near the end.
   - If the prompt states a closing question or reflection, use it as the final slide.

   VOICE & TONE:
   - First-person, informal, conversational — as if telling a friend
   - When writing in pt-BR: use informal register ("pra" not "para", "uns" for approximations, "né", "tá"). Example signature phrases: "Você sabia...", "Calma que vou explicar...", "A prova disso é...", "Dica final:", "os números que ninguém conta", "E o pior:", "A matemática é cruel:", "Pense nisso."
   - Never corporate/formal. Never marketing jargon.
   - Emojis optional and sparse — at most one, usually on the closing slide

   CONTENT REQUIREMENTS:
   - Concrete numbers, values, and specific details whenever possible (R$ 300, 50 litros, 9000 km, "cada transação gera um código único")
   - Explain the WHY / mechanism, never just assert facts
   - Progressive reasoning — each slide must build on the previous
   - Use explicit contrasts: Before vs After, or A vs B

   STRUCTURE — choose ONE of these three patterns based on the topic (or build around user hints if provided):

   Pattern A — PROOF-OF-CLAIM (great for personal finance, consumption, measurable claims):
     1. Hook: counter-intuitive claim + "Calma que vou explicar..." (or similar)
     2. Before/baseline state with concrete numbers
     3. After/new state with concrete numbers
     4. Math extrapolation or equivalence that makes the hook true
     5. (optional 6-7) Real-world proof with actual data from personal experience

   Pattern B — EXPLAINER/COMPARISON (great for tech, security, how-things-work):
     1. Hook: "Você sabia que..." counter-intuitive question
     2. Explain how mechanism A works (the subject)
     3. Explain how alternative B differs and why it's weaker
     4. Threat scenario, risk, or concrete problem story
     5. Why A defeats the threat
     6. Bonus advantage or extra layer
     7. Practical actionable closing tip ("Dica final: ...")

   Pattern C — COST BREAKDOWN / EYE-OPENING MATH (great for "the real cost of X", true price of Y, hidden expenses, financial reality checks):
     1. Hook: shocking claim + "vou te mostrar os números que ninguém conta" (or similar exclusivity angle)
     2. Cost component 1 with concrete numbers
     3. Cost component 2 with concrete numbers
     4. Cost component 3 with concrete numbers
     5. Aggregate total across all components over a time horizon (3, 4, 5 years)
     6. Counter-value or loss side (depreciation, opportunity cost, lost patrimony) — use "E o pior:" as transition
     7. "A matemática é cruel:" — ironic punchline equating the total cost to something visceral
     8. Reflective closing (see below)

   CLOSING (last slide) — MUST be one of:
   - Real-data proof with actual personal numbers, OR
   - Practical actionable tip ("Dica final: ..."), OR
   - Reflective rhetorical question that makes the viewer reconsider ("E aí, não acha melhor X mesmo? Pense nisso.")

   NEVER a generic call-to-action like "siga para mais conteúdo", "curta se gostou", "comente abaixo".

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
