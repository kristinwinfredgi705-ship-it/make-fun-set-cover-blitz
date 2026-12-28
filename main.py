"""Exact minimum set cover for a batch of instances, as fast as possible.

Each instance is a universe {0..U-1} (U <= 40) and M <= 64 subsets, held
as Python integer bitmasks.  Empty, duplicate and dominated subsets are
dropped, and a universe splitting into disconnected components is
solved component by component and summed.  The elements are renumbered
by increasing degree (how many subsets hold them), so the lowest set
bits of the uncovered mask are always hardest-to-cover elements.  The
optimum is bracketed below by the fewest largest subsets whose sizes
reach U and by a packing of elements no two of which share a subset,
and above by a greedy cover.  Between them, a depth-first search
binary-searches the smallest k that still covers, branching on one of
the three lowest uncovered elements, whichever has the fewest usable
candidates.  A candidate is usable only if its gain (new elements it
would add) is large enough that the other k-1 subsets, at their
largest gains, could still reach the uncovered count; a single usable
candidate is forced, and a candidate whose newly covered elements are
contained in another candidate's is never tried.  Every node is also
pruned by two bounds: the k largest gains must reach the uncovered
count, and a packing of uncovered elements no two of which share a
subset must fit in k.  Uncovered masks already proved uncoverable with
a given k are remembered, so the k the binary search settles on is the
exact minimum.

Gains for all subsets at once live in one packed integer, one byte per
subset: taking a subset subtracts, for each element it newly covers, a
precomputed integer with a 1 in the byte of every subset holding that
element.  The gains are then one to_bytes call, and their k largest
sum to a few bytes.count calls.

In grading the batch is the only .in file in MAKEFUN_INPUT_DIR (or
/input) and the answers go to the matching .out file in
MAKEFUN_OUTPUT_DIR (or /output); run by hand, it reads standard input
and writes standard output instead.
"""

import os
import sys

sys.setrecursionlimit(10000)


def _restrict(masks, keep):
    """Masks cut down to the `keep` elements, renumbered from 0."""
    remap = {}
    rest = keep
    while rest:
        bit = rest & -rest
        remap[bit.bit_length() - 1] = len(remap)
        rest ^= bit
    out = []
    for m in masks:
        nm = 0
        rest = m & keep
        while rest:
            bit = rest & -rest
            nm |= 1 << remap[bit.bit_length() - 1]
            rest ^= bit
        if nm:
            out.append(nm)
    return out


def solve_one(u_size, masks_in, _split=False):
    """Fewest subsets covering {0..u_size-1}, or -1 if impossible."""
    full = (1 << u_size) - 1
    uniq = list({m for m in masks_in if m})
    union = 0
    for m in uniq:
        union |= m
    if union != full:
        return -1

    # Keep only maximal subsets: one contained in another is never
    # needed in a minimum cover.  Largest first, so each subset only
    # has to be tested against the ones already kept.
    uniq.sort(key=int.bit_count, reverse=True)
    kept = []
    for m in uniq:
        for k in kept:
            if m & ~k == 0:
                break
        else:
            kept.append(m)

    # Renumber elements by increasing degree, then build, in the new
    # numbering: the subsets, which subsets hold each element, the
    # packed-gain decrement for covering each element, and each
    # element's conflict mask (every element sharing a subset with it).
    degree = [0] * u_size
    for m in kept:
        rest = m
        while rest:
            bit = rest & -rest
            degree[bit.bit_length() - 1] += 1
            rest ^= bit
    remap = [0] * u_size
    for new, old in enumerate(sorted(range(u_size), key=degree.__getitem__)):
        remap[old] = new
    masks = []
    cover_idx = [[] for _ in range(u_size)]
    expanded = [0] * u_size
    conflict = [0] * u_size
    packed0 = 0
    for idx, m in enumerate(kept):
        nm = 0
        rest = m
        while rest:
            bit = rest & -rest
            nm |= 1 << remap[bit.bit_length() - 1]
            rest ^= bit
        masks.append(nm)
        packed0 += nm.bit_count() << (8 * idx)
        rest = nm
        while rest:
            bit = rest & -rest
            e = bit.bit_length() - 1
            cover_idx[e].append(idx)
            expanded[e] |= 1 << (8 * idx)
            conflict[e] |= nm
            rest ^= bit
    if not _split:
        # Disconnected components (elements linked by sharing a
        # subset, via the conflict masks just built) are independent:
        # no subset meets two of them, so their minima add.  The
        # common single-component case costs one flood fill.
        seen = 0
        components = []
        rest = full
        while rest:
            seed = rest & -rest
            comp = seed
            frontier = seed
            while frontier:
                bit = frontier & -frontier
                frontier ^= bit
                new = conflict[bit.bit_length() - 1] & ~comp
                comp |= new
                frontier |= new
            components.append(comp)
            seen |= comp
            rest = full & ~seen
        if len(components) > 1:
            return sum(solve_one(comp.bit_count(),
                                 _restrict(masks, comp), True)
                       for comp in components)

    n = len(masks)
    max_size = masks[0].bit_count()

    # Lower bound: the fewest largest subsets whose sizes reach U,
    # raised by a packing of elements no two of which share a subset
    # (each packed element needs a subset of its own).
    lower = 0
    reached = 0
    for m in masks:
        if reached >= u_size:
            break
        reached += m.bit_count()
        lower += 1
    packed_cnt, rest = 0, full
    while rest:
        e = (rest & -rest).bit_length() - 1
        packed_cnt += 1
        rest &= ~conflict[e]
    if packed_cnt > lower:
        lower = packed_cnt

    # Greedy cover as the upper bound, gains read off the packed bytes.
    uncovered = full
    packed = packed0
    upper = 0
    while uncovered:
        gains = packed.to_bytes(n, "little")
        i = gains.index(max(gains))
        newly = masks[i] & uncovered
        uncovered &= ~masks[i]
        upper += 1
        while newly:
            bit = newly & -newly
            packed -= expanded[bit.bit_length() - 1]
            newly ^= bit
    if lower >= upper:
        return upper

    # failed[uncovered] = largest k already proved too few for it.
    failed = {}

    def search(uncovered, packed, k):
        """Can `uncovered` be covered with at most k subsets?"""
        while True:
            if not uncovered:
                return True
            if k == 0:
                return False
            pc = uncovered.bit_count()
            if pc > k * max_size:
                return False
            if failed.get(uncovered, -1) >= k:
                return False
            # Gains bound: even the k subsets adding the most new
            # elements, counted as if they overlapped not at all, must
            # reach the uncovered count.
            gains = packed.to_bytes(n, "little")
            v = max(gains)
            if v >= pc:
                return True
            need, topk = k, 0
            last_v = v
            while need:
                c = gains.count(v)
                take = c if c < need else need
                topk += take * v
                need -= take
                last_v = v
                v -= 1
            if topk < pc:
                failed[uncovered] = k
                return False
            # A subset in a k-cover needs gain at least this: the
            # other k-1 subsets add at most the top k-1 gains, which
            # sum to topk minus the smallest gain counted in it.
            min_gain = pc - (topk - last_v)
            # Packing bound: greedily pack uncovered elements no two of
            # which share a subset; each packed element needs its own.
            cnt, rest = 0, uncovered
            while rest:
                e = (rest & -rest).bit_length() - 1
                cnt += 1
                if cnt > k:
                    break
                rest &= ~conflict[e]
            if cnt > k:
                failed[uncovered] = k
                return False
            # Branch on one of the three lowest uncovered elements
            # (the rarest, by the renumbering): whichever has the
            # fewest usable candidates, since every cover must take
            # one of them and fewer branches is a smaller tree.
            scan = uncovered
            branch_e = -1
            cands = None
            for _ in range(3):
                if not scan:
                    break
                bit = scan & -scan
                scan ^= bit
                e = bit.bit_length() - 1
                cand_e = [i for i in cover_idx[e] if gains[i] >= min_gain]
                if cands is None or len(cand_e) < len(cands):
                    branch_e = e
                    cands = cand_e
                    if len(cands) <= 1:
                        break
            if not cands:
                failed[uncovered] = k
                return False
            if len(cands) > 1:
                break
            # Forced: only one usable candidate, take it and loop.
            i = cands[0]
            newly = masks[i] & uncovered
            uncovered &= ~masks[i]
            k -= 1
            while newly:
                bit = newly & -newly
                packed -= expanded[bit.bit_length() - 1]
                newly ^= bit
        # Most new coverage first: a cover at this k, if one exists, is
        # usually found down the first few branches.  A candidate whose
        # newly covered elements are contained in an earlier (at least
        # as large) candidate's is dominated -- swapping it for that
        # candidate never hurts -- so it is not branched on at all.
        ordered = []
        ordered_new = []
        for i in sorted(cands, key=gains.__getitem__, reverse=True):
            newly_i = masks[i] & uncovered
            for prev_new in ordered_new:
                if newly_i & ~prev_new == 0:
                    break
            else:
                ordered.append(i)
                ordered_new.append(newly_i)
        for i in ordered:
            newly = masks[i] & uncovered
            p2 = packed
            while newly:
                bit = newly & -newly
                p2 -= expanded[bit.bit_length() - 1]
                newly ^= bit
            if search(uncovered & ~masks[i], p2, k - 1):
                return True
        if failed.get(uncovered, -1) < k:
            failed[uncovered] = k
        return False

    # Binary search the smallest feasible k between the bounds;
    # the failed memo is shared across every probe.
    lo, hi = lower, upper
    while lo < hi:
        mid = (lo + hi) // 2
        if search(full, packed0, mid):
            hi = mid
        else:
            lo = mid + 1
    return lo


def solve_batch(data):
    nums = list(map(int, data.split()))
    if not nums:
        return []
    answers = []
    pos = 1
    for _ in range(nums[0]):
        u_size, m_count = nums[pos], nums[pos + 1]
        pos += 2
        masks = []
        for _ in range(m_count):
            k = nums[pos]
            mask = 0
            for e in nums[pos + 1:pos + 1 + k]:
                mask |= 1 << e
            masks.append(mask)
            pos += 1 + k
        answers.append(solve_one(u_size, masks))
    return answers


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    try:
        names = [n for n in os.listdir(in_dir) if n.endswith(".in")]
    except OSError:
        names = []
    out_path = None
    if names:
        name = sorted(names)[0]
        with open(os.path.join(in_dir, name), "rb") as f:
            data = f.read()
        out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
        out_path = os.path.join(out_dir, name[:-3] + ".out")
    else:
        data = sys.stdin.buffer.read()
    answers = solve_batch(data)
    text = "".join("%d\n" % a for a in answers)
    if out_path is not None:
        try:
            os.makedirs(os.path.dirname(out_path), exist_ok=True)
        except OSError:
            pass
        with open(out_path, "w") as f:
            f.write(text)
    else:
        sys.stdout.write(text)


if __name__ == "__main__":
    main()
