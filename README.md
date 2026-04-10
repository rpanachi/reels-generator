# Reels Generator

An AI-powered web application to create Instagram Reels-style slideshow videos. Describe your reel idea (or paste a pre-written script), and the app generates the narration script, finds relevant images, and produces a ready-to-post MP4 with subtitles and TTS voiceover.

## How It Works

1. **Describe** your reel idea in the prompt textarea — or paste a numbered script with exact subtitles
2. **Preview** — Claude AI generates the script and searches for relevant images automatically
3. **Refine** — edit subtitles, swap images (browse 10 results with arrows or upload your own), adjust crop position by dragging, change fit mode per slide
4. **Configure** — aspect ratio, font size/color, TTS voice, and more
5. **Generate** — the backend produces the final video with synced narration
6. **Download** — the ready-to-post MP4 file

---

## Setup

### Prerequisites

- Python 3.10+
- Node.js 18+
- FFmpeg (required by MoviePy for video encoding)
- Anthropic API key (for Claude AI script generation)

### Environment

Create a `.env` file at the project root:

```
ANTHROPIC_API_KEY=sk-ant-...
```

### Quick Start

```bash
make install   # Install all dependencies
make up        # Start both frontend and backend
```

Open **http://localhost:5173** in your browser.

### Manual Start

```bash
# Backend
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000

# Frontend (separate terminal)
cd frontend
npm install
npm run dev
```

### Makefile Commands

| Command | Description |
|---------|-------------|
| `make up` | Start both frontend and backend |
| `make down` | Stop all servers |
| `make status` | Show running server status |
| `make install` | Install all dependencies |
| `make help` | Show all commands |

---

## Features

### AI-Powered Script Generation

- **Prompt mode**: Describe your reel idea and Claude AI generates the full script with 3-6 slides
- **Script mode**: Paste a numbered script (1. / 2. / etc.) and Claude preserves your exact text verbatim, only generating image search queries
- **Image search**: DuckDuckGo image search fetches 10 relevant images per slide
- **Regenerate**: Click "Regenerate" to get a fresh script from the same prompt

### Preview & Editing

- **Slide preview cards** with image thumbnails in the selected aspect ratio
- **Edit subtitles** directly in the textarea
- **Image search terms** field — edit the AI-generated search query and click "Search" for better results
- **Image navigation** — browse through 10 found images using `<` `>` arrow buttons
- **Upload your own image** — replace any AI-sourced image with a custom upload
- **Draggable crop** — when fit mode is "Fill", drag the image inside the thumbnail to precisely choose the crop position
- **Delete slides** — remove unwanted slides from the preview

### Export / Import

- **Export JSON** — download the current state (prompt, slides, images, settings) as a JSON file
- **Import JSON** — load a previously exported JSON to restore a reel project
- Import button is always visible; Export appears after a preview is generated

### Media Support

- **Images**: JPG, PNG, WebP, and any format supported by Pillow
- **HEIC/HEIF**: Full support for iPhone photos (via `pillow-heif`), with server-side thumbnail generation for browser preview
- **Videos**: Short video clips can be mixed with images. Videos are resized, muted (narration replaces audio), and trimmed or looped to match duration

### Image Fit Modes

| Mode | Behavior |
|------|----------|
| **Fit** (default) | Contain the image within the frame, centered. Empty space filled with a blurred, darkened version of the image |
| **Fill** | Crop the image to fill the frame. Drag to reposition the crop area. Crop position (x,y) passed to backend as precise centering values |
| **Stretch** | Scale to fill the frame exactly (may distort) |

### Aspect Ratios

| Ratio | Resolution | Use Case |
|-------|-----------|----------|
| **9:16** (default) | 1080 x 1920 | Instagram Reels, TikTok, YouTube Shorts |
| **3:4** | 1080 x 1440 | Instagram feed (taller) |
| **1:1** | 1080 x 1080 | Instagram feed (square) |
| **4:5** | 1080 x 1350 | Instagram feed (portrait) |

Preview thumbnails update dynamically when switching aspect ratios.

### Subtitle Rendering

- **Centered** horizontally
- **Vertical position** controlled by the Position dropdown: Top, Center, or Bottom (within Instagram safe zones)
- **Bold Roboto font** (bundled) for consistent rendering across systems
- **Font sizes**: Small (42px), Medium (56px), Large (72px) — default: Large
- **Font colors**: White (`#FFFFFF`) or Gold (`#FFD700`) — default: Gold
- **Dark stroke outline** for readability over any background (toggleable)
- **Word wrapping** to 88% of frame width, respecting explicit `\n` line breaks
- **Instagram safe zones**: 200px top margin, 320px bottom margin to avoid UI overlap

When fit mode is "Fit" and subtitle is at "Bottom", the image automatically shifts up to avoid overlap with the subtitle.

### Text-to-Speech Narration

- **Primary engine**: Microsoft Edge TTS (`edge-tts`) — high-quality neural voices
- **Fallback engine**: Google Translate TTS (`gTTS`) — activates automatically if Edge TTS fails
- **Default voice**: `pt-BR-FranciscaNeural` (Brazilian Portuguese, female)
- **Voice selector**: Filtered to pt-BR voices only
- **Auto-duration**: Each slide's duration auto-adjusts to match narration length (+ 0.5s padding)
- Enabled by default

### Transitions

- Currently supports: **None** (hard cut)
- Architecture prepared for future transitions (fade, slide, zoom, etc.) via `apply_transitions()` hook in `video.py`

### Video Output

- **Format**: MP4 (H.264 video + AAC audio)
- **Frame rate**: 30 FPS
- **Bitrate**: 8000 kbps
- **Download filename**: `reel_{timestamp}.mp4`

---

## Project Structure

```
reels-generator/
├── frontend/                    # Vite + vanilla JavaScript
│   ├── index.html               # Single-page UI
│   ├── style.css                # Dark theme styling
│   ├── vite.config.js           # Dev server proxy config
│   ├── package.json
│   └── js/
│       ├── app.js               # Global state, init, export/import
│       ├── preview.js           # AI prompt, preview cards, image search, drag crop
│       ├── settings.js          # Settings panel bindings, voice loading
│       └── generate.js          # Video generation, progress polling, download
├── backend/                     # FastAPI + Python
│   ├── main.py                  # API endpoints, background tasks, image proxy
│   ├── ai.py                    # Claude API integration, DuckDuckGo image search
│   ├── models.py                # Pydantic request/response schemas
│   ├── images.py                # Image processing (Pillow): fit, fill, stretch modes
│   ├── video.py                 # Video composition (MoviePy): subtitle rendering, clip assembly
│   ├── tts.py                   # TTS generation (edge-tts + gTTS fallback)
│   ├── requirements.txt
│   └── fonts/
│       └── Roboto-Bold.ttf      # Bundled font for subtitle rendering
├── .env                         # ANTHROPIC_API_KEY (gitignored)
├── .claude/
│   └── launch.json              # Dev server configurations
├── Makefile                     # Dev workflow commands
└── README.md
```

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/preview` | Generate reel script from prompt using Claude AI + search images. Returns `{ title, slides }` |
| `POST` | `/api/search-images` | Search for images by query. Returns `{ image_urls: [...] }` (up to 10) |
| `GET` | `/api/proxy-image?url=` | Proxy an external image URL to avoid CORS/hotlink blocking |
| `POST` | `/api/generate` | Start video generation from slides + settings. Supports both URL-based and uploaded images. Returns `{ task_id }` |
| `GET` | `/api/status/{task_id}` | Poll generation progress. Returns `{ status, progress, error }` |
| `GET` | `/api/download/{task_id}` | Download the generated MP4 file. Cleans up temp files after download |
| `POST` | `/api/thumbnail` | Convert an uploaded image (e.g. HEIC) to a JPEG thumbnail for preview |
| `GET` | `/api/voices` | List available TTS voices (cached after first call) |

### Generate Request Format

The `/api/generate` endpoint accepts `multipart/form-data` with:

- `media` — uploaded image files (only for slides where the user uploaded a custom image)
- `metadata` — JSON string:

```json
{
  "slides": [
    {
      "subtitle": "Text for this slide",
      "duration": null,
      "fit_mode": "fill",
      "position": "bottom",
      "crop_x": 0.5,
      "crop_y": 0.3,
      "media_type": "image",
      "image_url": "https://example.com/image.jpg",
      "image_query": "search terms used"
    }
  ],
  "settings": {
    "aspect_ratio": "9:16",
    "default_duration": 5.0,
    "font_size": "large",
    "font_color": "#FFD700",
    "stroke_enabled": true,
    "tts_enabled": true,
    "tts_voice": "pt-BR-FranciscaNeural",
    "transition": "none"
  }
}
```

Slides with `image_url` are downloaded by the backend. Slides without it use the uploaded file from `media`.

---

## Processing Pipeline

1. **TTS Generation** — Generate narration audio per slide using edge-tts (gTTS fallback). Measure each audio duration
2. **Duration Calculation** — `max(manual_override, tts_duration + 0.5s)`. Falls back to default (5s) when no TTS and no override
3. **Image Processing** — Resize/crop each image using the selected fit mode. Fill mode uses `(crop_x, crop_y)` as the precise crop anchor. Fit mode centers the image within safe zones and shifts up if subtitle would overlap
4. **Subtitle Rendering** — Pre-render each subtitle as a transparent PNG overlay using Pillow. Position (top/center/bottom) controls vertical placement within safe zones
5. **Video Composition** — Assemble all clips with subtitles and audio using MoviePy, concatenate, write final MP4

Progress is reported at each step and polled by the frontend every 2 seconds.

---

## Dependencies

### Backend (Python)

| Package | Purpose |
|---------|---------|
| `fastapi` | Web framework for API endpoints |
| `uvicorn` | ASGI server |
| `python-multipart` | Multipart form data parsing |
| `moviepy` >= 2.1 | Video composition and rendering |
| `Pillow` | Image processing and subtitle rendering |
| `pillow-heif` | HEIC/HEIF image format support |
| `edge-tts` | Microsoft Edge neural TTS engine |
| `gTTS` | Google Translate TTS (fallback) |
| `pydantic` | Data validation and serialization |
| `anthropic` | Claude AI API client |
| `httpx` | HTTP client for image search and download |
| `python-dotenv` | Environment variable loading |

### Frontend

| Package | Purpose |
|---------|---------|
| `vite` | Development server with HMR and production build |

No frontend frameworks — built with vanilla JavaScript, HTML, and CSS.

---

## Configuration Defaults

| Setting | Default Value |
|---------|--------------|
| Aspect Ratio | 9:16 (1080x1920) |
| Slide Duration | 5 seconds |
| Font Size | Large (72px) |
| Font Color | Gold (#FFD700) |
| Text Stroke | Enabled |
| TTS | Enabled |
| TTS Voice | pt-BR-FranciscaNeural |
| Transition | None |
| Image Fit Mode | Fit (blurred background) |
