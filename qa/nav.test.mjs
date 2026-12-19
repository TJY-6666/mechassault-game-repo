import test from 'node:test'
import assert from 'node:assert/strict'
import { Nav } from '../src/nav.js'

const block = (x,z,w,d) => ({x,z,w,d,h:10,hp:100})

// Slab clipping provides a check independent of the navigation algorithm.
function checkLeg(start, end, blocks, r) {
  assert.ok(Math.abs(end.x) <= 115-r && Math.abs(end.z) <= 115-r)
  for (const b of blocks) {
    if (b.hp <= 0 || b.h <= 0) continue
    let enter = 0, leave = 1
    for (const [axis, size] of [['x', 'w'], ['z', 'd']]) {
      const delta = end[axis] - start[axis]
      const center = b[axis] - start[axis]
      const half = b[size]/2 + r - 1e-6
      if (Math.abs(delta) < 1e-9) {
        if (Math.abs(center) > half) leave = -1
      } else {
        const a = (center-half) / delta, c = (center+half) / delta
        enter = Math.max(enter, Math.min(a,c))
        leave = Math.min(leave, Math.max(a,c))
      }
    }
    assert.ok(leave <= enter, 'Waypoint would cross a building')
  }
}

function follow(blocks, start, goal, r = 1.8, stride = Infinity) {
  const nav = new Nav(blocks)
  let point = nav.free(start.x, start.z, r), total = 0
  const target = nav.free(goal.x, goal.z, r)
  for (let step = 0; step < 300; step++) {
    if (Math.hypot(target.x-point.x, target.z-point.z) < 1e-6) return total
    const next = nav.next(point.x, point.z, goal.x, goal.z, r)
    checkLeg(point, next, blocks, r)
    const distance = Math.hypot(next.x-point.x,next.z-point.z)
    assert.ok(distance > 1e-8, 'AI stalled before the destination')
    const ratio = Math.min(1, stride/distance)
    point = {x:point.x+(next.x-point.x)*ratio,z:point.z+(next.z-point.z)*ratio}
    total += distance*ratio
  }
  assert.fail('AI failed to finish the route')
}

test('clear line, coincident endpoints, out-of-bounds target and displaced start', () => {
  const nav = new Nav([])
  assert.deepEqual(nav.next(0,0,22,17), {x:22,z:17})
  assert.deepEqual(nav.next(1,2,1,2), {x:1,z:2})
  assert.deepEqual(nav.next(0,0,140,-117,2), {x:113,z:-113})
  assert.deepEqual(nav.next(129,4,30,5,3), {x:112,z:4})
})

test('nearest spawn respects overlapping walls and the outer boundary', () => {
  const nav = new Nav([block(0,0,20,8),block(0,0,8,20),block(112,0,12,25)])
  assert.deepEqual(nav.free(2,1), {x:6,z:6})
  assert.deepEqual(nav.free(113,0), {x:104,z:0})
  assert.deepEqual(nav.free(-3,7), {x:-6,z:7})
  assert.deepEqual(nav.next(2,1,-41,-35,2), {x:6,z:6})
  assert.deepEqual(nav.next(-25,0,-9,0,2), {x:-12,z:0})
})

test('exact shortest detour, then a direct route when the block falls', () => {
  const blocks = [block(0,0,20,16)]
  const nav = new Nav(blocks)
  const total = follow(blocks,{x:-40,z:0},{x:40,z:0},2)
  assert.ok(Math.abs(total - (24 + 2*Math.hypot(28,10))) < 1e-8)
  assert.deepEqual(nav.next(-40,0,40,0,2),{x:-12,z:-10})
  blocks[0].hp = 0
  assert.deepEqual(nav.next(-40,0,40,0,2),{x:40,z:0})
  assert.deepEqual(nav.free(0,0),{x:0,z:0})
})

test('route around staggered and overlapping buildings with short movement updates', () => {
  const maze = [
    block(-70,-53,8,128),block(-33,46,9,146),block(18,-36,25,160),
    block(29,-8,16,60),block(70,64,16,111)
  ]
  assert.ok(follow(maze,{x:-105,z:-80},{x:102,z:39},2.35,4.13) > 300)
})

test('narrow lanes depend on chassis clearance', () => {
  const lane = [block(0,13,15,22),block(0,-13,15,22)]
  const start = {x:-40,z:0}, end = {x:40,z:0}
  assert.equal(follow(lane,start,end,1.8),80)
  assert.ok(follow(lane,start,end,2.4) > 90)
})

test('isolated objective waits for terrain changes instead of crossing a solid wall', () => {
  const wall = block(0,0,10,250), nav = new Nav([wall])
  assert.deepEqual(nav.next(-40,0,40,0),{x:-40,z:0})
  wall.hp = -5
  assert.deepEqual(nav.next(-40,0,40,0),{x:40,z:0})
})
