import { initPreview, renderPreview } from './preview.js'
import { initSettings, applySettings } from './settings.js'
import { initGenerate } from './generate.js'

export const state = {
  slides: [],
  settings: {
    aspectRatio: '9:16',
    fontSize: 'large',
    fontColor: '#FFD700',
    ttsEnabled: true,
    ttsVoice: 'pt-BR-FranciscaNeural',
    transition: 'none',
  },
}

export function showPreview() {
  const hasSlides = state.slides.length > 0
  document.getElementById('preview-section').classList.toggle('hidden', !hasSlides)
  document.getElementById('settings-section').classList.toggle('hidden', !hasSlides)
  document.getElementById('generate-section').classList.toggle('hidden', !hasSlides)
  document.getElementById('export-btn').classList.toggle('hidden', !hasSlides)
}

function initIO() {
  const importBtn = document.getElementById('import-btn')
  const importInput = document.getElementById('import-input')
  const exportBtn = document.getElementById('export-btn')

  importBtn.addEventListener('click', () => importInput.click())
  importInput.addEventListener('change', () => {
    const file = importInput.files[0]
    if (!file) return
    const reader = new FileReader()
    reader.onload = (e) => {
      try {
        const data = JSON.parse(e.target.result)
        // Restore prompt
        if (data.prompt) {
          document.getElementById('prompt-input').value = data.prompt
        }
        // Restore title
        if (data.title) {
          document.getElementById('preview-title').textContent = data.title
        }
        // Restore slides
        state.slides = (data.slides || []).map((s) => ({
          subtitle: s.subtitle || '',
          imageUrl: s.imageUrl || null,
          imageUrls: s.imageUrls || [],
          imageIndex: s.imageIndex || 0,
          imageQuery: s.imageQuery || '',
          uploadedFile: null,
          fitMode: s.fitMode || 'fit',
          position: s.position || 'center',
          cropX: s.cropX ?? 0.5,
          cropY: s.cropY ?? 0.5,
          zoom: s.zoom ?? 1.0,
        }))
        // Restore settings
        if (data.settings) {
          Object.assign(state.settings, data.settings)
          applySettings()
        }
        renderPreview()
        showPreview()
      } catch (err) {
        alert('Invalid JSON file')
      }
    }
    reader.readAsText(file)
    importInput.value = ''
  })

  exportBtn.addEventListener('click', () => {
    const data = {
      prompt: document.getElementById('prompt-input').value,
      title: document.getElementById('preview-title').textContent,
      slides: state.slides.map((s) => ({
        subtitle: s.subtitle,
        imageUrl: s.imageUrl,
        imageUrls: s.imageUrls,
        imageIndex: s.imageIndex,
        imageQuery: s.imageQuery,
        fitMode: s.fitMode,
        position: s.position,
        cropX: s.cropX,
        cropY: s.cropY,
        zoom: s.zoom,
      })),
      settings: { ...state.settings },
    }
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    const timestamp = new Date().toISOString().replace(/[:.]/g, '-').slice(0, 19)
    a.download = `reel_${timestamp}.json`
    a.click()
    URL.revokeObjectURL(url)
  })
}

document.addEventListener('DOMContentLoaded', () => {
  initIO()
  initPreview()
  initSettings()
  initGenerate()
})
