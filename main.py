"""Fast exact shortest-path solver for batches of 2D grid mazes.

Reads a batch from /input/<id>.in and writes one answer per maze to
/output/<id>.out (the grader's file mode). When no /input directory exists
it reads the batch from stdin and prints the answers (the sample check).

Method: breadth-first search, layer by layer. Two engines, picked per
maze by its open fraction (share of cells that are not '#'):

- Open mazes (open fraction >= 0.52): the whole grid is one Python int
  bitmask (bit i = cell i). One layer step is a handful of big-int shifts
  and ors, all executed in C. Row masks are built with a SWAR bit-gather
  (translate to 0/1 bytes, then a shift-and-mask cascade that packs one
  bit per byte). A safety abort past 3000 layers falls back to the deque
  search, so a winding maze can never run away.
- Wall-heavy mazes (open fraction < 0.52, e.g. serpentine corridors and
  braided mazes with long paths): a deque search over a flat grid padded
  with walls, neighbours unrolled, which costs one step per visited cell
  instead of one step per layer over the whole grid.

No diagonal moves, no wrapping, walls ('#') never entered. Standard
library only. Deterministic: the same input always writes the same bytes.
"""

import os
import sys

# bytes.translate table: '#' -> 0, every other byte -> 1.
_TAB = bytes(0 if i == 35 else 1 for i in range(256))
# Whole-grid search is used for open mazes; wall-heavy mazes use the deque.
_OPEN_MIN = 0.52
# Safety abort for the whole-grid search (layers); past it, use the deque.
_ABORT_DIST = 3000

_COLMASKS = {}


def _repmask(group, period, total_bits):
    """Int with `group` low bits set per `period` bits, over total_bits."""
    m = (1 << group) - 1
    span = period
    while span < total_bits:
        m |= m << span
        span *= 2
    return m


def _build_masks(max_n):
    """(shift, mask) steps packing bit 0 of each byte into consecutive bits."""
    total = 8 * max_n
    masks = []
    g, s = 1, 8
    while g < max_n:
        masks.append((s - g, _repmask(2 * g, 2 * s, total)))
        g, s = 2 * g, 2 * s
    return masks


def _pack(b01, n, masks):
    """Pack 0/1 bytes into an int: bit i = b01[i]."""
    x = int.from_bytes(b01, "little")
    for shift, m in masks:
        x = (x | (x >> shift)) & m
    return x & ((1 << n) - 1)


def _col_masks(R, C, masks):
    """(not-first-column, not-last-column) masks for the whole-grid search."""
    key = (R, C)
    hit = _COLMASKS.get(key)
    if hit is not None:
        return hit
    n = R * C
    nfc = _pack((b"\x00" + b"\x01" * (C - 1)) * R, n, masks)
    nlc = _pack((b"\x01" * (C - 1) + b"\x00") * R, n, masks)
    _COLMASKS[key] = (nfc, nlc)
    return nfc, nlc


def _shortest_wg(flat, R, C, s, e, masks):
    """Whole-grid bitset BFS. Returns None past the safety abort."""
    n = R * C
    walk = _pack(flat.translate(_TAB), n, masks)
    nfc, nlc = _col_masks(R, C, masks)
    front = 1 << s
    seen = 1 << s
    target = 1 << e
    dist = 0
    while front:
        dist += 1
        if dist > _ABORT_DIST:
            return None
        nf = ((front << 1) & nfc) | ((front >> 1) & nlc) | (front << C) | (front >> C)
        nf &= walk & ~seen
        if nf & target:
            return dist
        seen |= nf
        front = nf
    return -1


def _shortest_deque(flat, R, C, s, e):
    """Deque BFS over a flat grid padded with walls.

    Visited cells are marked '#' in the grid itself, so one load and one
    compare per neighbour decides both "wall" and "already seen".
    """
    W = C + 2
    grid = bytearray(b"#" * ((R + 2) * W))
    for r in range(R):
        o = (r + 1) * W + 1
        grid[o:o + C] = flat[r * C:(r + 1) * C]
    se = (e // C + 1) * W + 1 + (e % C)
    ss = (s // C + 1) * W + 1 + (s % C)
    grid[ss] = 35
    front = [ss]
    d = 0
    while front:
        d += 1
        nxt = []
        ap = nxt.append
        for u in front:
            v = u - 1
            if grid[v] != 35:
                if v == se:
                    return d
                grid[v] = 35
                ap(v)
            v = u + 1
            if grid[v] != 35:
                if v == se:
                    return d
                grid[v] = 35
                ap(v)
            v = u - W
            if grid[v] != 35:
                if v == se:
                    return d
                grid[v] = 35
                ap(v)
            v = u + W
            if grid[v] != 35:
                if v == se:
                    return d
                grid[v] = 35
                ap(v)
        front = nxt
    return -1


def shortest(rows, R, C, masks):
    """Minimum 4-directional steps from 'S' to 'E', or -1 if unreachable."""
    flat = b"".join(row[:-1] if row.endswith(b"\r") else row for row in rows)
    s = flat.find(b"S")
    e = flat.find(b"E")
    if s < 0 or e < 0:
        return -1
    n = R * C
    if 1 - flat.count(35) / n >= _OPEN_MIN:
        ans = _shortest_wg(flat, R, C, s, e, masks)
        if ans is not None:
            return ans
    return _shortest_deque(flat, R, C, s, e)


def main():
    in_path = None
    out_path = None
    try:
        names = os.listdir("/input")
    except OSError:
        names = []
    for name in sorted(names):
        if name.endswith(".in"):
            in_path = "/input/" + name
            out_path = "/output/" + name[:-3] + ".out"
            break
    if in_path is not None:
        with open(in_path, "rb") as fh:
            data = fh.read()
    else:
        data = sys.stdin.buffer.read()
    lines = data.split(b"\n")
    total = int(lines[0])
    pos = 1
    mazes = []
    max_n = 0
    for _ in range(total):
        dims = lines[pos].split()
        pos += 1
        nrows = int(dims[0])
        ncols = int(dims[1])
        rows = lines[pos:pos + nrows]
        pos += nrows
        mazes.append((rows, nrows, ncols))
        if nrows * ncols > max_n:
            max_n = nrows * ncols
    masks = _build_masks(max_n)
    answers = [str(shortest(rows, R, C, masks)) for rows, R, C in mazes]
    text = "\n".join(answers) + "\n"
    if out_path is not None:
        os.makedirs("/output", exist_ok=True)
        with open(out_path, "w") as fh:
            fh.write(text)
    else:
        sys.stdout.write(text)


main()
