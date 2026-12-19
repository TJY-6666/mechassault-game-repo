// Original Web Audio score and effects. No samples, network requests or timers.
const hz = n => 440 * 2 ** ((n - 69) / 12)
const vary = (lo, hi) => lo + Math.random() * (hi - lo)
const clamp = (x, a, b) => Math.max(a, Math.min(b, x))

// Root, spread voicing, and fragments of the top line in sixteenth notes.
const phrases = [
  [38, [50, 57, 65, 76], [[0, 74], [6, 69], [10, 72], [13, 76]]],
  [34, [50, 53, 60, 69], [[0, 77], [8, 76], [12, 72]]],
  [41, [48, 57, 64, 72], [[2, 69], [6, 72], [11, 79]]],
  [36, [48, 55, 62, 64], [[0, 76], [6, 74], [10, 67]]],
  [38, [50, 57, 60, 65], [[0, 74], [6, 69], [10, 72], [13, 76]]],
  [31, [50, 55, 58, 65], [[0, 77], [5, 81], [10, 79], [14, 74]]],
  [34, [50, 53, 60, 69], [[3, 72], [6, 74], [10, 77]]],
  [33, [45, 52, 58, 61], [[0, 76], [6, 73], [11, 69], [14, 73]]]
]

// Coalesce simultaneous sounds from e.g. a collapsing block or a salvo.
const gaps = {
  hover: .045, step: .085, pulse: .042, arc: .08, burst: .05, volley: .09,
  nova: .08, lance: .07, hit: .09, impact: .047, break: .09, boom: .075,
  warn: .7, lock: .35, ready: .35, win: 1.8, lose: 1.8
}

export class Sound {
  constructor() {
    this.mode = 'menu'
    this.muted = false
    this.last = Object.create(null)
  }

  // Must be invoked synchronously in a trusted input event.
  unlock() {
    if (!this.ctx) {
      const Context = globalThis.AudioContext || globalThis.webkitAudioContext
      if (!Context) return
      try {
        this.ctx = new Context({ latencyHint: 'interactive' })
      } catch {
        return
      }
      this._setup()
      this._startScore()
    }
    if (this.ctx.state !== 'running') this.ctx.resume().catch(() => {})
  }

  _gain(output, volume = 1) {
    const g = this.ctx.createGain()
    g.gain.value = volume
    g.connect(output)
    return g
  }

  _pan(output, pan) {
    if (!pan) return output
    const p = this.ctx.createStereoPanner()
    p.pan.value = clamp(pan, -1, 1)
    p.connect(output)
    return p
  }

  _setup() {
    const c = this.ctx
    this.main = this._gain(c.destination, this.muted ? 0 : .79)
    // Tame the short peaks that can slip past compressor attack when multiple
    // impacts coincide. Feed the curve at half scale for 6 dB of headroom.
    const saturate = c.createWaveShaper()
    saturate.curve = Float32Array.from({length: 2049}, (_, i) => Math.tanh((i - 1024) / 512))
    saturate.connect(this.main)
    const limiter = c.createDynamicsCompressor()
    limiter.threshold.value = -14
    limiter.knee.value = 12
    limiter.ratio.value = 8
    limiter.attack.value = .003
    limiter.release.value = .17
    limiter.connect(this._gain(saturate, .5))
    const hp = c.createBiquadFilter()
    hp.type = 'highpass'
    hp.frequency.value = 30
    hp.Q.value = .66
    hp.connect(limiter)
    this.mix = c.createBiquadFilter()
    this.mix.type = 'lowpass'
    this.mix.frequency.value = 10500
    this.mix.Q.value = .65
    this.mix.connect(hp)

    // Short, dark stereo reflections for scale. Feedback loses treble each pass.
    this.room = this._gain(this.mix)
    for (const [pan, time] of [[-.75, .145], [.75, .247]]) {
      const tap = c.createDelay(.5)
      tap.delayTime.value = time
      const filter = c.createBiquadFilter()
      filter.type = 'bandpass'
      filter.frequency.value = 1200
      filter.Q.value = .28
      this.room.connect(tap)
      tap.connect(filter)
      filter.connect(this._gain(tap, .32))
      filter.connect(this._gain(this._pan(this.mix, pan), .23))
    }
    this.noise = c.createBuffer(1, c.sampleRate * 3, c.sampleRate)
    const data = this.noise.getChannelData(0)
    for (let i = 0; i < data.length; i++) data[i] = vary(-1, 1)

    const wave = (...partials) => c.createPeriodicWave(
      new Float32Array(partials.length + 1), Float32Array.of(0, ...partials)
    )
    this.pad = wave(1, -.43, .24, -.17, .065, -.042, .023, -.012)
    this.bell = wave(1, .12, .035, .073, .012, .015)
    this.motor = wave(1, -.62, .52, -.32, .3, -.18, .12, -.09, .06, -.05, .04, -.02)
    this.fx = this._gain(this.mix)
    // A short, procedurally synthesized stereo impulse spreads metallic
    // transients into the space around the player.
    const impulse = c.createBuffer(2, Math.floor(.81 * c.sampleRate), c.sampleRate)
    for (let channel = 0; channel < 2; channel++) {
      const ir = impulse.getChannelData(channel)
      for (let i = Math.floor(.021 * c.sampleRate); i < ir.length; i++) {
        ir[i] = vary(-1, 1) * (1 - i / ir.length) ** 3
      }
    }
    const reverb = c.createConvolver()
    reverb.buffer = impulse
    const send = c.createBiquadFilter()
    send.type = 'bandpass'
    send.frequency.value = 1150
    send.Q.value = .25
    send.connect(reverb)
    reverb.connect(this.mix)
    this.fx.connect(this._gain(send, .43))
    this.room.connect(this._gain(send, .68))
  }

  mute(value) {
    this.muted = Boolean(value)
    if (!this.ctx) return
    this.main.gain.setTargetAtTime(this.muted ? 0 : .79, this.ctx.currentTime, .012)
  }

  setMode(mode) {
    if (this.mode === mode) return
    this.mode = mode
    if (!this.ctx) return
    this._startScore()
    if (mode === 'win' || mode === 'lose') this.play(mode)
  }

  _startScore() {
    const t = this.ctx.currentTime
    if (this.score) this.score.gain.setTargetAtTime(0, t, .09)
    this.score = null
    if (this.mode !== 'battle' && this.mode !== 'menu') return
    this.score = this._gain(this.room, 0)
    this.score.gain.setTargetAtTime(this.mode === 'menu' ? .56 : .72, t, .18)
    this.drive = this._gain(this.score, 0)
    this.intensity = 0
    this.step = 0
    this.next = t + .035
  }

  // Audio-clock lookahead keeps the rhythm independent of the render rate.
  tick(dt, intensity = 0) {
    if (!this.score || this.muted || this.ctx.state !== 'running') return
    const now = this.ctx.currentTime
    const combat = this.mode === 'battle'
    const beat = 60 / (combat ? 114 : 78)
    const target = combat ? clamp(intensity, 0, 1) : 0
    this.intensity += (target - this.intensity) * (1 - Math.exp(-dt * 3))
    this.drive.gain.setTargetAtTime(this.intensity, now, .06)
    if (this.next < now) this.next = now + .008
    while (this.next < now + .22) {
      this._scoreStep(this.step++, this.next, beat, combat)
      this.next += beat / 4
    }
  }

  // Envelopes start and end at zero. A noise voice sweeps the center
  // frequency of a bandpass instead of changing oscillator pitch.
  _voice(out, type, t, from, to, length, level, attack = .005, hold = 0, glide = .58, q = .65) {
    const c = this.ctx
    const env = this._gain(out)
    const end = t + length
    const release = t + Math.max(attack, length * hold)
    env.gain.setValueAtTime(0, t)
    env.gain.linearRampToValueAtTime(level, t + attack)
    env.gain.linearRampToValueAtTime(level * .85, release)
    env.gain.exponentialRampToValueAtTime(level * .008, end - .006)
    env.gain.linearRampToValueAtTime(0, end)
    let src, freq
    if (type === 'noise') {
      src = c.createBufferSource()
      src.buffer = this.noise
      const filter = c.createBiquadFilter()
      filter.type = 'bandpass'
      filter.Q.value = q
      src.connect(filter)
      filter.connect(env)
      freq = filter.frequency
    } else {
      src = c.createOscillator()
      if (typeof type === 'string') src.type = type
      else src.setPeriodicWave(type)
      src.connect(env)
      freq = src.frequency
    }
    freq.setValueAtTime(from, t)
    if (from !== to) freq.exponentialRampToValueAtTime(to, t + length * glide)
    if (type === 'noise') src.start(t, vary(0, 3 - length))
    else src.start(t)
    src.stop(end)
  }

  _scoreStep(step, t, beat, combat) {
    const bar = Math.floor(step / 16)
    const s = step % 16
    const phrase = bar % 8
    const section = Math.floor(bar / 8) % 4
    const [root, chord, melody] = phrases[phrase]
    const main = this.score
    const accent = this.drive
    if (s === 0) {
      chord.forEach((n, i) => {
        const f = hz(n)
        const side = (i % 2 ? 1 : -1) * (.26 + .12 * i)
        this._voice(this._pan(main, side), this.pad, t, f * .995, f, beat * 5.6, .032, beat * .85, .65)
        this._voice(this._pan(main, -side), this.pad, t, f * 1.004, f * 1.008, beat * 5.9, .023, beat, .65)
      })
      if (!combat) {
        this._voice(main, 'triangle', t, hz(root), hz(root), beat * 5.3, .13, .25, .5)
        this._voice(main, 'sine', t, 106, 50, .9, .14, .012, 0, .14)
      }
    }
    if (section !== 2 || phrase >= 4) {
      for (const [start, note] of melody) {
        if (s !== start || (!combat && (s % 2 || (section === 0 && phrase % 2 === 1)))) continue
        const f = hz(note - ((section === 1) !== combat ? 12 : 0))
        const level = combat ? .046 : .048
        this._voice(this._pan(main, -.23), this.bell, t, f * 1.007, f, beat * 2.5, level, .018, .09, .09)
        this._voice(this._pan(main, .52), 'sine', t + beat * .75, f, f, beat * 2.1, level * .43, .02)
        this._voice(this._pan(main, .2), 'sine', t, f * 2.006, f * 2.001, beat * 2.8, level * .29, .008)
      }
    }
    if (!combat) return
    // Stagger the bass attacks against the drums. Extra layers follow danger.
    if ([0, 3, 6, 8, 11, 14].includes(s)) {
      const f = hz(root + (s === 14 ? 12 : 0))
      this._voice(main, this.motor, t, f * 1.05, f, beat * .97, s % 8 ? .14 : .17, .008, .31, .07)
      this._voice(accent, 'sawtooth', t, f * 1.031, f * .988, beat * .81, .044, .018, .17, .58)
    }
    if (s % 2 === 0) {
      const f = hz(chord[(s / 2 + bar) % 4])
      this._voice(this._pan(accent, s % 4 ? -.51 : .51), this.pad, t, f, f, beat * .6, .086)
      this._voice(accent, 'noise', t, 7200, 4000, s % 4 ? .116 : .064, .04)
    }
    if (s === 0 || s === 6 || s === 8 || (s === 11 && bar % 2)) {
      this._voice(main, 'sine', t, 154, 49, .36, .27, .003, .05, .16)
      this._voice(main, 'noise', t, 1200, 410, .082, .093, .002)
    }
    if (s === 4 || s === 12) {
      this._voice(main, 'noise', t, 2300, 640, .265, .105)
      this._voice(main, 'triangle', t, 188, 106, .19, .088)
      this._voice(accent, 'noise', t + .018, 3750, 1000, .38, .105)
      this._voice(accent, this.motor, t + .01, 177, 87, .27, .1, .008, 0, .18)
    }
    if (phrase % 4 === 3 && [10, 13, 14, 15].includes(s)) {
      this._voice(accent, this.pad, t, 300 - s * 9, 70, .32, .15, .003, 0, .26)
    }
  }

  play(id, gain = 1, pan = 0) {
    if (!this.ctx || this.muted || gain <= .001) return
    const t = this.ctx.currentTime + .003
    if (t - this.last[id] < (gaps[id] ?? .018)) return
    this.last[id] = t
    const bus = this._gain(this._pan(this.fx, pan), clamp(gain, 0, 2))
    const pitch = vary(.94, 1.06)
    const tone = (type, f, end, len, amp, delay = 0, attack = .004, hold = 0, glide = .58) =>
      this._voice(bus, type, t + delay, f * pitch, end * pitch, len, amp, attack, hold, glide)
    const noise = (f, end, len, amp, delay = 0, attack = .004, hold = 0, q = .65) =>
      this._voice(bus, 'noise', t + delay, f, end, len, amp, attack, hold, .78, q)
    const thump = (level, duration, delay = 0, end = 46) =>
      tone('sine', 156, end, duration, level, delay, .003, .06, .21)
    const chime = (notes, interval, duration, level, delay = 0) =>
      notes.forEach((n, i) => {
        const f = hz(n)
        this._voice(bus, this.bell, t + delay + interval * i, f, f, duration, level, .009)
      })

    switch (id) {
      case 'hover':
        tone('sine', 580, 760, .071, .054)
        break
      case 'click':
        noise(3600, 760, .076, .16)
        chime([62, 74], .041, .14, .105)
        break
      case 'deploy':
        tone(this.motor, 43, 116, 1.45, .18, 0, .24, .64, .68)
        noise(170, 2260, 1.6, .29, 0, .42, .52)
        thump(.48, .67, .69)
        noise(3250, 370, .7, .32, .69)
        chime([50, 57, 62, 69], .11, 1.33, .11, .48)
        break
      case 'step':
      case 'land': {
        const hard = id === 'land'
        thump(hard ? .41 : .19, hard ? .54 : .26, 0, 54)
        noise(460, 106, hard ? .72 : .28, hard ? .67 : .31)
        tone(this.pad, 232, 97, .105, .073, .023)
        noise(3100, 830, .21, hard ? .19 : .082, .052)
        tone('triangle', 79, 155, .24, .039, .087, .044)
        break
      }
      case 'jump':
      case 'dash': {
        const duration = id === 'jump' ? .8 : .45
        noise(320, 2270, duration, .44, 0, .034, .26)
        noise(1500, 155, duration * 1.4, .31, duration * .18, .04)
        tone(this.pad, 52, 105, duration, .104, 0, .023, .32)
        thump(.21, .26)
        break
      }
      case 'pulse':
        tone(this.pad, vary(850, 1140), 140, .158, .102, 0, .003, .08, .39)
        tone('sine', 270, 66, .206, .183, 0, .003, .04, .27)
        noise(3200, 514, .14, .175)
        noise(910, 290, .244, .177, .015)
        break
      case 'volley':
        for (let i = 0; i < 4; i++) {
          const d = .068 * i
          thump(.245, .29, d, 61)
          noise(1650, 185, .53, .38, d)
          tone(this.pad, 120, 390 + 65 * i, .37, .04, d, .016, .26)
        }
        break
      case 'lance':
        thump(.36, .43)
        for (const detune of [1, 1.016]) {
          tone(this.bell, 1000 * detune, 194 * detune, .72, .106, 0, .008, .23, .24)
        }
        noise(6600, 480, .74, .29, 0, .01, .12, 1.6)
        tone(this.motor, 118, 76, .8, .157, .02, .028, .25)
        break
      case 'burst':
        thump(.315, .237, 0, 69)
        noise(2490, 439, .184, .315)
        tone(this.motor, 233, 67, .194, .143)
        noise(1120, 330, .21, .14, .065)
        break
      case 'nova':
        thump(.48, .61)
        tone(this.motor, 385, 55, .92, .22, 0, .012, .13, .36)
        tone(this.bell, 155, 620, .78, .121, .021, .029)
        noise(1870, 127, .83, .43)
        noise(5480, 250, 1.02, .2, .11, .042, .05, 3)
        break
      case 'arc':
        tone(this.motor, 175, 86, .35, .19)
        for (let i = 0; i < 5; i++) {
          const d = i * .039 + vary(0, .018)
          noise(vary(2500, 5100), 720, .097, .22, d, .002)
          tone('triangle', vary(620, 1440), 240, .1, .086, d, .002)
        }
        break
      case 'impact':
      case 'hit':
        thump(id === 'hit' ? .305 : .15, .265)
        noise(1950, 280, .254, id === 'hit' ? .42 : .29)
        tone(this.bell, 568, 239, .12, .083)
        tone('sine', 971, 766, .22, .038, .016)
        if (id === 'hit') tone(this.motor, 93, 56, .425, .136, .027)
        break
      case 'break':
      case 'boom': {
        const blast = id === 'boom'
        thump(blast ? .59 : .34, blast ? 1.11 : .67, 0, 40)
        noise(2630, 126, .72, .535)
        noise(538, 81, 1.34, .63, .035, .031, .18)
        if (blast) {
          tone(this.motor, 80, 35, 1.43, .235, .051, .046, .26)
          noise(1480, 210, 1.75, .35, .096, .056)
        }
        for (let i = 0; i < 6; i++) {
          const d = vary(.082, .64)
          noise(vary(1100, 3900), 740, vary(.08, .23), .166 - d * .14, d)
        }
        break
      }
      case 'salvage':
        chime([62, 69, 74, 81], .058, .55, .118)
        noise(470, 2370, .6, .114, 0, .072)
        break
      case 'lock':
        chime([81, 81], .088, .123, .093)
        break
      case 'warn':
        chime([68, 62, 68], .165, .255, .164)
        break
      case 'ready':
        chime([69, 74], .091, .312, .08)
        break
      case 'shield':
        chime([50, 57, 62, 69, 74], .053, .97, .086)
        noise(120, 1730, 1.11, .244, 0, .18)
        tone(this.pad, 64, 146, .8, .181, 0, .029, .24)
        break
      case 'cloak':
        noise(2640, 124, 1.16, .232, 0, .074, .27, 2)
        tone(this.bell, 500, 65, .91, .123, 0, .053, .32)
        break
      case 'fortify':
        for (let i = 0; i < 3; i++) {
          thump(.27, .3, i * .15, 58 + 8 * i)
          noise(1600, 380, .27, .21, i * .15)
        }
        chime([38, 50, 57, 62], .12, .91, .13, .16)
        break
      case 'surge':
        noise(4180, 260, 1.22, .33, 0, .023, .12)
        tone('sine', 810, 175, .56, .102)
        chime([74, 81, 86], .089, .7, .07, .17)
        break
      case 'objective':
        chime([57, 62, 65, 74], .126, 1.03, .14)
        thump(.21, .48)
        break
      case 'win':
      case 'lose': {
        const won = id === 'win'
        const notes = won ? [50, 57, 62, 69, 74] : [57, 53, 50, 49, 45]
        chime(notes, .165, 1.54, .135)
        thump(.4, .85)
        thump(.33, 1.14, .663)
        const chord = won ? [38, 50, 57, 64, 66] : [33, 45, 52, 58, 61]
        chord.forEach((n, i) => {
          const f = hz(n)
          this._voice(bus, this.pad, t + .16 * i, f, f * (won ? 1 : .98), 3.28, .104, .17, .39)
        })
        break
      }
    }
  }
}
