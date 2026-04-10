import { state } from './app.js'

const ratioToCss = { '9:16': '9/16', '3:4': '3/4', '1:1': '1/1', '4:5': '4/5' }

export function applySettings() {
  // Sync all UI controls to match state.settings
  document.documentElement.style.setProperty('--thumb-ratio', ratioToCss[state.settings.aspectRatio] || '9/16')

  document.querySelectorAll('input[name="aspectRatio"]').forEach((r) => {
    r.checked = r.value === state.settings.aspectRatio
  })
  document.getElementById('defaultDuration').value = state.settings.defaultDuration
  document.querySelectorAll('input[name="fontSize"]').forEach((r) => {
    r.checked = r.value === state.settings.fontSize
  })
  document.querySelectorAll('input[name="fontColor"]').forEach((r) => {
    r.checked = r.value === state.settings.fontColor
  })
  document.getElementById('strokeEnabled').checked = state.settings.strokeEnabled
  document.getElementById('transition').value = state.settings.transition
  document.getElementById('ttsEnabled').checked = state.settings.ttsEnabled
  document.getElementById('ttsSettings').classList.toggle('hidden', !state.settings.ttsEnabled)
}

export function initSettings() {
  // Aspect ratio radios
  const applyRatio = (v) => document.documentElement.style.setProperty('--thumb-ratio', ratioToCss[v] || '9/16')
  applyRatio(state.settings.aspectRatio)

  document.querySelectorAll('input[name="aspectRatio"]').forEach((radio) => {
    radio.addEventListener('change', () => {
      state.settings.aspectRatio = radio.value
      applyRatio(radio.value)
    })
  })

  // Default duration
  const durationInput = document.getElementById('defaultDuration')
  durationInput.addEventListener('input', () => {
    state.settings.defaultDuration = parseFloat(durationInput.value) || 5
  })

  // Font size (radio: small/medium/large)
  document.querySelectorAll('input[name="fontSize"]').forEach((radio) => {
    radio.addEventListener('change', () => {
      state.settings.fontSize = radio.value
    })
  })

  // Font color (radio: white/gold)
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

  // TTS voice
  const ttsVoice = document.getElementById('ttsVoice')
  ttsVoice.addEventListener('change', () => {
    state.settings.ttsVoice = ttsVoice.value
  })

  // Load voices on init since TTS is enabled by default
  loadVoices()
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
