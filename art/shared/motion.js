import { $, preview } from '../Uller/shared/player.js'

// Each chassis supplies its own footprint and initial camera angles.
export function libraryPlayer(motion, options) {
  const clips = new Map(motion.clips.map(clip => [clip.name, clip]))
  const buttons = new Map()
  const groups = new Map()
  const narrow = matchMedia('(max-width:760px)')
  const library = $('library')
  const seconds = motion.playlist.reduce((sum,name) => sum + clips.get(name).frames,0) / motion.fps
  $('count').textContent = clips.size
  $('total').textContent = seconds.toFixed(1) + ' 秒'

  function toggleDrawer(open) {
    library.classList.toggle('open', open)
    $('show').setAttribute('aria-expanded', open)
    $('dismiss').hidden = !open
    $('workspace').inert = open
    if (open) $('hide').focus()
    else if (narrow.matches) $('show').focus()
  }

  // Build the library before the 3D download finishes. A selection during
  // loading becomes the first sequence once the skeleton is ready.
  let requested = motion.playlist
  let start
  function prepare() {
    $('show').disabled = $('all').disabled = false
    $('show').onclick = () => toggleDrawer(true)
    $('dismiss').onclick = $('hide').onclick = () => toggleDrawer(false)
    narrow.addEventListener('change', () => toggleDrawer(false))
    document.addEventListener('keydown', e => {
      if (e.code === 'Escape' && library.classList.contains('open')) toggleDrawer(false)
    })
    function choose(name) {
      $('all').setAttribute('aria-pressed', !name)
      for (const [key,button] of buttons) button.setAttribute('aria-pressed', key === name)
      if (narrow.matches) toggleDrawer(false)
      requested = name ? [name] : motion.playlist
      start?.(requested)
      change(requested[0], requested[1])
    }
    $('all').onclick = () => choose()
    for (const { group, name, label, frames } of clips.values()) {
      if (!groups.has(group)) {
        const row = document.createElement('div')
        const heading = document.createElement('h2')
        heading.textContent = group
        row.append(heading)
        $('groups').append(row)
        groups.set(group,row)
      }
      const button = document.createElement('button')
      button.textContent = label
      button.dataset.clip = name
      button.title = label + ' · ' + (frames/motion.fps).toFixed(2) + ' 秒 · 单独循环'
      button.onclick = () => choose(name)
      groups.get(group).append(button)
      buttons.set(name, button)
    }
    choose()
  }

  function init(select) {
    start = select
    start(requested)
  }

  function change(name, next) {
    $('mode').textContent = next ? '连播' : '循环'
    $('current').textContent = clips.get(name).label
    $('endFrame').textContent = clips.get(name).frames
    $('following').textContent = next ? '下一段 · ' + clips.get(next).label : ''
    for (const [key,button] of buttons) button.setAttribute('aria-current',key === name)
  }

  function tick(frame,frames) {
    $('now').style.setProperty('--progress', (100*(frame+1)/frames)+'%')
  }

  prepare()
  preview({fps: motion.fps, init, change, tick, ground:motion.ground, ...options})
}
