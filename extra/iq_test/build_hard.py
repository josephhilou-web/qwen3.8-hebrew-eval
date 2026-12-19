"""Harder tier of the reasoning test (fresh problems, answers computed by code)."""
import json, itertools, math
from fractions import Fraction
from functools import reduce
from sympy import divisor_count

I = []
def add(cat, q, ans, kind="int"):
    I.append({"id": f"h{len(I)+1:02d}", "cat": cat, "question": q, "answer": str(ans), "kind": kind})

best, hc = 0, []
for n in range(1, 1001):
    d = divisor_count(n)
    if d > best: best = d; hc.append(n)
add("math", "Call a positive integer n 'record-setting' if n has more positive divisors than every positive integer smaller than n (1 counts as record-setting). How many record-setting integers are there from 1 to 1000?", len(hc))
add("math", "How many permutations of the numbers 1, 2, ..., 8 have exactly two fixed points (positions i where the permutation puts i)?",
    sum(1 for p in itertools.permutations(range(8)) if sum(p[i] == i for i in range(8)) == 2))
N = 10**6
sq = {i*i for i in range(1, 1001)}; cu = {i**3 for i in range(1, 101)}; six = {i**6 for i in range(1, 11)}
add("math", "How many integers from 1 to 1,000,000 inclusive are perfect squares or perfect cubes, but not perfect sixth powers?", len((sq | cu) - six))
add("math", "How many strings of length 10 over the digits 0, 1, 2 have no two adjacent equal digits and have the same first and last digit?",
    sum(1 for s in itertools.product(range(3), repeat=10) if s[0] == s[-1] and all(s[i] != s[i+1] for i in range(9))))
rep = {0}
for n in range(1, 200):
    if any(n - c >= 0 and (n - c) in rep for c in (7, 11, 13)): rep.add(n)
add("math", "What is the largest positive integer that cannot be written as 7a + 11b + 13c with a, b, c non-negative integers?", max(n for n in range(200) if n not in rep))
p = [Fraction(1), Fraction(1, 2)]
for n in range(2, 11): p.append((p[n-1] + p[n-2]) / 2)
add("probability", "A frog starts at 0 on a number line. Every second it jumps forward by 1 or by 2, each with probability 1/2, independently. What is the probability that it lands exactly on 10 at some point? Give a fraction in lowest terms.", f"{p[10].numerator}/{p[10].denominator}", "frac")
# expected fair-coin flips until THTH appears: Markov chain on longest matched prefix
pat = "THTH"
def nxt(state, c):
    s = pat[:state] + c
    while s and not pat.startswith(s): s = s[1:]
    return len(s)
E = [Fraction(0)] * 5
import sympy
e = sympy.symbols("e0:4"); eqs = [sympy.Eq(e[s], 1 + sum(sympy.Rational(1, 2) * (0 if nxt(s, c) == 4 else e[nxt(s, c)]) for c in "HT")) for s in range(4)]
add("probability", "A fair coin is flipped until the pattern T, H, T, H appears in four consecutive flips. What is the expected total number of flips?", sympy.solve(eqs, e)[e[0]])
cells = [(r, c) for r in range(5) for c in range(5)]
def att(a, b): return a[0] == b[0] or a[1] == b[1] or abs(a[0]-b[0]) == abs(a[1]-b[1])
add("logic", "In how many ways can 3 identical queens be placed on a 5 x 5 board so that no two attack each other?",
    sum(1 for t in itertools.combinations(cells, 3) if not any(att(a, b) for a, b in itertools.combinations(t, 2))))
c1, c2 = (12, 3), (3, 5)   # incenters, r = (8+15-17)/2 = 3, rectangle (0,0)-(15,8) cut by diagonal (0,0)-(15,8)
add("logic", "A 15 x 8 rectangle is cut along one diagonal into two right triangles. A circle is inscribed in each triangle. What is the square of the distance between the two circles' centres?",
    (c1[0]-c2[0])**2 + (c1[1]-c2[1])**2)
add("math", "Find the sum of all positive integers n for which n^2 + 30n + 2000 is a perfect square.",
    sum(n for n in range(1, 5000) if math.isqrt(n*n + 30*n + 2000)**2 == n*n + 30*n + 2000))
H1 = "from functools import reduce\ndata = [('b', 3), ('a', 3), ('c', 1), ('a', 2), ('b', 1)]\ns = sorted(data, key=lambda t: (-t[1], t[0]))\nr = reduce(lambda acc, t: acc * 2 + t[1], s, 0)\nprint(r, s[2][0] + s[-1][0])"
H2 = "def h(n):\n    c = 0\n    while n:\n        n &= n - 1\n        c += 1\n    return c\n\nprint(sum(h(i) for i in range(1, 257)) - h(255) * h(256))"
def run(code):
    import io, contextlib
    b = io.StringIO()
    with contextlib.redirect_stdout(b): exec(code, {})
    return b.getvalue().strip()
for c in (H1, H2):
    add("code", "What does this Python 3 program print? Give the exact output.\n\n```python\n" + c + "\n```", run(c), "str")
# monotone lattice paths (0,0)->(6,6), R/U steps, staying strictly below the diagonal except at the endpoints
def paths():
    cnt = 0
    for steps in itertools.combinations(range(12), 6):
        x = y = 0; ok = True
        for i in range(12):
            if i in steps: x += 1
            else: y += 1
            if 0 < i < 11 and not y < x: ok = False; break
        cnt += ok
    return cnt
add("algorithms", "A path goes from (0,0) to (6,6) using unit steps right (+1,0) or up (0,+1). How many such paths satisfy y < x at every point except the start and the end?", paths())
with open("items_hard.jsonl", "w") as f:
    for it in I: f.write(json.dumps(it) + "\n")
for it in I: print(it["id"], it["cat"], "->", it["answer"])
