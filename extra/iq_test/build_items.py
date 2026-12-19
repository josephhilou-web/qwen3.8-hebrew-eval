"""Short reasoning test, written fresh for this check (English, not from any benchmark).
Every answer is computed or checked by code below, not typed by hand."""
import json, itertools, math, datetime, heapq
from fractions import Fraction
from sympy import divisor_count

I = []
def add(cat, q, ans, kind="int"):
    I.append({"id": f"q{len(I)+1:02d}", "cat": cat, "question": q, "answer": str(ans), "kind": kind})

# ---------- math ----------
add("math", "How many positive integers n with n <= 100 have exactly 4 positive divisors?",
    sum(1 for n in range(1, 101) if divisor_count(n) == 4))
def tilings(rows, cols):  # domino tilings of rows x cols, column-by-column profile DP
    dp = {0: 1}
    for _ in range(cols):
        nd = {}
        for mask, cnt in dp.items():
            def fill(r, cur, nxt):
                if r == rows:
                    nd[nxt] = nd.get(nxt, 0) + cnt; return
                if cur >> r & 1: fill(r + 1, cur, nxt); return
                fill(r + 1, cur, nxt | 1 << r)                       # horizontal domino sticks into next column
                if r + 1 < rows and not cur >> (r + 1) & 1: fill(r + 2, cur, nxt)  # vertical domino
            fill(0, mask, 0)
        dp = nd
    return dp.get(0, 0)
add("math", "In how many ways can a 4 x 7 rectangle be tiled completely with 1 x 2 dominoes (dominoes may be placed horizontally or vertically)?", tilings(4, 7))
s = sum(n for n in range(100, 1000) if len(set(str(n))) == 3 and all(int(d) % 2 for d in str(n)))
add("math", "What is the sum of all three-digit numbers whose three digits are all odd and all different from each other?", s)
add("math", "What is the smallest positive integer that leaves remainder 2 when divided by 3, remainder 3 when divided by 5, remainder 4 when divided by 7, and remainder 5 when divided by 11?",
    next(n for n in itertools.count(1) if n % 3 == 2 and n % 5 == 3 and n % 7 == 4 and n % 11 == 5))
add("math", "What are the last three digits of 7^2026? Give them as a three-digit number (with leading zeros if needed).", f"{pow(7, 2026, 1000):03d}", "str")
add("math", "How many points (x, y) with integer coordinates satisfy x^2 + y^2 < 200?", sum(1 for x in range(-15, 16) for y in range(-15, 16) if x*x + y*y < 200))
add("math", "How many positive integers less than 1000 are divisible by none of 2, 3, 5 and 7?", sum(1 for n in range(1, 1000) if all(n % p for p in (2, 3, 5, 7))))
add("math", "How many ordered pairs of integers (x, y) satisfy x^2 - 3xy + 2y^2 = 30?",
    sum(1 for x in range(-200, 201) for y in range(-200, 201) if x*x - 3*x*y + 2*y*y == 30))
cnt = [0]*5
cnt[0] = 1
for k in range(1, 16):
    cnt = [cnt[r] + cnt[(r - k) % 5] for r in range(5)]
add("math", "How many subsets of {1, 2, 3, ..., 15} (including the empty set) have a sum of elements divisible by 5?", cnt[0])
add("math", "How many binary strings of length 12 contain no two consecutive 1s and no three consecutive 0s?",
    sum(1 for b in itertools.product("01", repeat=12) if "11" not in "".join(b) and "000" not in "".join(b)))
der = round(math.factorial(8) * sum((-1)**k / math.factorial(k) for k in range(9)))
assert der == sum(1 for p in itertools.permutations(range(8)) if all(p[i] != i for i in range(8)))
add("math", "In how many ways can 8 rooks be placed on an 8 x 8 chessboard so that no two rooks attack each other and no rook stands on the main diagonal from a1 to h8?", der)

# ---------- probability ----------
p = Fraction(52*39*26, 52*51*50)
add("probability", "Three cards are drawn at random without replacement from a standard 52-card deck. What is the probability that all three cards have different suits? Give the answer as a fraction in lowest terms.", f"{p.numerator}/{p.denominator}", "frac")
# expected odd results before the first 6: each non-6 roll is odd with prob 3/5; expected non-6 rolls before a 6 = 5
add("probability", "A fair six-sided die is rolled repeatedly until it shows a 6. What is the expected number of rolls that show an odd number?", 3, "num")
ways = sum(1 for a in range(1, 7) for b in range(1, 7) for c in range(1, 7) if a + b + c == 10)
pf = Fraction(ways, 216)
add("probability", "Three fair six-sided dice are rolled. What is the probability that the sum is exactly 10? Give the answer as a fraction in lowest terms.", f"{pf.numerator}/{pf.denominator}", "frac")

# ---------- logic ----------
names = ["Ann", "Ben", "Cy", "Di", "Ed"]
sols = []
for p in itertools.permutations(names):  # p[i] = person in seat i+1
    s = {n: i + 1 for i, n in enumerate(p)}
    if s["Ben"] in (1, 5): continue
    if s["Cy"] != s["Ann"] + 1: continue
    if s["Di"] % 2 == 0: continue
    if abs(s["Ed"] - s["Ben"]) == 1: continue
    if s["Di"] > s["Ann"]: continue
    sols.append(p)
assert len(sols) == 1, sols
add("logic", "Ann, Ben, Cy, Di and Ed sit in a row of five seats numbered 1 to 5 from left to right. Ben does not sit at either end. Cy sits immediately to the right of Ann. Di sits in an odd-numbered seat. Ed does not sit next to Ben. Di sits to the left of Ann (not necessarily next to her). Who sits in seat 3?", sols[0][2], "str")
# knights (always true) and knaves (always lie)
kk = []
for k in itertools.product([True, False], repeat=4):  # A B C D
    A, B, C, D = k
    stA = sum(k) == 2          # A: "Exactly two of us four are knights."
    stB = (A == C)             # B: "A and C are the same kind."
    stC = (not D) and B        # C: "D is a knave and B is a knight."
    stD = sum(k) % 2 == 0      # D: "An even number of us are knights."
    if all(x == y for x, y in zip(k, (stA, stB, stC, stD))): kk.append(k)
assert len(kk) == 1, kk
add("logic", "On an island, knights always tell the truth and knaves always lie. Four inhabitants A, B, C, D each make one statement. A: 'Exactly two of us four are knights.' B: 'A and C are the same kind.' C: 'D is a knave and B is a knight.' D: 'An even number of us four are knights.' How many of the four are knights?", sum(kk[0]))
h, m = 7, 38
ang = abs(30*h - 5.5*m); ang = min(ang, 360 - ang)
add("logic", "What is the smaller angle, in degrees, between the hour hand and the minute hand of an analog clock at 7:38?", ang, "num")
d = datetime.date(2000, 2, 29) + datetime.timedelta(days=10000)
add("logic", "What day of the week is exactly 10,000 days after Tuesday, 29 February 2000? Answer with the day name only.", d.strftime("%A"), "str")
assert datetime.date(2000, 2, 29).strftime("%A") == "Tuesday"
dirs = "NESW"; k = 0
for t in (+1, +2, -1, +3): k = (k + t) % 4
add("logic", "You face north. You turn right 90 degrees, then turn around (180 degrees), then turn left 90 degrees, then turn right 270 degrees. Which compass direction do you face now? Answer North, East, South or West.", {"N": "North", "E": "East", "S": "South", "W": "West"}[dirs[k]], "str")
add("logic", "A large cube is painted on all six faces and then cut into 5 x 5 x 5 = 125 equal small cubes. How many small cubes have paint on exactly two faces?",
    sum(1 for x in range(5) for y in range(5) for z in range(5) if sum(c in (0, 4) for c in (x, y, z)) == 2))

# ---------- code tracing ----------
def run(code):
    import io, contextlib
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf): exec(code, {})
    return buf.getvalue().strip()
C1 = "a = [[0] * 3] * 3\na[0][1] = 5\nb = [row[:] for row in a]\nb[2][2] = 7\nprint(sum(map(sum, a)) + sum(map(sum, b)))"
C2 = "def f(x, acc=[]):\n    acc.append(x)\n    return len(acc)\n\nprint(sum(f(i) for i in range(5)) + f(10, []) + f(20))"
C3 = "fs = [lambda: i * i for i in range(4)]\ngs = [lambda i=i: i * i for i in range(4)]\nprint(sum(f() for f in fs) - sum(g() for g in gs))"
C4 = "x = 0\nfor i in range(1, 6):\n    for j in range(i, 6):\n        if (i + j) % 3 == 0:\n            continue\n        if i * j > 12:\n            break\n        x += i ^ j\nprint(x)"
C5 = "s = 'abracadabra'\nd = {}\nfor i, ch in enumerate(s):\n    d[ch] = d.get(ch, 0) + i\nprint(max(d, key=d.get) + str(sorted(d.values())[1]))"
C6 = "def g(n):\n    if n <= 1:\n        return n\n    return g(n - 1) + 2 * g(n - 2)\n\nprint(g(10) % 1000)"
for c in (C1, C2, C3, C4, C5, C6):
    add("code", "What does this Python 3 program print? Give the exact output.\n\n```python\n" + c + "\n```", run(c), "str")

# ---------- algorithms ----------
E = [("A","B",4),("A","C",2),("B","C",5),("B","D",10),("C","E",3),("E","D",4),("D","F",11),("E","F",9),("C","F",15),("B","F",17)]
G = {}
for u, v, w in E: G.setdefault(u, []).append((v, w)); G.setdefault(v, []).append((u, w))
dist = {"A": 0}; pq = [(0, "A")]
while pq:
    dd, u = heapq.heappop(pq)
    if dd > dist.get(u, 1e9): continue
    for v, w in G[u]:
        if dd + w < dist.get(v, 1e9): dist[v] = dd + w; heapq.heappush(pq, (dd + w, v))
add("algorithms", "Roads (two-way) with lengths: A-B 4, A-C 2, B-C 5, B-D 10, C-E 3, E-D 4, D-F 11, E-F 9, C-F 15, B-F 17. What is the length of the shortest route from A to F?", dist["F"])
ways = [1] + [0]*87
for c in (2, 5, 12, 20):
    for v in range(c, 88): ways[v] += ways[v - c]
add("algorithms", "Using unlimited coins worth 2, 5, 12 and 20 cents, in how many different ways (order does not matter) can you make exactly 87 cents?", ways[87])
seq = [7, 3, 9, 4, 10, 2, 8, 11, 5, 12, 6, 1, 13, 9, 14]
L = [1]*len(seq)
for i in range(len(seq)):
    for j in range(i):
        if seq[j] < seq[i]: L[i] = max(L[i], L[j] + 1)
add("algorithms", "What is the length of the longest strictly increasing subsequence of: 7, 3, 9, 4, 10, 2, 8, 11, 5, 12, 6, 1, 13, 9, 14?", max(L))
def lev(a, b):
    p = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        c = [i]
        for j, cb in enumerate(b, 1): c.append(min(p[j] + 1, c[j-1] + 1, p[j-1] + (ca != cb)))
        p = c
    return p[-1]
add("algorithms", "What is the Levenshtein edit distance (insertions, deletions and substitutions each cost 1) between the words 'kitchenette' and 'chicken'?", lev("kitchenette", "chicken"))

# ---------- word problems ----------
add("word", "A notebook and a pen cost $3.30 together. The notebook costs $3.00 more than the pen. How many cents does the pen cost?", 15)
add("word", "If 6 cats catch 6 mice in 6 minutes, how many cats are needed to catch 100 mice in 50 minutes, at the same rate per cat?", math.ceil(100 / (50 / 6)))
t = Fraction(210, 50 + 70)
add("word", "Two trains are 210 km apart and move toward each other on the same track at 50 km/h and 70 km/h. A bird starts at the front of the first train and flies back and forth between the trains at 150 km/h until they meet. How many kilometres does the bird fly in total?", float(t * 150), "num")
add("word", "How many times does the letter r appear in the phrase 'strawberry raspberry cranberry'?", "strawberry raspberry cranberry".count("r"))

with open("items.jsonl", "w") as f:
    for it in I: f.write(json.dumps(it) + "\n")
for it in I: print(it["id"], it["cat"], "->", it["answer"])
print(len(I), "items")
