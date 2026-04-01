import { state, updateUI } from './app.js'

export function initUpload() {
  const area = document.getElementById('upload-area')
  const input = document.getElementById('file-input')
  const addMoreBtn = document.getElementById('add-more-btn')

  area.addEventListener('click', () => input.click())
  area.addEventListener('dragover', (e) => {
    e.preventDefault()
    area.classList.add('drag-over')
  })
  area.addEventListener('dragleave', () => area.classList.remove('drag-over'))
  area.addEventListener('drop', (e) => {
    e.preventDefault()
    area.classList.remove('drag-over')
    handleFiles(e.dataTransfer.files)
  })
  input.addEventListener('change', () => {
    handleFiles(input.files)
    input.value = ''
  })

  addMoreBtn.addEventListener('click', () => input.click())
}

const HEIC_EXTENSIONS = ['.heic', '.heif']

function isHeicFile(file) {
  const name = (file.name || '').toLowerCase()
  return HEIC_EXTENSIONS.some((ext) => name.endsWith(ext))
}

function handleFiles(fileList) {
  for (const file of fileList) {
    const isHeic = isHeicFile(file)
    if (!isHeic && !file.type.startsWith('image/') && !file.type.startsWith('video/')) continue

    const isVideo = !isHeic && file.type.startsWith('video/')
    const objectUrl = URL.createObjectURL(file)

    const slide = {
      id: crypto.randomUUID(),
      file,
      objectUrl,
      thumbUrl: isHeic ? null : objectUrl,
      type: isVideo ? 'video' : 'image',
      subtitle: '',
      duration: null,
      fitMode: 'fit',
      position: 'center',
    }

    state.slides.push(slide)

    // For HEIC files, fetch a server-generated thumbnail
    if (isHeic) {
      fetchHeicThumbnail(file, slide)
    }
  }
  updateUI()
}

async function fetchHeicThumbnail(file, slide) {
  try {
    const formData = new FormData()
    formData.append('file', file)
    const res = await fetch('/api/thumbnail', { method: 'POST', body: formData })
    if (res.ok) {
      const blob = await res.blob()
      slide.thumbUrl = URL.createObjectURL(blob)
      updateUI()
    }
  } catch {
    // Thumbnail generation failed — slide will show without preview
  }
}
