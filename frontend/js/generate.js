import { state } from './app.js'

let pollingInterval = null

export function initGenerate() {
  document.getElementById('generate-btn').addEventListener('click', handleGenerate)
}

async function handleGenerate() {
  const btn = document.getElementById('generate-btn')
  const progressContainer = document.getElementById('progress-container')
  const progressBar = document.getElementById('progress-bar')
  const progressText = document.getElementById('progress-text')
  const downloadContainer = document.getElementById('download-container')
  const errorContainer = document.getElementById('error-container')

  btn.disabled = true
  btn.textContent = 'Generating...'
  progressContainer.classList.remove('hidden')
  downloadContainer.classList.add('hidden')
  errorContainer.classList.add('hidden')
  progressBar.value = 0
  progressText.textContent = '0%'

  try {
    const formData = new FormData()

    const slidesMetadata = state.slides.map((slide) => ({
      subtitle: slide.subtitle,
      duration: null,
      fit_mode: slide.fitMode || 'fit',
      position: slide.position || 'center',
      crop_x: slide.cropX ?? 0.5,
      crop_y: slide.cropY ?? 0.5,
      media_type: 'image',
      image_url: slide.uploadedFile ? null : slide.imageUrl,
      image_query: slide.imageQuery || '',
    }))

    const metadata = {
      slides: slidesMetadata,
      settings: {
        aspect_ratio: state.settings.aspectRatio,
        default_duration: state.settings.defaultDuration,
        font_size: state.settings.fontSize,
        font_color: state.settings.fontColor,
        stroke_enabled: state.settings.strokeEnabled,
        tts_enabled: state.settings.ttsEnabled,
        tts_voice: state.settings.ttsVoice,
        transition: state.settings.transition,
      },
    }

    // Add uploaded files (only for slides with uploadedFile)
    for (const slide of state.slides) {
      if (slide.uploadedFile) {
        formData.append('media', slide.uploadedFile)
      }
    }

    formData.append('metadata', JSON.stringify(metadata))

    const res = await fetch('/api/generate', { method: 'POST', body: formData })
    if (!res.ok) {
      const err = await res.json()
      throw new Error(err.detail || 'Failed to start generation')
    }

    const { task_id } = await res.json()

    pollingInterval = setInterval(async () => {
      try {
        const statusRes = await fetch(`/api/status/${task_id}`)
        const status = await statusRes.json()

        progressBar.value = status.progress
        progressText.textContent = `${status.progress}%`

        if (status.status === 'done') {
          clearInterval(pollingInterval)
          pollingInterval = null
          progressContainer.classList.add('hidden')

          const downloadLink = document.getElementById('download-link')
          downloadLink.href = `/api/download/${task_id}`
          const timestamp = new Date().toISOString().replace(/[:.]/g, '-').slice(0, 19)
          downloadLink.download = `reel_${timestamp}.mp4`
          downloadContainer.classList.remove('hidden')

          btn.disabled = false
          btn.textContent = 'Generate Video'
        } else if (status.status === 'error') {
          clearInterval(pollingInterval)
          pollingInterval = null
          progressContainer.classList.add('hidden')

          document.getElementById('error-text').textContent =
            `Error: ${status.error || 'Unknown error'}`
          errorContainer.classList.remove('hidden')

          btn.disabled = false
          btn.textContent = 'Generate Video'
        }
      } catch {
        // Ignore polling errors
      }
    }, 2000)
  } catch (err) {
    progressContainer.classList.add('hidden')
    document.getElementById('error-text').textContent = `Error: ${err.message}`
    errorContainer.classList.remove('hidden')
    btn.disabled = false
    btn.textContent = 'Generate Video'
  }
}
