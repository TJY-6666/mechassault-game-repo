// Expand each live building by the mech's clearance. A moving mech is now a
// point, and the only turns a shortest path needs are exposed rectangle corners.
const EPS = 1e-8
const distance = (a, b) => Math.hypot(a.x - b.x, a.z - b.z)
const clamp = (value, limit) => Math.max(-limit, Math.min(limit, value))

function obstacles(blocks, r) {
  const boxes = []
  for (const b of blocks) {
    if (b.hp <= 0 || b.h <= 0) continue
    const w = b.w / 2 + r, d = b.d / 2 + r
    boxes.push({ x:b.x, z:b.z, w, d, left:b.x-w, right:b.x+w, near:b.z-d, far:b.z+d })
  }
  return boxes
}

function open(x, z, boxes) {
  return !boxes.some(b => x > b.left && x < b.right && z > b.near && z < b.far)
}

function nearest(x, z, limit, boxes) {
  const cx = clamp(x, limit), cz = clamp(z, limit)
  if (open(cx, cz, boxes)) return {x:cx, z:cz}

  // This also handles overlapping rectangles and buildings at map edges.
  // The nearest exit is a perpendicular projection or two intersecting edges.
  const xs = [cx], zs = [cz]
  for (const b of boxes) {
    xs.push(b.left, b.right)
    zs.push(b.near, b.far)
  }
  let best, cost = Infinity
  for (const px of xs) {
    if (Math.abs(px) > limit || (px-x)**2 >= cost) continue
    for (const pz of zs) {
      const d = (px-x)**2 + (pz-z)**2
      if (Math.abs(pz) <= limit && d < cost && open(px, pz, boxes)) {
        best = {x:px, z:pz}
        cost = d
      }
    }
  }
  if (!best) throw new RangeError('No navigable space at this radius')
  return best
}

// Separating axes for a segment vs. AABB. Tangencies are passable because
// clearance is already included in the expanded footprints.
function visible(a, b, boxes) {
  const dx = b.x - a.x, dz = b.z - a.z
  const minX = Math.min(a.x, b.x), maxX = Math.max(a.x, b.x)
  const minZ = Math.min(a.z, b.z), maxZ = Math.max(a.z, b.z)
  for (const c of boxes) {
    if (maxX <= c.left || minX >= c.right || maxZ <= c.near || minZ >= c.far) continue
    const offset = Math.abs((a.x-c.x)*dz - (a.z-c.z)*dx)
    if (offset + EPS < c.w*Math.abs(dz) + c.d*Math.abs(dx)) return false
  }
  return true
}

export class Nav {
  constructor(blocks) {
    this.blocks = blocks
  }

  free(x, z, r = 2) {
    return nearest(x, z, 115-r, obstacles(this.blocks, r))
  }

  next(x, z, goalX, goalZ, r = 1.8) {
    const limit = 115-r
    const boxes = obstacles(this.blocks, r)
    const start = nearest(x, z, limit, boxes)
    if (Math.abs(start.x-x) + Math.abs(start.z-z) > EPS) return start
    const goal = nearest(goalX, goalZ, limit, boxes)
    if (visible(start, goal, boxes)) return goal

    // Lazy visibility graph. Rebuild from live footprints so a destroyed
    // building opens its route on the very next AI decision.
    const nodes = []
    for (const b of boxes) {
      for (const px of [b.left, b.right]) for (const pz of [b.near, b.far]) {
        if (Math.abs(px) > limit || Math.abs(pz) > limit || !open(px, pz, boxes)) continue
        const point = {x:px, z:pz}
        if (distance(point, start) < EPS) continue
        nodes.push({point, cost:Infinity, remaining:distance(point, goal)})
      }
    }

    // A* with Euclidean distance. Once a selected vertex sees the target,
    // that heuristic is exact, so its first turn is the one to take.
    let current = {point:start, cost:0, remaining:distance(start, goal)}
    let closest = current
    while (current) {
      current.closed = true
      let best, score = Infinity
      for (const candidate of nodes) {
        if (candidate.closed) continue
        const cost = current.cost + distance(current.point, candidate.point)
        if (cost < candidate.cost && visible(current.point, candidate.point, boxes)) {
          candidate.cost = cost
          candidate.turn = current.turn || candidate.point
        }
        if (candidate.cost + candidate.remaining < score) {
          best = candidate
          score = candidate.cost + candidate.remaining
        }
      }
      if (!best) break
      if (visible(best.point, goal, boxes)) return best.turn
      if (best.remaining < closest.remaining) closest = best
      current = best
    }
    // A completely isolated goal can become reachable after demolition.
    return closest.turn || start
  }
}
