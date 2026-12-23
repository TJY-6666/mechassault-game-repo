import { $, preview } from '../shared/player.js'

function footPhase(id, phase, frames) {
  // 30 fps. Heel strike, planted sole, toe roll, then swing.
  const state = phase < 3 ? 0 : phase < 27 ? 1 : phase < 36 ? 2 : 3
  const card = $(id)
  card.dataset.state = state
  card.querySelector('strong').textContent = ['跟部着地','全掌支撑','前掌蹬地','摆动离地'][state]
  card.style.setProperty('--progress', (100*phase/frames)+'%')
}

preview({
  fps: 30,
  init(select) { select(['Walk Forward']) },
  tick(frame, frames) {
    footPhase('leftFoot',frame,frames)
    footPhase('rightFoot',(frame + frames/2) % frames,frames)
  }
})
