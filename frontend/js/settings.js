import { state } from './app.js'

export function initSettings() {
  // Aspect ratio radios
  document.querySelectorAll('input[name="aspectRatio"]').forEach((radio) => {
    radio.addEventListener('change', () => {
      state.settings.aspectRatio = radio.value
    })
  })

  // Default duration
  const durationInput = document.getElementById('defaultDuration')
  durationInput.addEventListener('input', () => {
    state.settings.defaultDuration = parseFloat(durationInput.value) || 3
  })

  // Font size (radio: small/medium/large)
  document.querySelectorAll('input[name="fontSize"]').forEach((radio) => {
    radio.addEventListener('change', () => {
      state.settings.fontSize = radio.value
    })
  })

  // Font color (radio: white/gold/dark blue)
  document.querySelectorAll('input[name="fontColor"]').forEach((radio) => {
    radio.addEventListener('change', () => {
      state.settings.fontColor = radio.value
    })
  })

  // Stroke
  const strokeInput = document.getElementById('strokeEnabled')
  strokeInput.addEventListener('change', () => {
    state.settings.strokeEnabled = strokeInput.checked
  })

  // Transition
  const transitionInput = document.getElementById('transition')
  transitionInput.addEventListener('change', () => {
    state.settings.transition = transitionInput.value
  })

  // TTS toggle
  const ttsEnabled = document.getElementById('ttsEnabled')
  const ttsSettings = document.getElementById('ttsSettings')
  ttsEnabled.addEventListener('change', () => {
    state.settings.ttsEnabled = ttsEnabled.checked
    ttsSettings.classList.toggle('hidden', !ttsEnabled.checked)
    if (ttsEnabled.checked) loadVoices()
  })

  // Load voices on init since TTS is enabled by default
  loadVoices()

  // TTS voice
  const ttsVoice = document.getElementById('ttsVoice')
  ttsVoice.addEventListener('change', () => {
    state.settings.ttsVoice = ttsVoice.value
  })
}

let voicesLoaded = false

async function loadVoices() {
  if (voicesLoaded) return
  const select = document.getElementById('ttsVoice')

  try {
    const res = await fetch('/api/voices')
    const voices = await res.json()

    select.innerHTML = ''

    // Filter to pt-BR voices only
    const ptBrVoices = voices.filter((v) => v.locale === 'pt-BR')

    for (const v of ptBrVoices) {
      const opt = document.createElement('option')
      opt.value = v.name
      opt.textContent = `${v.friendly_name} (${v.gender})`
      if (v.name === state.settings.ttsVoice) opt.selected = true
      select.appendChild(opt)
    }

    voicesLoaded = true
  } catch (err) {
    select.innerHTML = '<option value="">Failed to load voices</option>'
  }
}
