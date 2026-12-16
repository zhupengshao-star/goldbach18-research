"""Check the leaf witnesses used by fixed242.cert.

Tape halves are nonnegative integers, least significant bit nearest the
head. The right half includes the current square. Both extend with zeros.
"""

from collections import defaultdict, deque
from math import isqrt


def word(p, q):
    return (1 << (p + q + 3)) - 1 - (1 << (p + 1))


def prime(n):
    return n >= 2 and all(n % i for i in range(2, isqrt(n) + 1))


def successor(p, q):
    return (p + q, 2) if prime(p) and prime(q) else (p - 1, q + 1)


def odd_end(p, q):
    # Even sums can never produce an odd output. For odd sums we compute
    # the forced terminal sum. After a promotion the pair is (odd,2), so
    # within three further promotions the left number is divisible by 3.
    if (p + q) % 2 == 0:
        return None
    while p > 1:
        p, q = successor(p, q)
    return p + q


def advance(left, right, op):
    assert op >= 0
    right = (right & ~1) | (op & 1)
    if op & 2:
        return op // 4, 2 * left + (right & 1), right >> 1
    return op // 4, left >> 1, 2 * right + (left & 1)


def frontier(table, p, q, steps):
    """Replay until the claimed meeting, excluding any earlier success."""
    assert min(p, q) >= 2 and steps >= 0
    goal = word(*successor(p, q))
    state, left, right = 0, 0, word(p, q)
    mask = 0
    for i in range(steps + 1):
        assert (state, left, right) != (0, 0, goal)
        if i == steps:
            return (state, left, right), mask
        key = 2 * state + (right & 1)
        # The witness mask uses a legacy indexing with states A and K swapped.
        label = {0: 10, 10: 0}.get(state, state)
        mask |= 1 << (2 * label + (right & 1))
        state, left, right = advance(left, right, table[key])


def meet(table, data):
    kind, p, q, i, r, s, j, mask = data
    a, m = frontier(table, p, q, i)
    b, n = frontier(table, r, s, j)
    assert a == b and (m | n) == mask
    if kind == 2:
        assert odd_end(p, q) != odd_end(r, s)
    else:
        # One start is strictly downstream of the other. A common frontier
        # before their required targets forces recurrence on the chain.
        assert kind == 6
        while p >= 2 and p + q <= r + s:
            p, q = successor(p, q)
            if (p, q) == (r, s):
                return
        raise AssertionError("unrelated inputs")


def block(table, state, right, goal):
    """Find an early halt, a cycle, or a segment translating indefinitely."""
    past, last = set(), {}
    east, west = {}, {}
    x = left = 0
    for i in range(4097):
        assert (state, left, right) != (0, 0, goal)
        key = 2 * state + (right & 1)
        op = table[key]
        if op == -1:
            return
        assert op >= 0
        if (state, left, right) in past:
            return
        past.add((state, left, right))
        # A repeated near side plus an untouched boundary lets the segment
        # repeat. A 1 stranded beyond that boundary excludes the goal forever.
        if (state, right) in east:
            y, start = east[state, right]
            if y < x and last.get(y - 1, -1) < start and left:
                return
        if (key, left) in west:
            y, start = west[key, left]
            if y > x and last.get(y + 1, -1) < start and right.bit_length() > goal.bit_length():
                return
        east[state, right] = west[key, left] = (x, i)
        last[x] = i
        state, left, right = advance(left, right, op)
        x += 1 if op & 2 else -1
    raise AssertionError("no forward witness within the checker budget")


def backward(table, source, goal):
    """Exact backward closure inside the forward-reachable state graph."""
    states = [0]
    incoming = defaultdict(list)
    for state in states:
        for bit in (0, 1):
            op = table[2 * state + bit]
            assert op != -2
            if op == -1:
                continue
            dest = op // 4
            incoming[dest].append((state, bit, op % 4))
            if dest not in states:
                states.append(dest)

    todo = [(0, 0, goal)]
    seen = set(todo)
    for state, left, right in todo:
        assert (state, left, right) != (0, 0, source)
        for prev, bit, move in incoming[state]:
            if move & 2:
                if (left & 1) != (move & 1):
                    continue
                before = prev, left >> 1, 2 * right + bit
            else:
                if ((right >> 1) & 1) != (move & 1):
                    continue
                before = prev, 2 * left + (right & 1), 2 * (right >> 2) + bit
            if before not in seen:
                assert len(seen) < 500
                seen.add(before)
                todo.append(before)


def windows(table, source, goal):
    """Forward overapproximation with six near bits per side.

    Each six-bit word on a given side admits a set of possible seventh
    bits. If the set grows, also update every earlier transition using it.
    """
    def abstract(word):
        return word & 1, 0, (word >> 1) & 63

    # Index bit 6 distinguishes the right half from the left half.
    extensions = [0] * 128
    waiting = defaultdict(list)
    extensions[0] = 1
    tail = source >> 1
    while True:
        extensions[64 + (tail & 63)] |= 1 << ((tail >> 6) & 1)
        if not tail:
            break
        tail >>= 1
    todo = [abstract(source)]
    seen = set(todo)
    target = abstract(goal)

    def extend(row, popped, pushed, choices):
        for bit in (0, 1):
            if (choices >> bit) & 1:
                far = ((popped & 63) >> 1) + 32 * bit
                point = (row, pushed, far) if popped >= 64 else (row, far, pushed)
                if point not in seen:
                    seen.add(point)
                    todo.append(point)

    for point in todo:
        assert target != point and len(seen) < 100000
        key, left, right = point
        op = table[key]
        assert op != -2
        if op == -1:
            continue
        popped, opposite = (right + 64, left) if op & 2 else (left, right + 64)
        new = (opposite & 63) * 2 + (op & 1)
        context = (opposite & 64) + (new & 63)
        continuation = 1 << (new >> 6)
        if not (extensions[context] & continuation):
            extensions[context] |= continuation
            for row, pushed in waiting[context]:
                extend(row, context, pushed, continuation)
        row = (op // 4) * 2 + (popped & 1)
        waiting[popped].append((row, new & 63))
        extend(row, popped, new & 63, extensions[popped])


def members(bits):
    while bits:
        low = bits & -bits
        bits ^= low
        yield low.bit_length() - 1


def one_stack(table, source, goal):
    """Backward saturation for an exact right stack and three left bits.

    NFA arc slots are 2 * control + input_bit. Destinations are bitsets.
    A left move pushes two symbols in place of one, so its inverse needs
    a path of length two. Either value of the forgotten left bit is legal.
    """
    width = 8
    base = width * 18
    end = base + goal.bit_length() - 1
    out = [0] * (2 * (end + 1))
    first, second = defaultdict(list), defaultdict(set)
    todo = deque()

    def add(slot, sinks):
        fresh = sinks & ~out[slot]
        if fresh:
            out[slot] |= fresh
            todo.append((slot, fresh))

    for i in range(goal.bit_length()):
        control = base + i - 1 if i else 0
        add(2 * control + ((goal >> i) & 1), 1 << (base + i))
    add(2 * end, 1 << end)
    for cell, op in enumerate(table):
        assert op != -2
        if op == -1:
            continue
        for left in range(width):
            slot = 2 * (width * (cell // 2) + left) + (cell & 1)
            dest = (op // 4) * width
            if op & 2:
                add(slot, 1 << (dest + (2 * left + op % 2) % width))
            else:
                for extra in (0, width // 2):
                    key = 2 * (dest + extra + left // 2) + (left & 1)
                    first[key].append((slot, op & 1))

    while todo:
        key, delta = todo.popleft()
        for slot, write in first[key]:
            for mid in members(delta):
                tail = 2 * mid + write
                second[tail].add(slot)
                add(slot, out[tail])
        for slot in second[key]:
            add(slot, delta)
    for key, edges in first.items():
        for slot, write in edges:
            for mid in members(out[key]):
                assert out[2 * mid + write] & ~out[slot] == 0

    def step(nodes, bit):
        result = 0
        for node in members(nodes):
            result |= out[2 * node + bit]
        return result

    nodes = 1  # Entry A, three left zeros.
    while source:
        nodes = step(nodes, source & 1)
        source >>= 1
    while (extra := step(nodes, 0)) & ~nodes:
        nodes |= extra
    assert not (nodes >> end) & 1


def check_leaf(table, kind, data):
    if kind == 12:
        meet(table, data)
        return
    p, q = data
    assert min(p, q) >= 2
    source, goal = word(p, q), word(*successor(p, q))
    if kind in (1, 2, 3, 4):
        block(table, 0, source, goal)
    elif kind == 5:
        backward(table, source, goal)
    elif kind == 6:
        windows(table, source, goal)
    elif kind == 7:
        for start in range(18):
            block(table, start, 0, word(2, 2))
    elif kind == 8:
        one_stack(table, word(2, 2), word(4, 2))
    else:
        raise AssertionError("unknown certificate kind")
