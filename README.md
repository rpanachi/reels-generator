# Reels Generator

A full-stack web application to create Instagram Reels-style slideshow videos from images and short video clips, with subtitle overlays and text-to-speech narration — all synchronized automatically.

## How It Works

1. **Upload** images (JPG, PNG, HEIC) or short video clips
2. **Arrange** slides by dragging and dropping
3. **Add subtitles** to each slide (supports multi-line with explicit line breaks)
4. **Configure** aspect ratio, font size, color, TTS voice, and more
5. **Generate** the final video — slide durations auto-adjust to match narration
6. **Download** the ready-to-post MP4 file

---

## Setup

### Prerequisites

- Python 3.10+
- Node.js 18+
- FFmpeg (required by MoviePy for video encoding)

### Backend

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173** in your browser.

The Vite dev server proxies all `/api` requests to the backend at `http://localhost:8000`.

---

## Features

### Media Support

- **Images**: JPG, PNG, WebP, and any format supported by Pillow
- **HEIC/HEIF**: Full support for iPhone photos (via `pillow-heif`), with server-side thumbnail generation for browser preview
- **Videos**: Short video clips can be mixed with images in the slideshow. Videos are resized to match the target aspect ratio, muted (narration replaces original audio), and trimmed or looped to match the calculated duration

### Slide Management

- Drag-and-drop reordering with visual drop indicators
- Per-slide subtitle text input (supports explicit line breaks)
- Per-slide duration override (or leave as "Auto" for TTS-based duration)
- Per-slide image fit mode and position controls
- Add more media at any time with the "+ Add More" button

### Image Fit Modes

| Mode | Behavior |
|------|----------|
| **Fit** (default) | Contain the image within the frame. Empty space is filled with a blurred, darkened version of the same image — no black bars |
| **Fill** | Crop the image to fill the frame. Choose crop anchor: Center, Top, or Bottom |
| **Stretch** | Scale to fill the frame exactly (may distort) |

### Aspect Ratios

| Ratio | Resolution | Use Case |
|-------|-----------|----------|
| **9:16** (default) | 1080 x 1920 | Instagram Reels, TikTok, YouTube Shorts |
| **3:4** | 1080 x 1440 | Instagram feed (taller) |
| **1:1** | 1080 x 1080 | Instagram feed (square) |
| **4:5** | 1080 x 1350 | Instagram feed (portrait) |

### Subtitle Rendering

- **Centered** horizontally, positioned at the bottom within the 4:5 safe zone
- **Bold Roboto font** (bundled) for consistent rendering across systems
- **Font sizes**: Small (42px), Medium (56px), Large (72px) — default: Large
- **Font colors**: White (`#FFFFFF`) or Gold (`#FFD700`) — default: Gold
- **Dark stroke outline** for readability over any background (toggleable)
- **Word wrapping** to 88% of frame width, respecting explicit `\n` line breaks

### Text-to-Speech Narration

- **Primary engine**: Microsoft Edge TTS (`edge-tts`) — high-quality neural voices
- **Fallback engine**: Google Translate TTS (`gTTS`) — activates automatically if Edge TTS fails
- **Default voice**: `pt-BR-FranciscaNeural` (Brazilian Portuguese, female)
- **Voice selector**: Populated from available pt-BR voices
- **Auto-duration**: When TTS is enabled, each slide's duration is automatically calculated from the narration audio length (+ 0.5s padding). Manual duration overrides are respected but will be extended if narration is longer

### Transitions

- Currently supports: **None** (hard cut)
- Architecture is prepared for future transitions (fade, slide, zoom, etc.) via the `apply_transitions()` hook in `video.py`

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
│       ├── app.js               # Global state, initialization
│       ├── upload.js            # Drag-and-drop file upload, HEIC handling
│       ├── slides.js            # Slide card rendering, drag reorder
│       ├── settings.js          # Settings panel bindings, voice loading
│       └── generate.js          # API calls, progress polling, download
├── backend/                     # FastAPI + Python
│   ├── main.py                  # API endpoints, background tasks, temp file management
│   ├── models.py                # Pydantic request/response schemas
│   ├── images.py                # Image processing (Pillow): fit, fill, stretch modes
│   ├── video.py                 # Video composition (MoviePy): subtitle rendering, clip assembly
│   ├── tts.py                   # TTS generation (edge-tts + gTTS fallback)
│   ├── requirements.txt
│   └── fonts/
│       └── Roboto-Bold.ttf      # Bundled font for subtitle rendering
├── .claude/
│   └── launch.json              # Dev server configurations
└── README.md
```

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/generate` | Upload media files + metadata JSON, starts video generation. Returns `{ task_id }` |
| `GET` | `/api/status/{task_id}` | Poll generation progress. Returns `{ status, progress, error }` |
| `GET` | `/api/download/{task_id}` | Download the generated MP4 file. Cleans up temp files after download |
| `POST` | `/api/thumbnail` | Convert an uploaded image (e.g. HEIC) to a JPEG thumbnail for preview |
| `GET` | `/api/voices` | List available TTS voices (cached after first call) |

### Generate Request Format

The `/api/generate` endpoint expects a `multipart/form-data` request with:

- `media` — one file per slide (images or videos, in order)
- `metadata` — JSON string with the following structure:

```json
{
  "slides": [
    {
      "subtitle": "Text for this slide",
      "duration": null,
      "fit_mode": "fit",
      "position": "center",
      "media_type": "image"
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

---

## Processing Pipeline

When a video is generated, the backend executes these steps as a background task:

1. **TTS Generation** — For each slide with a subtitle, generate narration audio using edge-tts (falling back to gTTS). Measure each audio file's duration
2. **Duration Calculation** — Each slide duration = `max(manual_override, tts_duration + 0.5s)`. Falls back to the default duration (5s) when no TTS and no manual override
3. **Image Processing** — Resize/crop each image to the target dimensions using the selected fit mode. For videos: resize, mute, and trim/loop to match duration
4. **Subtitle Rendering** — Pre-render each subtitle as a transparent PNG overlay using Pillow (centered, bottom-positioned, with stroke)
5. **Video Composition** — Assemble all clips with subtitles and audio using MoviePy, concatenate, and write the final MP4

Progress is reported at each step and can be polled via the status endpoint.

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
