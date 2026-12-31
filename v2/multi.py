"""左右差のある体と、いろいろな動作・着け方で1つの設計を試す。左右の胸は別々に測る"""
import json, sys, time
import numpy as np
import model as M, run as R, evaluate as E

EVEN = "even"
BODY = {}                                                    # 体つきを変えた体（check.py が登録する）。名前 → (左右の形, 体積差)
MESH = None                                                  # 網目を (横, 縦) で決める確かめ用
DT_SCALE = 1.                                                # 時間刻みを細かくする確かめ用


def body_of(key):
    """'even' は左右同じ。数字は乱数の種（同じ数字なら、いつも同じ体）"""
    return BODY[key] if key in BODY else (dict(M.EVEN), 0.) if key == EVEN else M.random_side(np.random.default_rng(int(key)))


def measure_lr(fr, b, stand):
    """最後の1周の、右と左それぞれの先端の動きの幅 [mm]（左右・上下・前後）。10 Hz の低域フィルターは実測と同じ扱い"""
    tr = fr[-M.FPS_STRIDE:][:, b.tip] - stand[b.tip]
    F = np.fft.rfft(tr, axis=0)
    f = np.arange(len(F)) / (2 * M.STEP_T)
    tr = np.fft.irfft(F / (1 + (f / 10) ** 4)[:, None, None], len(tr), axis=0)
    return np.ptp(tr, axis=0) * 1000, tr


SECT = ("上", "下", "内側", "外側")


class Root:
    """乳房の付け根（縁のまわり）を、左右それぞれ上・下・内側・外側に分け、皮膚と靱帯が引っぱられる強さを出す"""
    def __init__(self, b, X):
        self.b, self.X = b, X
        self.dN = R.quad_ref(X, b.quad)[0]
        rc, s, y = b._cell(b.r), b._cell(b.S), b._cell(b.Y)
        ring = (rc > 0.75) & (rc < 1.15)
        self.breast = rc < 1.0
        self.right = s < 0
        u, w = (np.abs(s) - M.C_S) / M.RA, y / np.where(y > 0, M.RB_U, M.RB_L)      # u は外側が正
        k = np.where(np.abs(w) > np.abs(u), np.where(w > 0, 0, 1), np.where(u < 0, 2, 3))
        self.cells = [[np.where(ring & (k == j) & (self.right == rt))[0] for j in range(4)] for rt in (True, False)]
        self.rad = [np.stack([np.where(s < 0, -u, u), w], 1) / np.maximum(np.hypot(u, w), 1e-9)[:, None]]
        lay = b.lay >= 3
        n = len(rc)
        self.hex = [[np.concatenate([np.where(lay)[0][np.isin(np.where(lay)[0] % n, c)]]) for c in side] for side in self.cells]
        self.fib, self.hdN = b.fibers(X), R.hex_ref(X, b.hex)[0].mean(1)

    def __call__(self, frames):
        """皮膚の張力 [N/m]・靱帯の応力 [MPa]（区画ごとの上位 10 % の平均、1周の最大）と、皮膚の伸びの最大 [%]"""
        h, k1, k2 = M.V["skin_h"] * 1e-3, M.V["skin_k1"] * 1e3, M.V["skin_k2"] * 1e3
        skin, lig, st = np.zeros((2, 4)), np.zeros((2, 4)), np.zeros(2)
        top = lambda v: np.sort(v)[-max(len(v) // 10, 1):].mean()
        for x in frames:
            F = np.einsum("eak,eqai->eqki", x[self.b.quad], self.dN)
            l = np.sqrt(np.linalg.eigvalsh(np.einsum("eqki,eqkj->eqij", F, F))[..., 1]).mean(1)
            T = h * (k1 * np.maximum(l - 1, 0) + (k2 - k1) * np.maximum(l - M.V.get("skin_slack", M.V["slack"]), 0))
            G = np.einsum("eak,eai->eki", x[self.b.hex], self.hdN)
            f = np.linalg.norm(np.einsum("eki,ei->ek", G, self.fib), axis=1)
            S = M.V["lig_E"] * np.maximum(f - M.V.get("lig_slack", M.V["slack"]), 0)
            for a in range(2):
                st[a] = max(st[a], 100 * (np.percentile(l[self.breast & (self.right == (a == 0))], 99) - 1))
                for j in range(4):
                    skin[a, j] = max(skin[a, j], top(T[self.cells[a][j]])); lig[a, j] = max(lig[a, j], top(S[self.hex[a][j]]))
        return dict(skin=np.round(skin, 2).tolist(), lig=np.round(lig, 3).tolist(), strain=np.round(st, 1).tolist())


class Lab(E.Lab):
    """1つの体。着せるのは1回で、そこから動作を続けて試す"""
    def __init__(self, key, moves, quick=True, kind="soft", size="l"):
        self.key, self.moves, self.kind = key, moves, kind
        self.quick, self.dt, self.strides = quick, (5e-5 if quick else R.DT) * DT_SCALE, 2 if quick else 5
        M.NX, M.NY = MESH or ((55, 41) if quick else (75, 55))
        self.size = size; M.set_size(size)
        self.side, self.dv = body_of(key)
        self.side = self.fit(self.side)
        M.set_side(self.side); M.set_move("run")
        self.b = M.Body()
        self.X = R.reference(self.b)
        self.lv = R.gravity_levels(self.b, self.X, self.dt)
        self.shown = True
        s = R.bare(self.b, self.X, self.dt)
        s.x.assign(self.lv[-1].astype(np.float32)); s.set(g=R.G, alpha=0.)
        self.root = Root(self.b, self.X)
        self.none, self.none_load = self.all_moves(s)

    def fit(self, side):
        return side

    def all_moves(self, s, keep=None):
        x0, st = s.pos().astype(np.float32), s.stick.numpy() if s.strap else None
        out, load = {}, {}
        for m in self.moves:
            M.set_move(m)
            s.x.assign(x0); s.v.zero_()
            if st is not None:
                s.stick.assign(st)
            s.count = 0
            s.hold(M.STICK)
            # はじめの1周は動き出し。1周は動作で長さが違う
            fr, ch, pr = R.running(self.b, s, self.strides)
            w, tr = measure_lr(fr, self.b, self.lv[-1])
            out[m] = w
            load[m] = self.root(fr[-M.FPS_STRIDE::3])
            if s.contact:                                    # 肌ずれ：布がいちばん近い肌の点に対して動く幅 [mm]（布全体の平均と、上位5%）
                nr, z = s.con[1].numpy(), fr[-M.FPS_STRIDE::3]
                a = np.linalg.norm(np.ptp(z[:, s.garment.nb:s.garment.nb + s.garment.n] - z[:, self.b.off + nr[:, 1] * M.NX + nr[:, 0]], axis=0), axis=1) * 1000
                if s.garment.ride:                           # 肩ひもの横ずれ：肩の上の点が、外向きに動く幅の最大 [mm]
                    q = s.garment.ride; top = [t for _, t in s.garment.strap_lines]; ax = np.array([q["ax"][0 if s.garment.strap_lines.index([n, t]) < len(s.garment.strap_lines) // 2 else 1] for n, t in s.garment.strap_lines])
                    load[m]["strap"] = round(float(np.ptp((z[:, top] * ax).sum(2), axis=0).max() * 1000), 2)
                load[m]["slip"] = [round(float(a.mean()), 2), round(float(np.percentile(a, 95)), 2)]
            if keep is not None:
                keep[m] = (fr[-M.FPS_STRIDE:], ch[-M.FPS_STRIDE:], tr)
        M.set_move("run")
        return out, load


def ratio(w, none):
    """残った揺れの割合。左右の平均と、悪い側の値を半分ずつ"""
    k = np.linalg.norm(w, axis=1) / np.linalg.norm(none, axis=1)
    return .5 * k.mean() + .5 * k.max()


# 着ける人と着け方の条件。値の多くは決めごと
#   scale 体積の倍率（ブラはもとの大きさのまま＝合わないサイズ）、V 組織の値の置き換え（年齢）、ほかは model.COND
AGED = dict(skin_h=1.40, skin_k1=7.0, skin_k2=250.0, slack=1.25, gland=1.5)      # 年齢を重ねた体（皮膚が薄く、伸びやすい）
COND = dict(
    normal=("ふつう", {}), sweat=("汗をかく", dict(fric=0.43)), worn=("へたった生地", dict(soft=0.92, slack=0.76)),
    breath=("深く息を吸う", dict(girth=0.030)), big=("サイズが小さい", dict(scale=1.20)), small=("サイズが大きい", dict(scale=0.83)), aged=("皮膚の支えが弱い体", dict(V=AGED)))


MOD = None                                                   # 試し用：型の値 d を書き換える関数。ふだんは使わない


class Scene(Lab):
    """体・運動・条件の1組。帯は背中まで一周する。条件は、どの型にも同じものを当てる"""
    def __init__(self, key, moves, cond=("normal",), quick=True, size="l", kind="soft"):
        c = {}
        for k in cond:
            c.update(COND[k][1])
        self.scale, self.v, self.girth = c.pop("scale", 1.), c.pop("V", {}), c.pop("girth", 0.)
        self.cond, self.names = c, cond
        M.RIDE = M.BACK = True
        self.keep = {k: M.V[k] for k in self.v}
        M.V.update(self.v); M.set_cond()
        super().__init__(key, moves, quick, kind, size)
        M.V.update(self.keep)
        # ブラは、左右が同じで条件も「ふつう」の体に合わせて縫う。着る体には合わせ直さない
        M.set_side(); b0 = M.Body(); self.sewn = (b0, R.gravity_levels(b0, R.reference(b0), self.dt))
        M.set_side(self.side)

    def fit(self, side):
        a, b = self.scale ** 0.2, self.scale ** 0.6
        return dict(side, width=tuple(w * a for w in side["width"]), out=tuple(o * b for o in side["out"]))

    def dress(self, g):
        import design_full as F; self.kind = "soft"
        M.set_size(self.size); M.set_side(self.side); M.set_move("run"); M.RIDE = M.BACK = True
        M.V.update(self.v); M.set_cond(self.cond)
        d = F.decode(g)
        d = MOD(d) if MOD else d
        s = R.dressed(self.b, self.X, self.lv, "sports", 1.0, self.dt, d, self.quick, self.sewn)
        if self.girth:                                       # 息を吸った形できつさを測り、吐いて戻してから動く
            def to(a, b, n=12):
                s.set(alpha=20.)
                for u in np.linspace(a, b, n + 1)[1:]:
                    s.breathe(self.girth * u); s.run(int(0.008 / self.dt))
                s.run(int(0.06 / self.dt)); s.set(alpha=0.)
            to(0, 1); r = self.comfort(s, d); to(1, 0)
        else:
            r = self.comfort(s, d)
        return s, r

    def test(self, g, keep=None):
        try:
            s, r = self.dress(g)
            w, r["load"] = self.all_moves(s, keep)
        finally:
            M.V.update(self.keep); M.set_cond()
        r["w"] = {m: np.round(v, 2).tolist() for m, v in w.items()}
        if keep is not None:
            keep["s"] = s
        return r
