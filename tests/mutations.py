"""Require a concrete witness for each deliberate bug in a temporary copy."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import z3

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'proof'))
from verify import obligations

source = (root / 'approval/src/lib.rt').read_text()
header, body = source.split('\n{\n')
bugs = [
    ('finality', 'closed != 0', 'closed == 3'),
    ('prior_votes', 'closed != 0', 'closed == 2'),
    ('malformed', 'a > 1 || ', ''),
    ('malformed', 'b > 1 || ', ''),
    ('deadline', 'last > now || ', ''),
    ('deadline', 'now >= expiry', 'now > expiry'),
    ('binding', 'id != request || ', ''),
    ('binding', ' || target != action', ''),
    ('roles', 'author == reviewer_a || ', ''),
    ('roles', 'author == reviewer_b || ', ''),
    ('roles', ' || reviewer_a == reviewer_b', ''),
    ('quorum', 'actor == author && ', ''),
    ('prior_votes', 'a == 1 && ', ''),
    ('prior_votes', ' && b == 1', ''),
    ('reviewer_only', 'actor != reviewer_a && actor != reviewer_b', 'actor == 0'),
    ('unique_vote', ' && a == 0', ''),
    ('unique_vote', ' && b == 0', ''),
    ('history_step', '(1, b, 0, now, 1)', '(1, 1, 0, now, 1)'),
    ('history_step', '(a, b, 2, now, 2)', '(a, b, 0, now, 2)'),
    ('history_step', '(a, b, 3, now, 3)', '(a, b, 0, now, 3)'),
    ('admission', 'if kind == 2', 'if kind == 2 && a == 0'),
    ('rejection', 'closed, last, 0', 'closed, now, 0'),
]
with tempfile.TemporaryDirectory() as work:
    os.chdir(work)
    Path('approval/src').mkdir(parents=True)
    for prop, old, new in bugs:
        if body.count(old) != 1:
            raise RuntimeError(old)
        Path('approval/src/lib.rt').write_text(header + "\n{\n" + body.replace(old, new, 1))
        subprocess.run([root / 'compile.sh'], check=True)
        s = z3.Solver()
        s.add(obligations()[prop])
        if s.check() != z3.sat:
            raise RuntimeError(f'No counterexample for {prop} after changing {old}')
        print('Detected', prop, old.strip(), '=>', new.strip() or '[removed]')
    os.chdir(root)
