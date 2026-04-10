from pydantic import BaseModel


class SlideMetadata(BaseModel):
    subtitle: str = ""
    duration: float | None = None  # None = auto from TTS
    fit_mode: str = "fit"  # fit, fill, stretch
    position: str = "center"  # center, top, bottom
    media_type: str = "image"  # image, video
    image_url: str | None = None  # URL for AI-sourced images
    image_query: str | None = None  # search query used to find this image
    crop_x: float = 0.5  # 0-1 horizontal crop anchor for fill mode
    crop_y: float = 0.5  # 0-1 vertical crop anchor for fill mode


class GenerateSettings(BaseModel):
    aspect_ratio: str = "9:16"
    default_duration: float = 5.0
    font_size: str = "large"  # small, medium, large
    font_color: str = "#FFD700"
    stroke_enabled: bool = True
    tts_enabled: bool = True
    tts_voice: str = "pt-BR-FranciscaNeural"
    transition: str = "none"


class GenerateRequest(BaseModel):
    slides: list[SlideMetadata]
    settings: GenerateSettings


class TaskStatus(BaseModel):
    task_id: str
    status: str = "queued"  # queued, processing, done, error
    progress: int = 0
    error: str | None = None


# AI preview models
class PreviewRequest(BaseModel):
    prompt: str


class PreviewSlide(BaseModel):
    subtitle: str
    image_url: str | None = None
    image_urls: list[str] = []
    image_query: str = ""


class PreviewResponse(BaseModel):
    title: str
    slides: list[PreviewSlide]
