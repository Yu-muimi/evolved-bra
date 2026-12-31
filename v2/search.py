"""evolved-bra V2 の探索：python search.py 体の大きさ(200|310|515|728|850|1200) [世代数=11]

進化計算と、機械学習（ガウス過程）の予想を組み合わせる。結果は runs/search_大きさ.jsonl に1案ずつ足され、途中で止めても続きから再開する。
はじめの 24 案は、公開した記録（../docs/v2/data）と同じ設計を使う。
"""
import json, sys, time
from pathlib import Path
import numpy as np
import design_full as D
from score import score, tight

HERE = Path(__file__).parent
DATA = HERE.parent / "docs" / "v2" / "data"
KIDS, CAND = 12, 600                          # 1世代に計算する案の数と、その候補の数
CX, CY = [v.ravel() for v in np.meshgrid(np.linspace(0, 1, D.GX), np.linspace(0, 1, D.GY))]


def rows(f):
    return [json.loads(l) for l in Path(f).read_text("utf8").splitlines()]


def published(size):
    return rows(DATA / f"search_{size}.jsonl")


def feat(g):
    """予想に使う特徴：各所の生地の硬さと、ほかの寸法"""
    return np.concatenate([D.field(g, CX, CY), np.asarray(g)[D.N_MAP:]])


class GP:
    """ガウス過程。硬さの地図と寸法で別の長さ尺度を持ち、当てはまりの良い組を選ぶ"""
    def __init__(self, X, y):
        self.m, self.s = y.mean(), y.std() + 1e-9
        t, best = (y - self.m) / self.s, (-1e18,)
        for a in (1.5, 3., 6.):
            for b in (0.7, 1.4, 2.8):
                for nz in (3e-3, 3e-2):
                    K = self.k(X, X, a, b) + nz * np.eye(len(X))
                    L = np.linalg.cholesky(K)
                    al = np.linalg.solve(L.T, np.linalg.solve(L, t))
                    v2 = t @ al / len(t)
                    ll = -0.5 * len(t) * np.log(v2) - np.log(np.diag(L)).sum()
                    if ll > best[0]:
                        best = (ll, a, b, L, al, v2)
        _, self.a, self.b, self.L, self.al, self.v2 = best
        self.X = X

    @staticmethod
    def k(A, B, a, b):
        n = D.N_MAP
        d = lambda P, Q: np.maximum((P ** 2).sum(1)[:, None] + (Q ** 2).sum(1) - 2 * P @ Q.T, 0)
        r = d(A[:, :n], B[:, :n]) / a ** 2 + d(A[:, n:], B[:, n:]) / b ** 2
        q = np.sqrt(5 * r)
        return (1 + q + 5 * r / 3) * np.exp(-q)

    def __call__(self, Z):
        K = self.k(Z, self.X, self.a, self.b)
        v = np.linalg.solve(self.L, K.T)
        return self.m + self.s * (K @ self.al), self.s * np.sqrt(np.maximum(self.v2 * (1 - (v ** 2).sum(0)), 1e-9))


def goals(r):
    return np.array([r["cut"], -tight(r), -r["hard"]])       # どれも大きいほど良い


def front(F):
    """負けていない順の段と、混み具合で並べる"""
    rank, left, k = np.zeros(len(F), int), np.arange(len(F)), 0
    while len(left):
        P = F[left]
        lose = np.array([((P >= p).all(1) & (P > p).any(1)).any() for p in P])
        rank[left[~lose]] = k
        left, k = left[lose], k + 1
    crowd = np.zeros(len(F))
    for r in range(k):
        i = np.where(rank == r)[0]
        for m in range(F.shape[1]):
            o = i[np.argsort(F[i, m])]
            span = np.ptp(F[o, m]) + 1e-9
            crowd[o[[0, -1]]] = 9
            crowd[o[1:-1]] += (F[o[2:], m] - F[o[:-2], m]) / span
    return np.lexsort((-crowd, rank)), rank


def child(rng, a, b):
    g = a.copy()
    if rng.random() < 0.7:                                    # かけ合わせ：地図は場所のまとまりで、寸法は1つずつ混ぜる
        x, y, r = rng.random(), rng.random(), rng.uniform(0.2, 0.7)
        w = 1 / (1 + np.exp((np.hypot(CX - x, CY - y) - r) / 0.08))
        g[:D.N_MAP] = a[:D.N_MAP] * (1 - w) + b[:D.N_MAP] * w
        m = rng.random(len(D.REST)) < 0.5
        g[D.N_MAP:][m] = b[D.N_MAP:][m]
    if rng.random() < 0.8:                                    # 突然変異
        m = rng.random(D.N) < rng.choice([0.05, 0.15, 0.4])
        g[m] += rng.normal(0, rng.choice([0.05, 0.15, 0.3]), m.sum())
    if rng.random() < 0.25:                                   # 地図を隣へずらす、全体を柔らかくする
        z = g[:D.N_MAP].reshape(D.GY, D.GX)
        z = z - rng.uniform(0.02, 0.2) if rng.random() < 0.5 else np.roll(z, rng.choice([-1, 1]), rng.integers(2))
        g[:D.N_MAP] = z.ravel()
    return np.clip(g, 0, 1)


def propose(db, gen):
    """これまでの結果 db から、世代 gen の案を選ぶ。[(設計, 親の番号, 選び方, 予想)]"""
    rng = np.random.default_rng(1000 + gen); ok = [e for e in db if "r" in e]
    F, S, G = np.array([goals(e["r"]) for e in ok]), np.array([score(e["r"]) for e in ok]), np.array([e["g"] for e in ok])
    order, _ = front(F); pool = list(dict.fromkeys([*order[:36], *np.argsort(-S)[:12]]))
    X = np.array([feat(g) for g in G]); gp = [GP(X, F[:, k]) for k in range(3)]; kids = []
    for _ in range(CAND):
        i, j = rng.choice(pool, 2)
        kids.append((child(rng, G[i], G[j]), [ok[i]["id"], ok[j]["id"]]))
    Z = np.array([feat(k[0]) for k in kids]); mu, sd = [np.array(v) for v in zip(*[p(Z) for p in gp])]
    taken, out = np.zeros(CAND, bool), []
    for n in range(KIDS):
        w, how = np.array([1, 15, 30.]), "predicted" if n < 5 else "exploratory"      # 今の採点で良さそうな案と、まだ分からない案
        if 5 <= n < 10:                                      # 採点の重みを振って、案の幅を広げる
            w, how = np.array([1, 15 * 4 ** rng.uniform(-1, 1), 30 * 4 ** rng.uniform(-1, 1)]), "widened"
        u = w @ mu + (0.5 if n < 10 else 3.0) * np.sqrt((w ** 2) @ sd ** 2)
        near = np.min(np.linalg.norm(Z[:, None] - Z[taken][None], axis=2), 1) if taken.any() else np.full(CAND, 9)
        u[taken | (near < 0.15)] = -1e9
        k = int(np.argmax(u)); taken[k] = True
        out.append((kids[k][0], kids[k][1], how, [round(float(v), 3) for v in mu[:, k]]))
    return out


def main(size, gens):
    from lab import SizeLab
    log = HERE / "runs" / f"search_{size}.jsonl"; log.parent.mkdir(exist_ok=True)
    db = rows(log) if log.exists() else []; lab = SizeLab(size); f = log.open("a", encoding="utf8")

    def trial(g, gen, par, how, pred=None):
        e = dict(id=len(db), gen=gen, par=par, how=how, g=[round(float(v), 4) for v in g], pred=pred)
        try: e["r"] = lab.run(e["g"])
        except (FloatingPointError, AssertionError, np.linalg.LinAlgError): e["fail"] = "diverged"
        db.append(e); f.write(json.dumps(e, ensure_ascii=False, default=float) + "\n"); f.flush()
        print(size, f"世代{gen}", f"#{e['id']}", how, f"{score(e['r']):.1f}点" if "r" in e else "発散", flush=True)

    for gen in range(gens):
        n = sum(e["gen"] == gen for e in db); t = time.time()
        plan = [(e["g"], e["par"], e["how"], None) for e in published(size) if e["gen"] == 0] if gen == 0 else None
        if n >= (len(plan) if plan else KIDS): continue
        for g, par, how, pred in (plan or propose([e for e in db if e["gen"] < gen], gen))[n:]: trial(g, gen, par, how, pred)
        b = max((e for e in db if "r" in e), key=lambda e: score(e["r"]))
        print(f"世代{gen}まで {len(db)}案　最高 {score(b['r']):.1f}点（#{b['id']}）　{time.time() - t:.0f}秒", flush=True)


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ("200", "310", "515", "728", "850", "1200"): sys.exit(__doc__)
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 11)
