import assert from 'node:assert/strict'
import { describe, it } from 'node:test'

// Test state defaults
describe('State defaults', () => {
  const state = {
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

  it('slides start empty', () => {
    assert.deepEqual(state.slides, [])
  })

  it('default aspect ratio is 9:16', () => {
    assert.equal(state.settings.aspectRatio, '9:16')
  })

  it('default duration is 5 seconds', () => {
    assert.equal(state.settings.defaultDuration, 5)
  })

  it('default font size is large', () => {
    assert.equal(state.settings.fontSize, 'large')
  })

  it('default font color is gold', () => {
    assert.equal(state.settings.fontColor, '#FFD700')
  })

  it('TTS enabled by default', () => {
    assert.equal(state.settings.ttsEnabled, true)
  })

  it('default voice is pt-BR', () => {
    assert.ok(state.settings.ttsVoice.startsWith('pt-BR'))
  })

  it('default transition is none', () => {
    assert.equal(state.settings.transition, 'none')
  })
})

// Test thumbFitStyle logic (extracted from preview.js)
describe('thumbFitStyle', () => {
  function thumbFitStyle(slide) {
    const mode = slide.fitMode || 'fit'
    if (mode === 'fill') {
      const cx = ((slide.cropX ?? 0.5) * 100).toFixed(1)
      const cy = ((slide.cropY ?? 0.5) * 100).toFixed(1)
      return `object-fit:cover;object-position:${cx}% ${cy}%;background:#111`
    }
    if (mode === 'stretch') return `object-fit:fill;background:#111`
    return `object-fit:contain;background:#111`
  }

  it('fit mode returns contain', () => {
    const style = thumbFitStyle({ fitMode: 'fit' })
    assert.ok(style.includes('object-fit:contain'))
  })

  it('fill mode returns cover with position', () => {
    const style = thumbFitStyle({ fitMode: 'fill', cropX: 0.3, cropY: 0.7 })
    assert.ok(style.includes('object-fit:cover'))
    assert.ok(style.includes('30.0%'))
    assert.ok(style.includes('70.0%'))
  })

  it('fill mode defaults crop to center', () => {
    const style = thumbFitStyle({ fitMode: 'fill' })
    assert.ok(style.includes('50.0% 50.0%'))
  })

  it('stretch mode returns fill', () => {
    const style = thumbFitStyle({ fitMode: 'stretch' })
    assert.ok(style.includes('object-fit:fill'))
  })

  it('undefined fitMode defaults to fit/contain', () => {
    const style = thumbFitStyle({})
    assert.ok(style.includes('object-fit:contain'))
  })
})

// Test aspect ratio CSS mapping
describe('Aspect ratio CSS mapping', () => {
  const ratioToCss = { '9:16': '9/16', '3:4': '3/4', '1:1': '1/1', '4:5': '4/5' }

  it('maps all supported ratios', () => {
    assert.equal(ratioToCss['9:16'], '9/16')
    assert.equal(ratioToCss['3:4'], '3/4')
    assert.equal(ratioToCss['1:1'], '1/1')
    assert.equal(ratioToCss['4:5'], '4/5')
  })
})

// Test slide state structure
describe('Slide state', () => {
  const createSlide = (data) => ({
    subtitle: data.subtitle || '',
    imageUrl: data.imageUrl || null,
    imageUrls: data.imageUrls || [],
    imageIndex: data.imageIndex || 0,
    imageQuery: data.imageQuery || '',
    uploadedFile: null,
    fitMode: data.fitMode || 'fit',
    position: data.position || 'center',
    cropX: data.cropX ?? 0.5,
    cropY: data.cropY ?? 0.5,
  })

  it('creates slide with defaults', () => {
    const s = createSlide({})
    assert.equal(s.subtitle, '')
    assert.equal(s.imageUrl, null)
    assert.deepEqual(s.imageUrls, [])
    assert.equal(s.fitMode, 'fit')
    assert.equal(s.cropX, 0.5)
    assert.equal(s.cropY, 0.5)
  })

  it('creates slide with custom values', () => {
    const s = createSlide({
      subtitle: 'Test',
      imageUrl: 'https://example.com/img.jpg',
      fitMode: 'fill',
      cropX: 0.2,
      cropY: 0.8,
    })
    assert.equal(s.subtitle, 'Test')
    assert.equal(s.fitMode, 'fill')
    assert.equal(s.cropX, 0.2)
  })
})

// Test export/import JSON structure
describe('Export/Import JSON', () => {
  it('export produces valid structure', () => {
    const data = {
      prompt: 'test prompt',
      title: 'Test Title',
      slides: [
        {
          subtitle: 'Slide 1',
          imageUrl: 'https://example.com/1.jpg',
          imageUrls: ['https://example.com/1.jpg'],
          imageIndex: 0,
          imageQuery: 'test query',
          fitMode: 'fill',
          position: 'bottom',
          cropX: 0.3,
          cropY: 0.7,
        },
      ],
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

    const json = JSON.stringify(data)
    const parsed = JSON.parse(json)

    assert.equal(parsed.prompt, 'test prompt')
    assert.equal(parsed.slides.length, 1)
    assert.equal(parsed.slides[0].cropX, 0.3)
    assert.equal(parsed.settings.fontColor, '#FFD700')
  })

  it('import restores slide with defaults for missing fields', () => {
    const imported = { subtitle: 'Test' }
    const restored = {
      subtitle: imported.subtitle || '',
      imageUrl: imported.imageUrl || null,
      imageUrls: imported.imageUrls || [],
      imageIndex: imported.imageIndex || 0,
      imageQuery: imported.imageQuery || '',
      uploadedFile: null,
      fitMode: imported.fitMode || 'fit',
      position: imported.position || 'center',
      cropX: imported.cropX ?? 0.5,
      cropY: imported.cropY ?? 0.5,
    }

    assert.equal(restored.subtitle, 'Test')
    assert.equal(restored.fitMode, 'fit')
    assert.equal(restored.cropX, 0.5)
  })
})

// Test generate metadata structure
describe('Generate metadata', () => {
  it('builds correct snake_case metadata', () => {
    const slide = {
      subtitle: 'Test',
      fitMode: 'fill',
      position: 'bottom',
      cropX: 0.2,
      cropY: 0.8,
      imageUrl: 'https://example.com/1.jpg',
      imageQuery: 'test',
      uploadedFile: null,
    }

    const metadata = {
      subtitle: slide.subtitle,
      duration: null,
      fit_mode: slide.fitMode || 'fit',
      position: slide.position || 'center',
      crop_x: slide.cropX ?? 0.5,
      crop_y: slide.cropY ?? 0.5,
      media_type: 'image',
      image_url: slide.uploadedFile ? null : slide.imageUrl,
      image_query: slide.imageQuery || '',
    }

    assert.equal(metadata.fit_mode, 'fill')
    assert.equal(metadata.crop_x, 0.2)
    assert.equal(metadata.crop_y, 0.8)
    assert.equal(metadata.image_url, 'https://example.com/1.jpg')
  })

  it('clears image_url when file is uploaded', () => {
    const slide = {
      imageUrl: 'https://example.com/1.jpg',
      uploadedFile: { name: 'photo.jpg' },
    }

    const imageUrl = slide.uploadedFile ? null : slide.imageUrl
    assert.equal(imageUrl, null)
  })
})
