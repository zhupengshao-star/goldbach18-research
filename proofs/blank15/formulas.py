"""Two CNFs for the same pair of finite write/move traces.

Each input path is a list of (read, write + 2 * right) pairs.
Clause and variable order must match the archived certificates.
"""

from itertools import combinations, count

N = 18
STATES = range(N)
ZERO_ANCHORS = (30, 106, 107, 112, 104, 105, 11, 12, 14, 122, 10, 13, 31, 113, 17, 15)
ONEHOT_ANCHORS = (13, 12, 105, 107, 113, 108, 114, 32, 16, 18, 31, 15, 106, 14, 11, 123)


def binary_cnf(pair, blank):
    """One node per required move. No label needed after the last move."""
    rows = []
    for path in (pair, blank):
        for t, (read, move) in enumerate(path):
            successor = len(rows) + 1 if t + 1 < len(path) else None
            rows.append((read, move, successor))
    m = len(rows)
    assert m == 124

    # A difference in actions before the first difference in reads forces
    # unequal states. Compare each pair of suffixes directly.
    bad = [set() for _ in rows]
    for i, j in combinations(range(m), 2):
        a, b = i, j
        while a is not None and b is not None:
            r, u, a = rows[a]
            s, v, b = rows[b]
            if r != s:
                break
            if u != v:
                bad[i].add(j)
                bad[j].add(i)
                break
    assert sum(map(len, bad)) == 2 * 3140
    assert all(rows[i][0] == 0 for i in ZERO_ANCHORS)
    assert all(j in bad[i] for i, j in combinations(ZERO_ANCHORS, 2))

    allowed = [set(STATES) for _ in rows]
    for label, i in enumerate(ZERO_ANCHORS):
        allowed[i] = {label}
        for j in bad[i]:
            allowed[j].discard(label)
    # The chosen halt state cannot be an anchor, so name it 17.
    for i, (read, _, _) in enumerate(rows):
        if i == 0 or read == 0:
            allowed[i].discard(17)
    assert all(allowed)

    def x(i, s):
        return 5 * m + N + N * i + s

    def dest(s, read, j):
        return 5 * m + N + m * N + (2 * s + read) * N + j

    for i, labels in enumerate(allowed):
        yield [x(i, s) for s in sorted(labels)]
        for s in sorted(labels):
            # x(i,s) iff the five state bits at i encode s.
            bits = [(5 * i + b + 1) * (1 if s & (1 << b) else -1) for b in range(5)]
            for bit in bits:
                yield [-x(i, s), bit]
            yield [x(i, s)] + [-bit for bit in bits]
    for i, j in combinations(range(m), 2):
        if j in bad[i]:
            for s in sorted(allowed[i] & allowed[j]):
                yield [-x(i, s), -x(j, s)]

    for s in STATES:
        for r in (0, 1):
            yield [dest(s, r, j) for j in STATES]
            for j in STATES:
                for k in range(j):
                    yield [-dest(s, r, j), -dest(s, r, k)]
    for i, (r, _, nxt) in enumerate(rows):
        if nxt is None:
            continue
        for s in sorted(allowed[i]):
            for j in STATES:
                if j in allowed[nxt]:
                    yield [-x(i, s), -dest(s, r, j), x(nxt, j)]
                    yield [-x(i, s), dest(s, r, j), -x(nxt, j)]
                else:
                    yield [-x(i, s), -dest(s, r, j)]


def onehot_cnf(pair, blank):
    """Two roots, including a free final node at the end of each path."""
    rows = [None, None]
    for i, path in enumerate((pair, blank)):
        for read, move in path:
            rows[i] = (read, move, len(rows))
            i = len(rows)
            rows.append(None)
    assert len(rows) == 126

    # Separate reverse dynamic program for the anchor check.
    bad = [set() for _ in rows]
    for i in reversed(range(len(rows))):
        if rows[i] is None:
            continue
        r, u, a = rows[i]
        for j in range(i + 1, len(rows)):
            if rows[j] is None:
                continue
            s, v, b = rows[j]
            if r == s and (u != v or b in bad[a]):
                bad[i].add(j)
                bad[j].add(i)
    assert sum(map(len, bad)) == 2 * 3140
    assert all(j in bad[i] for i, j in combinations(ONEHOT_ANCHORS, 2))

    fresh = count(1).__next__
    cnf = []

    def one(n):
        choices = [fresh() for _ in range(n)]
        cnf.append(choices)
        for a, b in combinations(choices, 2):
            cnf.append([-a, -b])
        return choices

    x = [one(N) for _ in rows]
    action = [one(5) for _ in range(2 * N)]  # 0..3 write/move, 4 halt
    dest = [one(N) for _ in range(2 * N)]
    cnf.append([action[2 * s][4] for s in STATES])
    for s in STATES:
        cnf.append([-x[0][s], -action[2 * s][4]])
    for s, i in enumerate(ONEHOT_ANCHORS):
        cnf.append([x[i][s]])

    # Name the two unanchored states in order of first use. A state need
    # never occur, including the one with a stop on symbol zero.
    bound = len(ONEHOT_ANCHORS)
    used = [None] * N
    for i, row in enumerate(rows):
        previous = used.copy()
        for s, label in enumerate(x[i]):
            if s < bound and ONEHOT_ANCHORS[s] in bad[i]:
                cnf.append([-label])
                continue
            if s >= bound:
                if s > bound:
                    cnf.append([-label] + ([previous[s - 1]] if i else []))
                u = fresh()
                cnf.append([-label, u])
                cnf.append([-u, label] + ([previous[s]] if i else []))
                if i:
                    cnf.append([-previous[s], u])
                used[s] = u
            if row is None:
                continue
            r, move, nxt = row
            k = 2 * s + r
            cnf.append([-label, action[k][move]])
            for j in STATES:
                cnf.append([-label, -dest[k][j], x[nxt][j]])
                cnf.append([-label, dest[k][j], -x[nxt][j]])
    return cnf
