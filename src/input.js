// Mouse deltas are already integrated over a frame. Stick and keyboard turn
// rates are expressed in radians per second and need the frame duration.
const controls = new Set([
  'KeyW','KeyA','KeyS','KeyD','ShiftLeft','ShiftRight','Space','KeyQ','KeyE',
  'Digit1','Digit2','Digit3','KeyR','KeyC','ArrowUp','ArrowDown','ArrowLeft',
  'ArrowRight','KeyI','KeyJ','KeyK','KeyL','KeyU','KeyO','KeyH','KeyY',
  'KeyN','Tab','KeyP','Escape'
])
const empty = () => ({
  x:0,z:0,dx:0,dy:0,fire:false,focus:false,jet:false,
  dash:false,special:false,cycle:0,slot:-1
})
const signed = x => Math.min(1,Math.max(-1,x))

function stick(pad, offset, aim) {
  const x = pad.axes[offset] || 0, y = pad.axes[offset+1] || 0
  const length = Math.hypot(x,y)
  if (length < .16) return [0,0]
  // A radial dead zone keeps diagonal inputs consistent. A gentle response
  // curve leaves space for small aim corrections around stick center.
  const amount = ((Math.min(1,length)-.16)/.84) ** (aim ? 1.5 : 1)
  return [x*amount/length, y*amount/length]
}

function controller() {
  try {
    return [...(navigator.getGamepads?.() || [])].find(p => p?.connected && p.mapping === 'standard')
  } catch {
    // Embedded browsers may disable the Gamepad API.
    return null
  }
}

export class Input {
  constructor(canvas, pauseCallback, isPlaying, sensitivity = () => 1) {
    this.canvas = canvas
    this.pauseCallback = pauseCallback
    this.isPlaying = isPlaying
    this.sensitivity = sensitivity
    this.locked = this.wantLock = this.pausing = false
    this.keys = new Set()
    this.taps = new Set()
    this.clear()

    window.addEventListener('keydown', e => {
      if (!isPlaying() || !controls.has(e.code) || e.altKey || e.metaKey || e.ctrlKey) return
      e.preventDefault()
      if (e.repeat || this.keys.has(e.code)) return
      if (['Tab','KeyP','Escape'].includes(e.code)) return this._pause()
      this.keys.add(e.code)
      this.taps.add(e.code)
    })
    window.addEventListener('keyup', e => this.keys.delete(e.code))
    window.addEventListener('blur', () => this._pause())
    document.addEventListener('visibilitychange', () => {
      if (document.hidden) this._pause()
    })
    document.addEventListener('pointerlockchange', () => {
      if (document.pointerLockElement === canvas) {
        // Release a delayed grant that arrived after the match ended.
        if (!this.wantLock) document.exitPointerLock()
        else this.locked = true
      } else if (this.locked) {
        this.locked = false
        this._pause()
      }
    })

    canvas.addEventListener('contextmenu', e => { if (isPlaying()) e.preventDefault() })
    canvas.addEventListener('mousedown', e => {
      if (!isPlaying() || e.button > 2) return
      e.preventDefault()
      this.mx = e.clientX
      this.my = e.clientY
      this.buttons |= 1 << e.button
      this.clicks |= 1 << e.button
    })
    window.addEventListener('mouseup', e => { this.buttons &= ~(1 << e.button) })
    document.addEventListener('mousemove', e => {
      if (!isPlaying()) return
      if (document.pointerLockElement === canvas) {
        this.dx += e.movementX
        this.dy += e.movementY
      } else if (this.buttons) {
        // Any button can drag when pointer lock is unavailable. Middle drag
        // aims without firing or engaging target tracking.
        this.dx += e.clientX - this.mx
        this.dy += e.clientY - this.my
        this.mx = e.clientX
        this.my = e.clientY
      }
    })
    canvas.addEventListener('wheel', e => {
      if (!isPlaying() || e.ctrlKey || !e.deltaY) return
      e.preventDefault()
      if (e.timeStamp - this.lastWheel < 85) return
      this.lastWheel = e.timeStamp
      this.wheel = Math.sign(e.deltaY)
    }, {passive:false})
  }

  clear() {
    this.keys.clear()
    this.taps.clear()
    this.buttons = this.clicks = this.dx = this.dy = this.wheel = 0
    this.lastWheel = -Infinity
    this.previous = 0
  }

  lock() {
    this.clear()
    if (controller()?.buttons[9]?.pressed) this.previous = 1 << 9
    this.wantLock = true
    this.pausing = false
    this.locked = document.pointerLockElement === this.canvas
    if (!this.locked) {
      // Browser versions return either void or a Promise. A denied request
      // still leaves drag look, keyboard and controller available.
      try { this.canvas.requestPointerLock?.()?.catch(() => {}) } catch {}
    }
  }

  release() {
    this.wantLock = this.locked = false
    this.clear()
    if (document.pointerLockElement === this.canvas) document.exitPointerLock()
  }

  _pause() {
    if (this.pausing || !this.isPlaying()) return
    this.pausing = true
    this.release()
    this.pauseCallback()
  }

  read(dt, duel) {
    const one = empty(), two = empty()
    if (!this.isPlaying() || this.pausing) return [one,two]
    const held = code => this.keys.has(code) || this.taps.has(code)
    const tap = code => this.taps.has(code)
    const arrowsX = held('ArrowRight') - held('ArrowLeft')
    const arrowsY = held('ArrowDown') - held('ArrowUp')
    const turn = this.sensitivity()
    const horizontal = dt * turn * 2.55, vertical = dt * turn * 1.58
    one.x = held('KeyD') - held('KeyA')
    one.z = held('KeyW') - held('KeyS')
    one.dx = this.dx * turn * .0023
    one.dy = this.dy * turn * .0023
    one.fire = !!((this.buttons | this.clicks) & 1)
    one.focus = !!((this.buttons | this.clicks) & 4)
    one.jet = held('Space')
    one.dash = tap('ShiftLeft') || (!duel && tap('ShiftRight'))
    one.special = tap('KeyE')
    one.cycle = this.wheel || +tap('KeyQ')
    for (let i = 0; i < 3; i++) if (tap('Digit'+(i+1))) one.slot = i
    if (duel) {
      two.x = arrowsX
      two.z = held('ArrowUp') - held('ArrowDown')
      two.dx = horizontal * (held('KeyL') - held('KeyJ'))
      two.dy = vertical * (held('KeyK') - held('KeyI'))
      two.fire = held('KeyU')
      two.focus = held('KeyO')
      two.jet = held('KeyN')
      two.dash = tap('ShiftRight')
      two.special = tap('KeyH')
      two.cycle = +tap('KeyY')
    } else {
      one.dx += horizontal * arrowsX
      one.dy += vertical * arrowsY
      one.fire ||= held('KeyR')
      one.focus ||= held('KeyC')
    }
    this.taps.clear()
    this.dx = this.dy = this.wheel = this.clicks = 0

    const pad = controller()
    if (pad) {
      const player = duel ? two : one
      let mask = 0
      for (let i = 0; i < 10; i++) {
        const b = pad.buttons[i]
        if (b && (b.pressed || b.value > .3)) mask |= 1 << i
      }
      const edge = mask & ~this.previous
      this.previous = mask
      if (edge & (1 << 9)) {
        this._pause()
        return [empty(),empty()]
      }
      const [x,y] = stick(pad,0,false)
      const [dx,dy] = stick(pad,2,true)
      player.x = signed(player.x+x)
      player.z = signed(player.z-y)
      player.dx += dx * horizontal
      player.dy += dy * vertical
      player.fire ||= !!(mask & (1 << 7))
      player.focus ||= !!(mask & (1 << 6))
      player.jet ||= !!(mask & 1)
      player.dash ||= !!(edge & (1 << 1))
      player.special ||= !!(edge & (1 << 2))
      if (edge & ((1 << 3) | (1 << 5))) player.cycle = 1
      if (edge & (1 << 4)) player.cycle = -1
    } else this.previous = 0
    return [one,two]
  }
}
