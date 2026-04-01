from pydantic import BaseModel


class SlideMetadata(BaseModel):
    subtitle: str = ""
    duration: float | None = None  # None = auto from TTS
    fit_mode: str = "fit"  # fit, fill, stretch
    position: str = "center"  # center, top, bottom
    media_type: str = "image"  # image, video


class GenerateSettings(BaseModel):
    aspect_ratio: str = "9:16"
    default_duration: float = 5.0
    font_size: str = "small"  # small, medium, large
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
