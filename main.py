"""Futoshiki Blitz solver.

Each cell keeps its possible values as a bitmask (bit v set means value v
is still possible).  A work queue holds the cells whose mask just shrank;
processing a cell pushes its consequences outward:

  * a settled (single-bit) cell removes its value from every row/column
    peer;
  * for an inequality a < b, a is trimmed to values below b's largest
    remaining value and b to values above a's smallest remaining value.

When the queue drains, each row and column that changed is scanned for
hidden singles (a value that fits in only one cell of the unit), which
are settled and fed back into the queue.  Search then branches on the
unsettled cell with the fewest remaining values (ties broken by
inequality degree), copying the short mask list per branch and trying
the branches tightest-first.
"""

import os
import sys

# BELOW[v]: bits of values strictly below v.  ABOVE[v]: bits above v.
BELOW = [(1 << v) - 2 if v >= 1 else 0 for v in range(10)]
ABOVE = [~((1 << (v + 1)) - 1) for v in range(10)]
STR = [str(v) for v in range(10)]

# Per-size geometry, built once and shared by every puzzle of that size:
# (full_mask, peers, units) where peers[c] lists the row/column mates of
# cell c and units lists every row and column as a tuple of cell indexes.
_GEOMETRY = {}


def geometry(n):
    got = _GEOMETRY.get(n)
    if got is not None:
        return got
    peers = []
    for r in range(n):
        for c in range(n):
            mates = [r * n + j for j in range(n) if j != c]
            mates += [i * n + c for i in range(n) if i != r]
            peers.append(tuple(mates))
    units = [tuple(r * n + j for j in range(n)) for r in range(n)]
    units += [tuple(i * n + c for i in range(n)) for c in range(n)]
    got = ((1 << (n + 1)) - 2, peers, units)
    _GEOMETRY[n] = got
    return got


def propagate(dom, queue, full, peers, units, up, down):
    """Shrink masks in dom to a fixed point; False on contradiction.

    queue holds the cells to start from (givens / inequality endpoints /
    a freshly branched cell).  up[c] lists cells that must exceed c,
    down[c] lists cells that must stay below c.
    """
    inqueue = bytearray(len(dom))
    for c in queue:
        inqueue[c] = 1
    n = full.bit_length() - 1
    dirty = bytearray(2 * n)  # rows/columns needing a hidden-single scan
    while True:
        while queue:
            c = queue.pop()
            inqueue[c] = 0
            r, col = divmod(c, n)
            dirty[r] = 1
            dirty[n + col] = 1
            d = dom[c]
            if d & (d - 1) == 0:  # settled: clear its value from peers
                for p in peers[c]:
                    pd = dom[p]
                    if pd & d:
                        nd = pd ^ d
                        if not nd:
                            return False
                        dom[p] = nd
                        if not inqueue[p]:
                            inqueue[p] = 1
                            queue.append(p)
            ups = up[c]
            if ups:
                trim = ABOVE[(d & -d).bit_length() - 1]
                for o in ups:
                    od = dom[o]
                    nd = od & trim
                    if nd != od:
                        if not nd:
                            return False
                        dom[o] = nd
                        if not inqueue[o]:
                            inqueue[o] = 1
                            queue.append(o)
            downs = down[c]
            if downs:
                trim = BELOW[d.bit_length() - 1]
                for o in downs:
                    od = dom[o]
                    nd = od & trim
                    if nd != od:
                        if not nd:
                            return False
                        dom[o] = nd
                        if not inqueue[o]:
                            inqueue[o] = 1
                            queue.append(o)
        # Queue drained: look for hidden singles in the changed units.
        # once/twice accumulate values seen in exactly one / 2+ cells.
        settled_any = False
        for ui, unit in enumerate(units):
            if not dirty[ui]:
                continue
            dirty[ui] = 0
            once = 0
            twice = 0
            for c in unit:
                d = dom[c]
                twice |= once & d
                once |= d
            if once != full:
                return False  # some value has nowhere to go in this unit
            hidden = once & ~twice
            while hidden:
                bit = hidden & -hidden
                hidden ^= bit
                for c in unit:
                    if dom[c] & bit:
                        if dom[c] != bit:
                            dom[c] = bit
                            settled_any = True
                            r, col = divmod(c, n)
                            dirty[r] = 1
                            dirty[n + col] = 1
                            if not inqueue[c]:
                                inqueue[c] = 1
                                queue.append(c)
                        break
        if not settled_any:
            return True


def search(dom, full, peers, units, up, down, degree):
    """Branch on the most constrained unsettled cell; return solved masks."""
    best = -1
    best_count = 99
    best_degree = -1
    for c, d in enumerate(dom):
        count = d.bit_count()
        if 1 < count < best_count or (
            count == best_count and degree[c] > best_degree
        ):
            best = c
            best_count = count
            best_degree = degree[c]
            if count == 2 and degree[c] == 4:
                break
    if best < 0:
        return dom  # every cell settled, and propagation saw no clash
    # Try each value under propagation first, then search the surviving
    # branches tightest-first (fewest candidates left overall); the
    # propagated copies are reused, so the ordering costs no rework.
    rest = dom[best]
    trials = []
    while rest:
        bit = rest & -rest
        rest ^= bit
        trial = dom[:]
        trial[best] = bit
        if propagate(trial, [best], full, peers, units, up, down):
            trials.append((sum(map(int.bit_count, trial)), trial))
    trials.sort(key=lambda item: item[0])
    for _, trial in trials:
        solved = search(trial, full, peers, units, up, down, degree)
        if solved is not None:
            return solved
    return None


def solve_batch(nums):
    """Solve every puzzle in the flat int list; return the output text."""
    out = []
    pos = 1
    for _ in range(nums[0]):
        n = nums[pos]
        k = nums[pos + 1]
        pos += 2
        full, peers, units = geometry(n)
        cells = n * n
        dom = [full] * cells
        up = [[] for _ in range(cells)]
        down = [[] for _ in range(cells)]
        degree = [0] * cells
        queue = []
        seen = bytearray(cells)
        for c in range(cells):
            v = nums[pos + c]
            if v:
                dom[c] = 1 << v
                seen[c] = 1
                queue.append(c)
        pos += cells
        for _ in range(k):
            a = nums[pos] * n + nums[pos + 1]
            b = nums[pos + 2] * n + nums[pos + 3]
            pos += 4
            up[a].append(b)
            down[b].append(a)
            degree[a] += 1
            degree[b] += 1
            if not seen[a]:
                seen[a] = 1
                queue.append(a)
            if not seen[b]:
                seen[b] = 1
                queue.append(b)
        if propagate(dom, queue, full, peers, units, up, down):
            dom = search(dom, full, peers, units, up, down, degree)
        for r in range(n):
            base = r * n
            out.append(
                " ".join(STR[dom[base + j].bit_length() - 1] for j in range(n))
            )
    return "\n".join(out) + "\n"


def main():
    # Grading route: the only file in /input is <id>.in and the answer
    # goes to /output/<id>.out.  With no such file (running by hand),
    # fall back to stdin -> stdout so the brief's sample check works.
    name = None
    try:
        for entry in os.listdir("/input"):
            if entry.endswith(".in"):
                name = entry
                break
    except OSError:
        pass
    if name is None:
        data = sys.stdin.buffer.read()
        sys.stdout.write(solve_batch(list(map(int, data.split()))))
        return
    with open("/input/" + name, "rb") as fh:
        data = fh.read()
    text = solve_batch(list(map(int, data.split())))
    try:
        os.makedirs("/output", exist_ok=True)
    except OSError:
        pass
    with open("/output/" + name[:-3] + ".out", "w") as fh:
        fh.write(text)


if __name__ == "__main__":
    main()
