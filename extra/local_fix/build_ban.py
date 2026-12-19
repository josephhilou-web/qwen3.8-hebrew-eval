"""Token block list: every token whose bytes contain a lead byte of Arabic, Cyrillic, CJK/Kana or Hangul, or a
full-width form (EF BC / EF BD, e.g. the Chinese comma). Hebrew (lead byte D7), the shekel sign and other E2
punctuation, and pure continuation-byte tokens stay allowed, so ״ ׳ ₪ can still be written."""
import json, struct, sys
BAN_LEAD = set(range(0xD0, 0xD4)) | set(range(0xD8, 0xDC)) | set(range(0xE3, 0xEE))
bs = list(range(ord("!"), ord("~") + 1)) + list(range(ord("¡"), ord("¬") + 1)) + list(range(ord("®"), ord("ÿ") + 1))
cs = bs[:]; n = 0
for b in range(256):
    if b not in bs: bs.append(b); cs.append(256 + n); n += 1
dec = {chr(c): b for b, c in zip(bs, cs)}
def tbytes(s):
    try: return bytes(dec[c] for c in s)
    except KeyError: return None  # special / added tokens
def banned(b):
    return b is not None and (any(x in BAN_LEAD for x in b) or b"\xef\xbc" in b or b"\xef\xbd" in b or b.endswith(b"\xef"))
def gguf_tokens(p):
    f = open(p, "rb")
    def r(fmt): s = struct.calcsize(fmt); return struct.unpack("<" + fmt, f.read(s))
    def rstr(): (n,) = r("Q"); return f.read(n).decode("utf-8", "replace")
    SZ = {0: "B", 1: "b", 2: "H", 3: "h", 4: "I", 5: "i", 6: "f", 7: "?", 10: "Q", 11: "q", 12: "d"}
    def rval(t):
        if t == 8: return rstr()
        if t == 9:
            (et,) = r("I"); (n,) = r("Q")
            if et == 8: return [rstr() for _ in range(n)]
            f.read(struct.calcsize(SZ[et]) * n); return None
        return r(SZ[t])[0]
    f.read(4); r("I"); r("Q"); (nkv,) = r("Q")
    for _ in range(nkv):
        k = rstr(); (t,) = r("I"); v = rval(t)
        if k == "tokenizer.ggml.tokens": return v
tj = json.load(open(sys.argv[1]))
v27 = {s: i for s, i in tj["model"]["vocab"].items()}
ban27 = sorted(i for s, i in v27.items() if banned(tbytes(s)))
g = gguf_tokens(sys.argv[2])
banfn = sorted(i for i, s in enumerate(g) if banned(tbytes(s)))
print("27B vocab", len(v27), "banned", len(ban27), "| Flash-Next vocab", len(g), "banned", len(banfn))
same = sum(1 for s, i in v27.items() if i < len(g) and g[i] == s)
print("same id->token in both:", same)
json.dump(ban27, open("ban_27b.json", "w")); json.dump(banfn, open("ban_fn.json", "w"))
