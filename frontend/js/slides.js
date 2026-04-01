import { state, updateUI } from './app.js'

let dragSourceIndex = null

export function renderSlides() {
  const list = document.getElementById('slide-list')
  list.innerHTML = ''

  state.slides.forEach((slide, index) => {
    const card = document.createElement('div')
    card.className = 'slide-card'
    card.draggable = true
    card.dataset.index = index

    const isVideo = slide.type === 'video'

    card.innerHTML = `
      <div class="drag-handle" title="Drag to reorder">&#x2630;</div>
      <div class="slide-thumb-container">
        ${isVideo
          ? `<video class="slide-thumb" src="${slide.objectUrl}" muted></video>`
          : `<img class="slide-thumb" src="${slide.thumbUrl || slide.objectUrl}" alt="Slide ${index + 1}">`
        }
        ${isVideo ? '<span class="slide-badge">Video</span>' : ''}
        <span class="slide-number">${index + 1}</span>
      </div>
      <div class="slide-fields">
        <textarea
          placeholder="Subtitle text for this slide..."
          data-field="subtitle"
        >${slide.subtitle}</textarea>
        <div class="slide-options">
          <div>
            <label>Duration (s)</label>
            <input type="number" min="0.5" step="0.5"
              placeholder="Auto"
              data-field="duration"
              value="${slide.duration || ''}">
          </div>
          ${!isVideo ? `
          <div>
            <label>Fit</label>
            <select data-field="fitMode">
              <option value="fit" ${slide.fitMode === 'fit' ? 'selected' : ''}>Fit</option>
              <option value="fill" ${slide.fitMode === 'fill' ? 'selected' : ''}>Fill</option>
              <option value="stretch" ${slide.fitMode === 'stretch' ? 'selected' : ''}>Stretch</option>
            </select>
          </div>
          <div>
            <label>Position</label>
            <select data-field="position">
              <option value="center" ${slide.position === 'center' ? 'selected' : ''}>Center</option>
              <option value="top" ${slide.position === 'top' ? 'selected' : ''}>Top</option>
              <option value="bottom" ${slide.position === 'bottom' ? 'selected' : ''}>Bottom</option>
            </select>
          </div>
          ` : ''}
        </div>
      </div>
      <div class="slide-actions">
        <button class="btn-remove" title="Remove slide">&times;</button>
      </div>
    `

    // Field change listeners
    card.querySelectorAll('[data-field]').forEach((el) => {
      const field = el.dataset.field
      const event = el.tagName === 'TEXTAREA' ? 'input' : 'change'
      el.addEventListener(event, () => {
        if (field === 'duration') {
          state.slides[index].duration = el.value ? parseFloat(el.value) : null
        } else {
          state.slides[index][field] = el.value
        }
      })
    })

    // Remove button
    card.querySelector('.btn-remove').addEventListener('click', () => {
      URL.revokeObjectURL(slide.objectUrl)
      state.slides.splice(index, 1)
      updateUI()
    })

    // Drag events
    card.addEventListener('dragstart', (e) => {
      dragSourceIndex = index
      card.classList.add('dragging')
      e.dataTransfer.effectAllowed = 'move'
    })

    card.addEventListener('dragend', () => {
      card.classList.remove('dragging')
      dragSourceIndex = null
      list.querySelectorAll('.slide-card').forEach((c) => {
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
      card.classList.remove('drag-over-top', 'drag-over-bottom')
      if (dragSourceIndex === null || dragSourceIndex === index) return

      const rect = card.getBoundingClientRect()
      const midY = rect.top + rect.height / 2
      let targetIndex = e.clientY < midY ? index : index + 1

      const [moved] = state.slides.splice(dragSourceIndex, 1)
      if (dragSourceIndex < targetIndex) targetIndex--
      state.slides.splice(targetIndex, 0, moved)
      renderSlides()
    })

    // Generate video thumbnail for videos
    if (isVideo) {
      const video = card.querySelector('video')
      video.addEventListener('loadeddata', () => {
        video.currentTime = 0.1
      })
    }

    list.appendChild(card)
  })
}
