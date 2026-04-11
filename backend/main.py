import asyncio
import json
import os
import shutil
import tempfile
import uuid

from fastapi import FastAPI, File, Form, UploadFile, BackgroundTasks, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from PIL import Image
import pillow_heif

pillow_heif.register_heif_opener()

from models import GenerateRequest, TaskStatus, PreviewRequest, PreviewResponse, PreviewSlide
from images import process_image, DIMENSIONS
from tts import generate_all_tts, list_voices
from video import compose_video, calc_subtitle_height, FONT_SIZE_PRESETS
from ai import generate_script, search_image, search_images_batch, download_image

app = FastAPI(title="Reels Generator API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory task store
tasks: dict[str, TaskStatus] = {}
task_outputs: dict[str, str] = {}
task_dirs: dict[str, str] = {}

# Voice cache
_voices_cache: list[dict] | None = None


# --- AI Preview endpoints ---

@app.post("/api/preview")
async def preview(req: PreviewRequest):
    """Generate a reel script + images from a prompt using Claude AI."""
    try:
        script = await generate_script(req.prompt)
    except Exception as e:
        raise HTTPException(500, f"AI generation failed: {e}")

    slides = []
    for s in script.get("slides", []):
        image_query = s.get("image_query", "")
        image_urls = await search_images_batch(image_query, max_results=10) if image_query else []
        slides.append(PreviewSlide(
            subtitle=s.get("subtitle", ""),
            image_url=image_urls[0] if image_urls else None,
            image_urls=image_urls,
            image_query=image_query,
        ))

    return PreviewResponse(
        title=script.get("title", ""),
        slides=slides,
    )


@app.post("/api/search-images")
async def search_images_endpoint(query: str = Form(...)):
    """Search for images given a query. Returns up to 10 URLs."""
    urls = await search_images_batch(query, max_results=10)
    return {"image_urls": urls}


@app.get("/api/proxy-image")
async def proxy_image(url: str):
    """Proxy an external image to avoid CORS/hotlink blocking."""
    import httpx as hx
    try:
        async with hx.AsyncClient(timeout=15, follow_redirects=True) as http:
            resp = await http.get(url, headers={"User-Agent": "Mozilla/5.0"})
            if resp.status_code == 200:
                ct = resp.headers.get("content-type", "image/jpeg")
                return Response(content=resp.content, media_type=ct)
    except Exception:
        pass
    raise HTTPException(404, "Image not available")


# --- Generate endpoint (updated to support URL-based images) ---

@app.post("/api/generate")
async def generate(
    background_tasks: BackgroundTasks,
    media: list[UploadFile] = File(None),
    metadata: str = Form(...),
):
    parsed = json.loads(metadata)
    print(f"\n{'='*60}\n[GENERATE] Request metadata:\n{json.dumps(parsed, indent=2, ensure_ascii=False)}\n{'='*60}\n")
    request = GenerateRequest(**parsed)

    task_id = str(uuid.uuid4())
    temp_dir = tempfile.mkdtemp(prefix="reels_", dir="/tmp")

    # Build media_paths: mix of uploaded files and URL downloads
    media_paths = []
    upload_idx = 0
    uploaded_files = media or []

    for i, slide in enumerate(request.slides):
        if slide.image_url:
            # Download image from URL
            ext = ".jpg"
            path = os.path.join(temp_dir, f"slide_{i}{ext}")
            ok = await download_image(slide.image_url, path)
            if not ok:
                raise HTTPException(400, f"Failed to download image for slide {i + 1}")
            media_paths.append(path)
        elif upload_idx < len(uploaded_files):
            # Use uploaded file
            file = uploaded_files[upload_idx]
            upload_idx += 1
            ext = os.path.splitext(file.filename or "")[1] or ".jpg"
            path = os.path.join(temp_dir, f"slide_{i}{ext}")
            with open(path, "wb") as f:
                content = await file.read()
                f.write(content)
            media_paths.append(path)
        else:
            raise HTTPException(400, f"No image provided for slide {i + 1}")

    tasks[task_id] = TaskStatus(task_id=task_id, status="queued")
    task_dirs[task_id] = temp_dir

    background_tasks.add_task(
        _process_video, task_id, media_paths, request, temp_dir
    )

    return {"task_id": task_id}


@app.get("/api/status/{task_id}")
async def status(task_id: str):
    if task_id not in tasks:
        raise HTTPException(404, "Task not found")
    return tasks[task_id]


@app.get("/api/download/{task_id}")
async def download(task_id: str, background_tasks: BackgroundTasks):
    if task_id not in tasks:
        raise HTTPException(404, "Task not found")
    if tasks[task_id].status != "done":
        raise HTTPException(400, "Video not ready")

    output_path = task_outputs[task_id]

    background_tasks.add_task(_cleanup_task, task_id)

    return FileResponse(
        output_path,
        media_type="video/mp4",
        filename="reel.mp4",
    )


@app.post("/api/thumbnail")
async def thumbnail(file: UploadFile = File(...)):
    """Convert an uploaded image (e.g. HEIC) to a JPEG thumbnail for preview."""
    import io
    try:
        content = await file.read()
        img = Image.open(io.BytesIO(content)).convert("RGB")
        img.thumbnail((200, 200), Image.LANCZOS)
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=80)
        buf.seek(0)
        return Response(content=buf.getvalue(), media_type="image/jpeg")
    except Exception as e:
        raise HTTPException(400, f"Cannot convert image: {e}")


@app.get("/api/voices")
async def voices():
    global _voices_cache
    if _voices_cache is None:
        _voices_cache = await list_voices()
    return _voices_cache


async def _process_video(
    task_id: str,
    media_paths: list[str],
    request: GenerateRequest,
    temp_dir: str,
):
    try:
        tasks[task_id].status = "processing"
        tasks[task_id].progress = 5

        settings = request.settings.model_dump()
        slides = [s.model_dump() for s in request.slides]

        def update_progress(p: int):
            tasks[task_id].progress = p

        # Step 1: Generate TTS audio (if enabled)
        tts_results = []
        if settings["tts_enabled"]:
            tasks[task_id].progress = 10
            tts_results = await generate_all_tts(
                slides, settings["tts_voice"], temp_dir
            )
            tasks[task_id].progress = 30
        else:
            tts_results = [{"audio_path": None, "audio_duration": 0.0}] * len(slides)

        # Step 2: Process images
        target_w = DIMENSIONS[settings["aspect_ratio"]][0]
        font_size = FONT_SIZE_PRESETS.get(settings["font_size"], FONT_SIZE_PRESETS["small"])

        processed_paths = []
        for i, (media_path, slide) in enumerate(zip(media_paths, slides)):
            if slide["media_type"] == "image":
                # Only reserve space for subtitle when fit mode + subtitle at bottom
                needs_reserve = (
                    slide.get("subtitle", "").strip()
                    and slide["fit_mode"] == "fit"
                    and slide.get("position", "bottom") == "bottom"
                )
                subtitle_reserve = calc_subtitle_height(
                    slide.get("subtitle", ""), target_w, font_size
                ) if needs_reserve else 0

                processed = process_image(
                    media_path,
                    settings["aspect_ratio"],
                    slide["fit_mode"],
                    slide["position"],
                    subtitle_reserve,
                    slide.get("crop_x", 0.5),
                    slide.get("crop_y", 0.5),
                    slide.get("zoom", 1.0),
                )
                processed_path = os.path.join(temp_dir, f"processed_{i}.png")
                processed.save(processed_path, "PNG")
                processed_paths.append(processed_path)
            else:
                processed_paths.append(media_path)

            tasks[task_id].progress = 30 + int((i + 1) / len(slides) * 20)

        # Step 3: Compose video
        output_path = await asyncio.to_thread(
            compose_video,
            processed_paths,
            slides,
            tts_results,
            settings,
            temp_dir,
            update_progress,
        )

        task_outputs[task_id] = output_path
        tasks[task_id].status = "done"
        tasks[task_id].progress = 100

    except Exception as e:
        tasks[task_id].status = "error"
        tasks[task_id].error = str(e)
        import traceback
        traceback.print_exc()


def _cleanup_task(task_id: str):
    """Clean up temp files after download."""
    if task_id in task_dirs:
        try:
            shutil.rmtree(task_dirs[task_id], ignore_errors=True)
        except Exception:
            pass
        task_dirs.pop(task_id, None)
        task_outputs.pop(task_id, None)
        tasks.pop(task_id, None)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
