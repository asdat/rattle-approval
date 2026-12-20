"""Refute violations of the approval policy for arbitrary unsigned inputs."""
from pathlib import Path
import z3 as z
from mir import MAX, interpret
from source import evaluate

args = z.Ints('request action author reviewer_a reviewer_b expiry a b closed last id target actor now kind')
request, action, author, ra, rb, expiry, a, b, closed, last, seq, target, actor, now, kind = args
domain = z.And(*[z.And(0 <= v, v <= MAX) for v in args])
roles = z.Distinct(0, author, ra, rb)
bound = z.And(request > 0, action > 0, seq == request, target == action)
timely = z.And(last <= now, now < expiry)
reviewer = z.Or(actor == ra, actor == rb)
bits = z.And(z.Or(a == 0, a == 1), z.Or(b == 0, b == 1))
ready = z.And(roles, bound, timely, bits, closed == 0)
# One row per authorized transition. Every other event must be a no-op.
vote_a = z.And(ready, kind == 1, actor == ra, a == 0)
vote_b = z.And(ready, kind == 1, actor == rb, b == 0)
veto = z.And(ready, kind == 2, reviewer)
consume = z.And(ready, kind == 3, actor == author, a+b == 2)
accepted = z.Or(vote_a, vote_b, veto, consume)
unchanged = (a, b, closed, last, 0)


def same(xs, ys):
    return z.And(*[x == y for x, y in zip(xs, ys, strict=True)])


# Ghost counters count actual accepted events for one immutable policy.
counts = z.Ints('votes_a votes_b vetoes uses')
va, vb, denies, uses = counts


def invariant(state, counters):
    x, y, reason, _ = state
    left, right, stops, runs = counters
    return z.And(*[z.Or(c == 0, c == 1) for c in counters],
                 x == left, y == right, stops + runs <= 1,
                 reason == 2*stops + 3*runs,
                 z.Implies(runs == 1, z.And(left == 1, right == 1)))


def properties(out):
    x, y, reason, stamp, status = out
    yes, voted, stopped, used = status != 0, status == 1, status == 2, status == 3
    next_counts = (va + z.If(z.And(voted, actor == ra), 1, 0),
                   vb + z.If(z.And(voted, actor == rb), 1, 0),
                   denies + z.If(stopped, 1, 0), uses + z.If(used, 1, 0))
    before = invariant(args[6:10], counts)
    return {
        'admission': yes == accepted,
        'exact_vote_a': z.Implies(vote_a, same(out, (1, b, 0, now, 1))),
        'exact_vote_b': z.Implies(vote_b, same(out, (a, 1, 0, now, 1))),
        'exact_veto': z.Implies(veto, same(out, (a, b, 2, now, 2))),
        'exact_use': z.Implies(consume, same(out, (a, b, 3, now, 3))),
        'rejection': z.Implies(z.Not(accepted), same(out, unchanged)),
        'roles': z.Implies(yes, roles),
        'binding': z.Implies(yes, bound),
        'deadline': z.Implies(yes, z.And(timely, stamp == now)),
        'event_type': z.Implies(yes, kind == status),
        'reviewer_only': z.Implies(z.Or(voted, stopped), z.And(reviewer, actor != author)),
        'unique_vote': z.Implies(voted, z.And(x+y == a+b+1,
                        z.Implies(actor == ra, a == 0), z.Implies(actor == rb, b == 0))),
        'quorum': z.Implies(used, z.And(a == 1, b == 1, actor == author, reason == 3)),
        'finality': z.Implies(closed != 0, same(out, unchanged)),
        'malformed': z.Implies(z.Not(bits), same(out, unchanged)),
        'ranges': z.And(*[z.And(0 <= v, v <= MAX) for v in out], status <= 3),
        'history_step': z.Implies(before, invariant(out[:4], next_counts)),
        'prior_votes': z.Implies(z.And(before, used), z.And(va == 1, vb == 1, denies == 0, uses == 0)),
    }


def obligations():
    direct, unsafe = evaluate(Path('approval/src/lib.rt').read_text(), args, 5)
    paths, risk = interpret('approval', args, 5)
    cases = {'source_contracts': [unsafe], 'missing_return_or_overflow': [risk],
             'history_base': [z.Not(invariant((0, 0, 0, last), (0, 0, 0, 0)))]}
    # Combine paths only when their symbolic outputs are syntactically identical.
    groups = {}
    for path, output in paths:
        groups.setdefault(output, []).append(path)
    for output, conditions in groups.items():
        path = z.Or(*conditions)
        claims = properties(output)
        claims['source_equals_mir'] = same(output, direct)
        for key, claim in claims.items():
            cases.setdefault(key, []).append(z.And(path, z.Not(claim)))
    return {key: z.And(domain, z.Or(*bad)) for key, bad in cases.items()}


if __name__ == '__main__':
    for name, formula in obligations().items():
        solver = z.Solver()
        solver.add(formula)
        Path('build', name + '.smt2').write_text(solver.to_smt2())
        answer = solver.check()
        if answer != z.unsat:
            raise SystemExit(f'{name}: {solver.model() if answer == z.sat else solver.reason_unknown()}')
        print(name, 'UNSAT')
