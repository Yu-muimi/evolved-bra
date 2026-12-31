"""evolved-bra V2 の採点：1つの大きさの体に設計を着せ、走らせて歩かせ、論文の値を出す

点 = 揺れの減り − 15 × きつさ − 30 × 硬い生地の量 − 200 × max(要る摩擦 − 0.23, 0)
体は実測の動き・上腕つき・左右差あり。ブラは、同じ大きさの左右が同じ体に合わせて縫う。きつさ 1.0 は、同じ体に着せた標準の型
"""
import numpy as np
import model as M, evaluate as E, multi, run as R, design_full as F
from score import REF, score, tight

SIZES = {"200": "p", "310": "a", "515": "b", "728": "c", "850": "d", "1200": "u"}      # 片側の体積 mL と、model.py での名前
SHARE = dict(run=.6, walk=.4)                                # 走ると歩くの重み（決めごと）
SEED, STRIDES = "21", 3                                      # 探索に使った左右差の乱数の種と、計算する周の数
KT = 1e6                                                     # 止まる摩擦の、ずれに対する硬さ Pa/m
NEED = dict(limit=.23, coarse=1.1, w=200.)                   # 肌と布の摩擦、粗い網目の補正（細かい網目は粗いものの約1.1倍）、超えた分 0.01 につき 2点（決めごと）
M.STICK = KT


def need_fric(s, b, move="run", n=2):
    """帯（前の下 22 mm と背中）が滑らずにいるのに要る摩擦。貼り付けて（摩擦 5）走らせ、最後の1周の 上へ引く力 ÷ 押す力 の最大。x0 から始め直す"""
    from scipy.spatial.transform import Rotation as Q
    g = s.garment; x0 = s.pos(); M.set_move(move); old = s.contact["fric"], s.bk[5], s.graphs; s.contact["fric"] = s.bk[5] = 5.; s.graphs = {}; s.count = 0; s.v.zero_(); s.hold(KT)
    T = 2 * M.STEP_T; e = int(round(T / M.FPS_STRIDE / s.dt)); tab = M.run_motion(s.dt, T * (n + 1)); s.set_pose(tab)
    if s.strap and M.GIRDLE_ON: s.set_girdle(M.girdle(s.dt, T * (n + 1)))
    s.set_arm(R.arm_contact(b, s, M.arm_table(s.dt, T * (n + 1))) if M.ARM_ON else None)
    y = x0[g.nb:g.nb + g.n, 1]; low = g.ij[:, 1] < g.ij[:, 1].min() + .5; front = y < y[low].mean() + .022; back = np.isin(np.asarray(s.back["idx"]), np.asarray(g.back["ids"])); best = 0.; s.run(e * M.FPS_STRIDE * (n - 1))
    for k in range(M.FPS_STRIDE):
        s.run(e); up = Q.from_quat(tab[1][(M.FPS_STRIDE * (n - 1) + k + 1) * e]).as_matrix()[:, 1]; v = np.concatenate([s.tan.numpy()[front], s.btan.numpy()[back]]); best = max(best, float((v[:, :3] @ up).sum() / v[:, 3].sum()))
    s.contact["fric"], s.bk[5], s.graphs = old; M.set_move("run"); return best


_root = multi.Root.__call__


def root_mean(s, fr):
    """付け根の皮膚の張力を、縁全体で平均した値（左右それぞれ、1周の最大、N/m）も出す"""
    o = _root(s, fr); h, k1, k2 = M.V["skin_h"] * 1e-3, M.V["skin_k1"] * 1e3, M.V["skin_k2"] * 1e3; q = [np.concatenate(c) for c in s.cells]; mean = np.zeros(2)
    for x in fr:
        f = np.einsum("eak,eqai->eqki", x[s.b.quad], s.dN); l = np.sqrt(np.linalg.eigvalsh(np.einsum("eqki,eqkj->eqij", f, f))[..., 1]).mean(1); T = h * (k1 * np.maximum(l - 1, 0) + (k2 - k1) * np.maximum(l - M.V["skin_slack"], 0))
        for a in (0, 1): mean[a] = max(mean[a], T[q[a]].mean())
    return dict(o, mean=np.round(mean, 3).tolist())


multi.Root.__call__ = root_mean


class SizeLab:
    def __init__(self, size, key=SEED, cond=("normal",), quick=True, moves=SHARE, strides=STRIDES):
        M.use_v2(SIZES[size]); old = multi.Lab.all_moves; self.w = dict(moves)

        def am(s, solver, keep=None):                        # 帯（いちばん下の段）が、立った時から上へずれた量 mm（1周の平均、胸郭に対する高さ）も残す
            s.strides = strides; k = {} if keep is None else keep; x0 = solver.pos().astype(np.float32); st0 = solver.stick.numpy() if solver.strap else None; o = old(s, solver, k); g = getattr(solver, "garment", None)
            if g is not None: q = g.nb + np.where(g.ij[:, 1] < g.ij[:, 1].min() + .5)[0]; s.rise = {m: round(float((k[m][0][:, q, 1].mean() - x0[q, 1].mean()) * 1e3), 2) for m in moves}
            if g is not None: solver.x.assign(x0); solver.stick.assign(st0); s.need = need_fric(solver, s.b) * (NEED["coarse"] if M.NX < 60 else 1.)
            return o
        multi.Lab.all_moves = am
        self.sc = multi.Scene(key, list(moves), cond, quick, SIZES[size]); self.std = None; self.std = self.run(F.standard())["raw"]

    def run(self, g):
        r = self.sc.test(g); raw = dict(body=float(np.sqrt((r["body"] ** 2 * E.AREA + r["back"] ** 2 * E.AREA_BACK) / (E.AREA + E.AREA_BACK))), side=r["side"], strap=r["strap"])
        for m in self.w:
            if not np.isfinite(np.array(r["w"][m], float)).all(): raise FloatingPointError(m)
        out = dict(raw=raw, strap=raw["strap"], hard=float(r["hard"]), frac=r["frac"], w=r["w"], load=r["load"])
        for k in ("body", "side"): out[k] = raw[k] / (self.std or raw)[k] * REF[k]
        a = {m: ratio_(r, self.sc, m) for m in self.w}; out["each"] = {m: [round(v, 4) for v in t] for m, t in a.items()}
        out["sway"] = float(100 * (1 - sum(self.w[m] * a[m][0] for m in a))); out["root"] = float(100 * (1 - sum(self.w[m] * a[m][1] for m in a))); out["rise"] = dict(self.sc.rise)
        # 付け根の負荷は、網目の細かさで最大 14 ポイント動くので、点に入れず記録だけにする
        out["need"] = float(self.sc.need); out["cut"] = out["sway"] - NEED["w"] * max(out["need"] - NEED["limit"], 0)
        return out


def ratio_(r, sc, m):
    return multi.ratio(np.array(r["w"][m]), sc.none[m]), (lambda k: float(.5 * k.mean() + .5 * k.max()))(np.array(r["load"][m]["mean"]) / np.array(sc.none_load[m]["mean"]))


def summary(r):
    """論文と docs/v2/data で使う項目"""
    return dict(score=score(r), tightness=tight(r), motion_reduction_pct=r["sway"], root_load_reduction_pct=r["root"], stiff_fabric_index=r["hard"], required_friction=r["need"])
