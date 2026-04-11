import { state, showPreview } from './app.js'

export function createBlankSlide() {
  return {
    subtitle: '',
    imageUrl: null,
    imageUrls: [],
    imageIndex: 0,
    imageQuery: '',
    uploadedFile: null,
    fitMode: 'fit',
    position: 'center',
    cropX: 0.5,
    cropY: 0.5,
    zoom: 1.0,
  }
}

export function initPreview() {
  document.getElementById('preview-btn').addEventListener('click', handlePreview)
  document.getElementById('regenerate-btn').addEventListener('click', handlePreview)
  document.getElementById('add-slide-btn').addEventListener('click', () => {
    state.slides.push(createBlankSlide())
    renderPreview()
    showPreview()
  })
}

async function handlePreview() {
  const prompt = document.getElementById('prompt-input').value.trim()
  if (!prompt) return

  const btn = document.getElementById('preview-btn')
  const loading = document.getElementById('preview-loading')
  const errorEl = document.getElementById('preview-error')

  btn.disabled = true
  loading.classList.remove('hidden')
  errorEl.classList.add('hidden')

  try {
    const res = await fetch('/api/preview', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ prompt }),
    })

    if (!res.ok) {
      const err = await res.json()
      throw new Error(err.detail || 'Preview failed')
    }

    const data = await res.json()

    document.getElementById('preview-title').textContent = data.title || 'Preview'

    state.slides = data.slides.map((s) => ({
      subtitle: s.subtitle,
      imageUrl: s.image_url,
      imageUrls: s.image_urls || [],
      imageIndex: 0,
      imageQuery: s.image_query || '',
      uploadedFile: null,
      fitMode: 'fit',
      position: 'center',
      cropX: 0.5,
      cropY: 0.5,
      zoom: 1.0,
    }))

    renderPreview()
    showPreview()
  } catch (err) {
    document.getElementById('preview-error-text').textContent = `Error: ${err.message}`
    errorEl.classList.remove('hidden')
  } finally {
    btn.disabled = false
    loading.classList.add('hidden')
  }
}

function thumbFitStyle(slide) {
  const mode = slide.fitMode || 'fit'
  if (mode === 'fill') {
    const cx = ((slide.cropX ?? 0.5) * 100).toFixed(1)
    const cy = ((slide.cropY ?? 0.5) * 100).toFixed(1)
    const z = slide.zoom ?? 1.0
    return `object-fit:cover;object-position:${cx}% ${cy}%;background:#e1e5ea;transform:scale(${z});transform-origin:${cx}% ${cy}%`
  }
  if (mode === 'stretch') return `object-fit:fill;background:#e1e5ea`
  return `object-fit:contain;background:#e1e5ea`
}

export function renderPreview() {
  const list = document.getElementById('preview-list')
  list.innerHTML = ''

  state.slides.forEach((slide, index) => {
    const card = document.createElement('div')
    card.className = 'preview-card'
    card.dataset.index = index

    const currentUrl = slide.uploadedFile
      ? URL.createObjectURL(slide.uploadedFile)
      : slide.imageUrl
        ? `/api/proxy-image?url=${encodeURIComponent(slide.imageUrl)}`
        : ''

    const hasMultiple = slide.imageUrls.length > 1 && !slide.uploadedFile
    const imgCount = slide.imageUrls.length
    const imgPos = imgCount > 0 ? `${slide.imageIndex + 1}/${imgCount}` : ''

    const isFill = (slide.fitMode || 'fit') === 'fill'

    card.innerHTML = `
      <div class="card-drag-handle" draggable="true" title="Drag to reorder">&#x2630;</div>
      <div>
        <div class="slide-thumb-container ${isFill ? 'draggable-crop' : ''}">
          <img class="slide-thumb" src="${currentUrl}" alt="${slide.imageQuery}"
               style="${thumbFitStyle(slide)}"
               onerror="this.style.background='var(--bg-input)'"
               draggable="false">
          <span class="slide-number">${index + 1}</span>
        </div>
        <div class="image-nav">
          <button class="btn-nav btn-prev" ${!hasMultiple ? 'disabled' : ''} title="Previous image">&lt;</button>
          <button class="btn-upload-small" title="Upload your image">Upload</button>
          <button class="btn-nav btn-next" ${!hasMultiple ? 'disabled' : ''} title="Next image">&gt;</button>
        </div>
        ${imgCount > 0 ? `<div class="image-counter">${imgPos}</div>` : ''}
        <input type="file" class="upload-input" accept="image/*,.heic,.heif" hidden>
      </div>
      <div class="slide-fields">
        <textarea class="subtitle-input">${slide.subtitle}</textarea>
        <div class="image-search-row">
          <input type="text" class="image-query-input" value="${slide.imageQuery}" placeholder="Image search terms...">
          <button class="btn-search" title="Search images with these terms">Search</button>
        </div>
        <div class="slide-options">
          <div>
            <label>Fit</label>
            <select data-field="fitMode">
              <option value="fit" ${(slide.fitMode || 'fit') === 'fit' ? 'selected' : ''}>Fit</option>
              <option value="fill" ${slide.fitMode === 'fill' ? 'selected' : ''}>Fill</option>
              <option value="stretch" ${slide.fitMode === 'stretch' ? 'selected' : ''}>Stretch</option>
            </select>
          </div>
          <div>
            <label>Position</label>
            <select data-field="position">
              <option value="center" ${(slide.position || 'center') === 'center' ? 'selected' : ''}>Center</option>
              <option value="top" ${slide.position === 'top' ? 'selected' : ''}>Top</option>
              <option value="bottom" ${slide.position === 'bottom' ? 'selected' : ''}>Bottom</option>
            </select>
          </div>
        </div>
        <div class="slide-actions">
          <button class="btn-remove" title="Remove slide" aria-label="Delete slide">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <path d="M3 6h18"/>
              <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6"/>
              <path d="M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>
              <line x1="10" y1="11" x2="10" y2="17"/>
              <line x1="14" y1="11" x2="14" y2="17"/>
            </svg>
          </button>
        </div>
      </div>
    `

    // Subtitle editing
    card.querySelector('.subtitle-input').addEventListener('input', (e) => {
      state.slides[index].subtitle = e.target.value
    })

    // Image query editing
    card.querySelector('.image-query-input').addEventListener('input', (e) => {
      state.slides[index].imageQuery = e.target.value
    })

    // Fit mode / position selects — update preview thumbnail live
    card.querySelectorAll('[data-field]').forEach((el) => {
      el.addEventListener('change', () => {
        state.slides[index][el.dataset.field] = el.value
        if (el.dataset.field === 'fitMode') {
          // Reset crop and zoom on mode change, re-render to add/remove drag
          state.slides[index].cropX = 0.5
          state.slides[index].cropY = 0.5
          state.slides[index].zoom = 1.0
          renderPreview()
          return
        }
        const img = card.querySelector('.slide-thumb')
        if (img) img.setAttribute('style', thumbFitStyle(state.slides[index]))
      })
    })

    // Drag-to-pan + pinch-to-zoom for fill mode
    if (isFill) {
      const thumbContainer = card.querySelector('.slide-thumb-container')
      const img = card.querySelector('.slide-thumb')
      let dragging = false
      let startX, startY, startCropX, startCropY

      // Single pointer drag (mouse + single-touch)
      let pinchStartDist = 0
      let pinchStartZoom = 1
      let pinching = false

      const updateImg = () => {
        const cx = ((slide.cropX ?? 0.5) * 100).toFixed(1)
        const cy = ((slide.cropY ?? 0.5) * 100).toFixed(1)
        const z = slide.zoom ?? 1
        img.style.objectPosition = `${cx}% ${cy}%`
        img.style.transform = `scale(${z})`
        img.style.transformOrigin = `${cx}% ${cy}%`
      }

      const distance = (t1, t2) => {
        const dx = t1.clientX - t2.clientX
        const dy = t1.clientY - t2.clientY
        return Math.sqrt(dx * dx + dy * dy)
      }

      const onStart = (e) => {
        if (e.touches && e.touches.length === 2) {
          // Pinch start
          e.preventDefault()
          pinching = true
          dragging = false
          pinchStartDist = distance(e.touches[0], e.touches[1])
          pinchStartZoom = slide.zoom ?? 1
          return
        }
        e.preventDefault()
        dragging = true
        pinching = false
        const pt = e.touches ? e.touches[0] : e
        startX = pt.clientX
        startY = pt.clientY
        startCropX = slide.cropX ?? 0.5
        startCropY = slide.cropY ?? 0.5
        thumbContainer.classList.add('dragging-crop')
      }

      const onMove = (e) => {
        if (pinching && e.touches && e.touches.length === 2) {
          e.preventDefault()
          const dist = distance(e.touches[0], e.touches[1])
          const ratio = dist / (pinchStartDist || 1)
          slide.zoom = Math.max(1, Math.min(3, pinchStartZoom * ratio))
          updateImg()
          return
        }
        if (!dragging) return
        e.preventDefault()
        const pt = e.touches ? e.touches[0] : e
        const dx = pt.clientX - startX
        const dy = pt.clientY - startY
        // Convert pixel delta to 0-1 range (invert: drag right = show left part)
        const rect = img.getBoundingClientRect()
        const newCropX = Math.max(0, Math.min(1, startCropX - dx / rect.width))
        const newCropY = Math.max(0, Math.min(1, startCropY - dy / rect.height))
        slide.cropX = newCropX
        slide.cropY = newCropY
        updateImg()
      }

      const onEnd = (e) => {
        if (e && e.touches && e.touches.length < 2) pinching = false
        dragging = false
        thumbContainer.classList.remove('dragging-crop')
      }

      // Trackpad pinch zoom (browsers send wheel events with ctrlKey for pinch)
      const onWheel = (e) => {
        e.preventDefault()
        const delta = e.deltaY
        // Pinch (ctrlKey) is more sensitive; regular scroll-wheel is coarser
        const factor = e.ctrlKey ? 0.02 : 0.005
        const newZoom = Math.max(1, Math.min(3, (slide.zoom ?? 1) - delta * factor))
        slide.zoom = newZoom
        updateImg()
      }

      thumbContainer.addEventListener('mousedown', onStart)
      thumbContainer.addEventListener('touchstart', onStart, { passive: false })
      thumbContainer.addEventListener('wheel', onWheel, { passive: false })
      window.addEventListener('mousemove', onMove)
      window.addEventListener('touchmove', onMove, { passive: false })
      window.addEventListener('mouseup', onEnd)
      window.addEventListener('touchend', onEnd)
    }

    // Search images
    card.querySelector('.btn-search').addEventListener('click', async (e) => {
      const btn = e.target
      if (btn.classList.contains('loading')) return
      btn.classList.add('loading')
      btn.textContent = '...'

      try {
        const query = state.slides[index].imageQuery || state.slides[index].subtitle
        const formData = new FormData()
        formData.append('query', query)

        const res = await fetch('/api/search-images', { method: 'POST', body: formData })
        if (res.ok) {
          const data = await res.json()
          if (data.image_urls.length > 0) {
            state.slides[index].imageUrls = data.image_urls
            state.slides[index].imageIndex = 0
            state.slides[index].imageUrl = data.image_urls[0]
            state.slides[index].uploadedFile = null
            renderPreview()
          }
        }
      } catch { /* ignore */ }
      finally {
        btn.classList.remove('loading')
        btn.textContent = 'Search'
      }
    })

    // Previous image
    card.querySelector('.btn-prev').addEventListener('click', () => {
      if (slide.imageUrls.length < 2) return
      slide.imageIndex = (slide.imageIndex - 1 + slide.imageUrls.length) % slide.imageUrls.length
      slide.imageUrl = slide.imageUrls[slide.imageIndex]
      slide.uploadedFile = null
      renderPreview()
    })

    // Next image
    card.querySelector('.btn-next').addEventListener('click', () => {
      if (slide.imageUrls.length < 2) return
      slide.imageIndex = (slide.imageIndex + 1) % slide.imageUrls.length
      slide.imageUrl = slide.imageUrls[slide.imageIndex]
      slide.uploadedFile = null
      renderPreview()
    })

    // Upload image
    const uploadInput = card.querySelector('.upload-input')
    card.querySelector('.btn-upload-small').addEventListener('click', () => {
      uploadInput.click()
    })
    uploadInput.addEventListener('change', () => {
      if (uploadInput.files.length > 0) {
        state.slides[index].uploadedFile = uploadInput.files[0]
        state.slides[index].imageUrl = null
        renderPreview()
      }
    })

    // Remove slide
    card.querySelector('.btn-remove').addEventListener('click', () => {
      state.slides.splice(index, 1)
      renderPreview()
      showPreview()
    })

    // Drag-and-drop reorder via the card handle
    const handle = card.querySelector('.card-drag-handle')
    handle.addEventListener('dragstart', (e) => {
      e.dataTransfer.effectAllowed = 'move'
      e.dataTransfer.setData('text/plain', String(index))
      card.classList.add('dragging-card')
    })
    handle.addEventListener('dragend', () => {
      card.classList.remove('dragging-card')
      document.querySelectorAll('.preview-card').forEach((c) => {
        c.classList.remove('drag-over-top', 'drag-over-bottom')
      })
    })

    card.addEventListener('dragover', (e) => {
      e.preventDefault()
      e.dataTransfer.dropEffect = 'move'
      const rect = card.getBoundingClientRect()
      const midY = rect.top + rect.height / 2
      card.classList.remove('drag-over-top', 'drag-over-bottom')
      if (e.clientY < midY) {
        card.classList.add('drag-over-top')
      } else {
        card.classList.add('drag-over-bottom')
      }
    })

    card.addEventListener('dragleave', () => {
      card.classList.remove('drag-over-top', 'drag-over-bottom')
    })

    card.addEventListener('drop', (e) => {
      e.preventDefault()
      const sourceIndex = parseInt(e.dataTransfer.getData('text/plain'), 10)
      if (isNaN(sourceIndex) || sourceIndex === index) {
        card.classList.remove('drag-over-top', 'drag-over-bottom')
        return
      }
      const rect = card.getBoundingClientRect()
      const midY = rect.top + rect.height / 2
      let targetIndex = e.clientY < midY ? index : index + 1
      const [moved] = state.slides.splice(sourceIndex, 1)
      if (sourceIndex < targetIndex) targetIndex--
      state.slides.splice(targetIndex, 0, moved)
      renderPreview()
    })

    list.appendChild(card)
  })
}
