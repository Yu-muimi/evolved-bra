"""探索の再現の試験（GPU 不要）：公開した記録の途中までの結果から次の世代を提案させ、実際に計算した案と同じになるかを見る"""
import sys
import numpy as np
from search import KIDS, propose, published
from score import score

ok = []
for size in ("200", "310", "515", "728", "850", "1200"):
    db = published(size); n = 0; gens = range(1, max(e["gen"] for e in db) + 1)
    for gen in gens:
        real = [e for e in db if e["gen"] == gen]
        n += sum(np.abs(np.round(g, 4) - np.array(e["g"])).max() < 1.5e-4 and par == e["par"] for (g, par, _, _), e in zip(propose([e for e in db if e["gen"] < gen], gen), real))
    s = all(abs(score(e["r"]) - e["score"]) < 1e-3 for e in db if "r" in e); ok += [n == KIDS * len(gens), s]
    print(f"{'合格' if ok[-2] else '不合格'}  {size} mL：{KIDS * len(gens)} 案のうち {n} 案が一致　{'合格' if s else '不合格'}  評価点の計算", flush=True)
print(f"\n{sum(ok)} / {len(ok)} 合格"); sys.exit(0 if all(ok) else 1)
