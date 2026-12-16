"""Reconstruct the trace constraints, then check the stored RUP refutation."""

import gzip
from itertools import combinations, count

from pysat.solvers import Minisat22


STEPS = 242
# Times index configurations before the next instruction. Their order fixes
# the state numbering in the formula, including the entry at time zero.
ANCHORS = (125, 7, 31, 138, 25, 30, 126, 227, 6, 121, 5, 36, 0, 67, 222, 237, 118, 42)


def trace(table, state):
    """Read symbols and (write,direction) codes from the true C(2,9) tape."""
    head = 0
    tape = set(range(14)) - {3}
    observations, states = [], [state]
    for _ in range(STEPS):
        bit = int(head in tape)
        op = table[2 * state + bit]
        assert op >= 0
        observations.append((bit, op % 4))
        if op & 1:
            tape.add(head)
        else:
            tape.discard(head)
        head += 1 if op & 2 else -1
        state = op // 4
        states.append(state)
    return observations, states


def formula(reference, templates):
    observed, _ = trace(reference, 14)  # O in few19
    for i, j in combinations(ANCHORS, 2):
        # The first difference must be a different action on the SAME bit.
        while max(i, j) < STEPS and observed[i] == observed[j]:
            i += 1
            j += 1
        assert max(i, j) < STEPS and observed[i][0] == observed[j][0]

    clauses = []
    variables = count(1)

    def exactly_one(size):
        row = [next(variables) for _ in range(size)]
        clauses.append(row)
        clauses.extend([-x, -y] for x, y in combinations(row, 2))
        return row

    # The fifth action is halt. Its destination is immaterial.
    state = [exactly_one(18) for _ in range(STEPS + 1)]
    action = [exactly_one(5) for _ in range(36)]
    dest = [exactly_one(18) for _ in range(36)]
    for number, moment in enumerate(ANCHORS):
        clauses.append([state[moment][number]])
    clauses.append([action[2 * j][4] for j, t in enumerate(ANCHORS) if t != 0])

    for i, (bit, move) in enumerate(observed):
        for j in range(18):
            cell = 2 * j + bit
            clauses.append([-state[i][j], action[cell][move]])
            for k in range(18):
                clauses.append([-state[i][j], -state[i + 1][k], dest[cell][k]])

    # Every blocking clause excludes exactly the machines extending the
    # indicated partial table, after translating it to anchor numbering.
    for table in templates:
        actual, labels = trace(table, 0)  # A in the normalized templates
        assert actual == observed
        rename = {labels[t]: j for j, t in enumerate(ANCHORS)}
        assert len(rename) == 18 and rename[0] == ANCHORS.index(0)
        clause = []
        for cell, op in enumerate(table):
            if op == -2:
                continue
            index = 2 * rename[cell // 2] + cell % 2
            if op == -1:
                clause.append(-action[index][4])
            else:
                clause.extend((-action[index][op % 4], -dest[index][rename[op // 4]]))
        clauses.append(clause)
    return clauses


def check_coverage(reference, templates, proof):
    clauses = formula(reference, templates)
    assert len(clauses) == 128601
    # No SAT search. For each addition, negating every literal must produce
    # a conflict by unit propagation in the formula accumulated so far.
    with Minisat22(bootstrap_with=clauses) as solver, gzip.open(proof, "rt", encoding="ascii") as stream:
        last = None
        for number, line in enumerate(stream, 1):
            assert last != []
            clause = list(map(int, line.split()))
            assert clause.pop() == 0 and 0 not in clause
            ok, _ = solver.propagate(assumptions=[-x for x in clause])
            assert ok is False, ("invalid RUP", number)
            solver.add_clause(clause)
            last = clause
        assert last == [] and number == 2778
    print(f"Coverage OK: {len(clauses)} clauses, {number} RUP additions, final empty clause.", flush=True)
