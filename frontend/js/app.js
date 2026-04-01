import { initUpload } from './upload.js'
import { renderSlides } from './slides.js'
import { initSettings } from './settings.js'
import { initGenerate } from './generate.js'

export const state = {
  slides: [],
  settings: {
    aspectRatio: '9:16',
    defaultDuration: 5,
    fontSize: 'large',
    fontColor: '#FFD700',
    strokeEnabled: true,
    ttsEnabled: true,
    ttsVoice: 'pt-BR-FranciscaNeural',
    transition: 'none',
  },
}

export function updateUI() {
  const hasSlides = state.slides.length > 0
  document.getElementById('slides-section').classList.toggle('hidden', !hasSlides)
  document.getElementById('settings-section').classList.toggle('hidden', !hasSlides)
  document.getElementById('generate-section').classList.toggle('hidden', !hasSlides)
  renderSlides()
}

document.addEventListener('DOMContentLoaded', () => {
  initUpload()
  initSettings()
  initGenerate()
})
