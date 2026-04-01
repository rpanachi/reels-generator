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

  // Reset UI
  btn.disabled = true
  btn.textContent = 'Generating...'
  progressContainer.classList.remove('hidden')
  downloadContainer.classList.add('hidden')
  errorContainer.classList.add('hidden')
  progressBar.value = 0
  progressText.textContent = '0%'

  try {
    // Build FormData
    const formData = new FormData()

    const slidesMetadata = state.slides.map((slide) => ({
      subtitle: slide.subtitle,
      duration: slide.duration,
      fit_mode: slide.fitMode,
      position: slide.position,
      media_type: slide.type,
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

    for (const slide of state.slides) {
      formData.append('media', slide.file)
    }
    formData.append('metadata', JSON.stringify(metadata))

    // POST to generate
    const res = await fetch('/api/generate', { method: 'POST', body: formData })
    if (!res.ok) {
      const err = await res.json()
      throw new Error(err.detail || 'Failed to start generation')
    }

    const { task_id } = await res.json()

    // Poll for status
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
        // Ignore polling errors, retry on next interval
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
