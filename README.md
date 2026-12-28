# make-fun-set-cover-blitz

[![make.fun · u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499](https://make.fun/badge/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499.svg)](https://make.fun/bounty/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499)
[![rank](https://make.fun/badge/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499/kristinwinfredgi705-ship-it/make-fun-set-cover-blitz/rank.svg)](https://make.fun/bounty/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499)
[![reward](https://make.fun/badge/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499/kristinwinfredgi705-ship-it/make-fun-set-cover-blitz/reward.svg)](https://make.fun/bounty/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499)

Repository: kristinwinfredgi705-ship-it/make-fun-set-cover-blitz

A fast exact solver for batches of Set Cover instances (universe up to
40 elements, up to 64 subsets): the fewest subsets covering every
element, or -1 where that is impossible. Subsets are integer bitmasks;
empty, duplicate and dominated subsets are dropped, disconnected
components are solved separately and summed, and elements are
renumbered by increasing degree so the lowest uncovered bits are
always hardest-to-cover elements. The optimum is bracketed by a lower
bound (the fewest largest subsets whose sizes reach the universe,
raised by a packing of elements no two of which share a subset) and a
greedy cover above. Between them, a depth-first search binary-searches
the smallest cover size that works, branching on whichever of the
three lowest uncovered elements has the fewest usable candidates. A
candidate is usable only if its gain (new elements it would add, all
gains kept in one packed integer, a byte per subset) is large enough
that the remaining subsets at their largest gains could still finish
the cover; a single usable candidate is forced, and a candidate whose
newly covered elements are contained in another candidate's is never
tried. Every node is pruned with a gains bound (the k largest gains
must reach the uncovered count) and a packing bound (uncovered
elements no two of which share a subset each need their own),
remembering uncovered sets already proved uncoverable at a given size.

## Run it

In grading, the program reads the batch from `/input/<id>.in` and writes
one answer per line to `/output/<id>.out`:

```sh
python3 main.py
```

Run by hand, it also reads standard input and writes standard output:

```sh
python3 main.py < sample.txt
```

Input: line 1 is `T` (1..64). Each instance starts with `U M`
(1..40 elements, 1..64 subsets), followed by M lines, each `k` then the
k elements of that subset. Output is T lines, the minimum number of
subsets per instance, or -1.

---

Entered on [make.fun](https://make.fun/bounty/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499).
