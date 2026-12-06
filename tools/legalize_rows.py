"""Place resized single-height cells around fixed taps with minimum row movement."""
import heapq
import os
import sys
from collections import defaultdict
from pathlib import Path

source, target = map(Path, sys.argv[1:])
rows = defaultdict(list)
for line in source.read_text().splitlines():
    name, x, y, width, orient, fixed = line.split()
    rows[int(y)].append((name, int(x), int(width), orient, int(fixed)))

# Each interval is bounded by two fixed taps/endcaps on the same row.
segments = []
for y, cells in sorted(rows.items()):
    fixed = sorted((x, w) for _, x, w, _, f in cells if f)
    movable = [c for c in cells if not c[-1]]
    intervals = []
    for (x, w), (end, _) in zip(fixed, fixed[1:]):
        if x + w < end:
            intervals.append(dict(y=y, left=x+w, right=end, cells=[], free=end-x-w))
    for c in movable:
        seg = min(intervals, key=lambda s: max(s['left']-c[1], c[1]-s['right'], 0))
        seg['cells'].append(c)
        seg['free'] -= c[2]
    segments.extend(intervals)

def distance(c, origin, dest):
    return abs(origin['y']-dest['y']) + max(dest['left']-c[1], c[1]+c[2]-dest['right'], 0)

def move_cell(origin, dest, cell):
    origin['cells'].remove(cell)
    origin['free'] += cell[2]
    dest['cells'].append(cell)
    dest['free'] -= cell[2]

def relieve(start):
    # Find a chain of short moves to whitespace. Directly moving a cell to
    # the nearest segment with a whole cell's width free can stretch a net
    # by half the tile. Each intermediate segment evicts at most one cell.
    queue = [(0, start, -segments[start]['free'], (start,), ())]
    visited = set()
    while queue:
        cost, here, deficit, path, moves = heapq.heappop(queue)
        if deficit <= 0:
            for src, dst, cell in reversed(moves):
                move_cell(segments[src], segments[dst], cell)
            return
        if (here, deficit) in visited: continue
        visited.add((here, deficit))
        origin = segments[here]
        for cell in origin['cells']:
            if cell[2] < deficit: continue
            for j, dest in enumerate(segments):
                if j in path: continue
                travel = distance(cell, origin, dest)
                score = cost + (travel + 2240)**2
                remaining = cell[2] - dest['free']
                if remaining > 0 and travel > 40000: continue
                if (j, remaining) in visited: continue
                heapq.heappush(queue, (score, j, remaining, path+(j,),
                                       moves+((here,j,cell),)))
    raise ValueError("No legal displacement chain found")

for index, s in enumerate(segments):
    while s['free'] < 0:
        if os.environ.get('MONITOR_CHAIN_PLACE') == '1':
            relieve(index)
        else:
            _, i, j = min((distance(c, s, dest), i, j)
                          for i, c in enumerate(s['cells'])
                          for j, dest in enumerate(segments) if dest['free'] >= c[2])
            move_cell(s, segments[j], s['cells'][i])

site = 1120  # GF180 7T sites in 2000 DBU/µm coordinates
lines = []
for s in segments:
    cells = sorted(s['cells'], key=lambda c: (c[1], c[0]))
    # Isotonic regression of target starts after subtracting prefix widths.
    blocks = []
    prefix = 0
    for i, c in enumerate(cells):
        blocks.append((i, i+1, (c[1]-s['left']-prefix)/site))
        prefix += c[2]
        while len(blocks) >= 2:
            a, b, left = blocks[-2]
            _, e, right = blocks[-1]
            if left/(b-a) <= right/(e-b): break
            blocks[-2:] = [(a, e, left+right)]
    prefix = 0
    for a, b, total in blocks:
        offset = max(0, min(s['free']//site, round(total/(b-a))))*site
        for name, old_x, w, old_orient, _ in cells[a:b]:
            x = s['left']+offset+prefix
            y = s['y']
            orient = 'R0' if (y//7840)%2 else 'MX'
            lines.append(f'{name} {x} {y} {orient}')
            prefix += w
target.write_text('\n'.join(lines)+'\n')
