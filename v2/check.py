"""evolved-bra V2 の答え合わせ：python check.py 場面 体の大きさ [--strap-bug]

場面
  transfer        共通の設計・その大きさで探索した設計・evolved-bra V1 を着せる（論文の表3、図4）。--all で6つの設計を全部着せる（図3）
  sweat_and_wear、deep_breath、bra_too_small、bra_too_large、fine_mesh    条件を変える（図7）
  uniform         同じ形・同じきつさの、均一な生地 1.68 MPa と比べる（図6）
  asymmetry_1、asymmetry_2、asymmetry_3、flat、projecting、soft、firm、ptotic、large_asymmetry    別の体（図5）
結果は runs/check_場面_大きさ.json に書き、公開した値（docs/v2/data）と並べて出す。
--strap-bug は、肩ひもの計算の誤りを直す前の計算。checks.json の値はこちら、strap_corrected.json は直した後の値
"""
import json, sys, time
from pathlib import Path
import numpy as np
import model as M, multi
from lab import SIZES, SizeLab, summary
from score import score, tight
from search import DATA, HERE, published

COND = dict(transfer=("31", ("normal",)), sweat_and_wear=("21", ("sweat", "worn")), deep_breath=("21", ("breath",)), bra_too_small=("21", ("big",)), bra_too_large=("21", ("small",)), uniform=("21", ("normal",)), fine_mesh=("21", ("normal",)))
# 体つき。変える量は決めごとで、実測の分布から取ったものではない。体積はほぼ同じ（底の幅の2乗 × 出っぱり = 一定）
SHAPE = dict(flat=dict(width=1.12, out=1.12 ** -2), projecting=dict(width=.90, out=.90 ** -2), soft=dict(soft=.7), firm=dict(soft=1.4), ptotic=dict(droop=2.), large_asymmetry={})
OTHER = dict(asymmetry_1="41", asymmetry_2="42", asymmetry_3="43")


def best(size):
    return max((e for e in published(size) if "r" in e), key=lambda e: score(e["r"]))


def set_shape(name):
    """体つきを変えた体を登録し、その名前を返す。ブラは、その人の左右の平均の形に合わせて縫う"""
    side, dv = M.random_side(np.random.default_rng(31))
    if name == "large_asymmetry":                            # 左右の体積差 40 %、高さの差 12 mm、硬さの差 30 %
        dv = .40; v = 1 + np.array([-.5, .5]) * dv * 1.155; side = dict(width=tuple(v ** .2), out=tuple(v ** .6), soft=(1.15, .85), dy=(-.006, .006))
    else:
        k = dict(SHAPE[name]); M.DROOP *= k.pop("droop", 1.); side = {a: tuple(x * k.get(a, 1.) for x in side[a]) if a != "dy" else side[a] for a in side}
        even, old = dict(M.EVEN, **{a: (x, x) for a, x in k.items()}), M.set_side
        M.set_side = lambda d=None: old(even if d is None else d)
    multi.BODY[name] = dict(side), dv; return name


def main(kind, size, every=False):
    out, t0 = {}, time.time(); f = HERE / "runs" / f"check_{kind}_{size}.json"; f.parent.mkdir(exist_ok=True)
    key, cond = COND.get(kind) or (OTHER.get(kind) or set_shape(kind), ("normal",)); own, v1 = best(size), next(e for e in published("1200") if "V1 #306" in e["how"])
    todo = [(f"design_{size}", own["g"]), ("design_1200", best("1200")["g"]), ("v1_306", v1["g"])]
    if every or kind not in COND: todo = [(f"design_{z}", best(z)["g"]) for z in SIZES] + todo[2:]
    elif kind == "uniform": todo = todo[:1]
    elif kind != "transfer": todo = [todo[0], todo[2]]
    fixed = json.loads((DATA / "strap_corrected.json").read_text("utf8"))[size] if kind == "transfer" and M.STRAP_WEB else {}; c = json.loads((DATA / "checks.json").read_text("utf8"))
    old = fixed or (c["uniform_fabric" if kind == "uniform" else kind][size] if kind in COND else c["other_bodies"].get(f"{size}_{kind}", {}))
    lab = SizeLab(size, key, cond, kind != "fine_mesh")

    def go(n, g):
        out[n] = o = summary(lab.run(g)); f.write_text(json.dumps(out, indent=1), "utf8")
        print(f"\n{size} mL　{kind}　{n}　{time.time() - t0:.0f}秒"); p = old.get(n, {})
        for k, v in o.items(): print(f"  {k:26s} {v:9.3f}" + (f"   公開した値 {p[k]:9.3f}" if k in p else ""), flush=True)
        return o

    for n, g in dict(todo).items(): go(n, g)
    if kind == "uniform":                                    # 締め付けを変えて、きつさの差 0.012 までそろえる
        goal, P, q = out[f"design_{size}"]["tightness"], [], .6; one = lambda v: (lambda x, y: np.full(np.shape(x), v))
        for _ in range(7):
            multi.MOD = lambda d: dict(d, map=one(3), aniso=one(1.), band=3, strap=3, back=3, ease_cup=d["ease_cup"] * q, ease_band=d["ease_band"] * q, strap_p=d["strap_p"] * q)
            t = go("uniform", own["g"])["tightness"]; P.append((q, t))
            if abs(t - goal) < .012: break
            if len(P) < 2: q = float(np.clip(q * (goal / t) ** .6, .05, 1.5))
            else: (a, u), (b, v) = sorted(P, key=lambda p: abs(p[1] - goal))[:2]; q = float(np.clip(a + (goal - u) * (b - a) / (v - u) if v != u else q * .9, .05, 1.5))
        else: print("きつさを合わせきれなかった", P)


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    if len(a) != 2 or a[0] not in {**COND, **OTHER, **SHAPE} or a[1] not in SIZES: sys.exit(__doc__)
    if "--strap-bug" in sys.argv: M.STRAP_WEB = 0.
    main(*a, "--all" in sys.argv)
