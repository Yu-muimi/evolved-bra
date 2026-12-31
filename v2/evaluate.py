"""1つの型を着せて走らせ、揺れ・きつさ・硬い生地の量を測る"""
import numpy as np
import design_soft

CLOTH = 0.1195                               # 今のスポブラに近い型の生地の量 [m2]
CLOTH_ALL, AREA_BACK = 0.188, 0.058           # 背中まで一周する普通のスポブラの、生地の量と背中に当たる面積 [m2]
AREA = 0.0772                                # 同じく、体を覆う面積 [m2]


class Lab:
    def comfort(self, s, d):
        """きつさ [kPa]：体を押す圧力（強く当たる所ほど重く数える2乗平均）、脇の帯、肩"""
        gm, x = s.garment, s.pos()
        p, a = s.press.numpy() / 1000, s.area_c
        ij, par = s.spr[0].numpy(), s.spr[1].numpy()
        f = np.maximum(par[:, 0] * (np.linalg.norm(x[ij[:, 0]] - x[ij[:, 1]], axis=1) - par[:, 1]), 0)
        ns = len(gm.strap_lines)
        strap = f[:ns].sum() / 2 / (gm.strap_w * 0.05) / 1000
        if not hasattr(self, "shown"):
            self.shown = True
            print(f"（生地の量 {(np.asarray(s.area_e[-len(gm.quad):]) * np.where(gm.part == 2, 2, 1)).sum() + 2 * gm.strap_w * 0.42:.4f} m2、覆う面積 {a.sum():.4f} m2）", flush=True)
        ends = gm.ends[0]
        tall = np.ptp(x[gm.nb + ends, 1])
        side = f[ns:][par[ns:, 3] == 1].sum() / 2 / tall / 0.13 / 1000        # 張力÷体の丸みの半径 13 cm
        if gm.back:                               # 背中まで一周する帯：脇の升の張力から
            B = gm.back; I, P = B["ids"], B["pos"]; ln = lambda Z: (np.linalg.norm(Z[:-1, 1] - Z[:-1, 0], axis=1) + np.linalg.norm(Z[1:, 1] - Z[1:, 0], axis=1)) / 2
            row = np.arange(len(I) - 1) * (I.shape[1] - 1)
            T = B["mat"][row, 0] * np.maximum(ln(x[I]) / (ln(P) * B["pre"][row, 0]) - 1, 0)
            side = (T * np.linalg.norm(np.diff(x[I[:, 0]], axis=0), axis=1)).sum() / tall / 0.13 / 1000
        ae = np.asarray(s.area_e[-len(gm.quad):])
        # 生地の量：本体（下の帯は2枚重ね）に、左右の肩ひも（前後あわせて約 42 cm ずつ）を足す
        if self.kind == "soft":                   # 硬さに比例した減点。先端のまわり 25 mm は2倍、脇の上の縁は1.5倍（肌に障りやすい所。倍率は決めごと）
            C, ply = design_soft.COST, np.where(gm.part == 2, 2, 1)
            q = x[gm.nb + gm.quad].mean(1)
            near = np.min([np.linalg.norm(q - x[t], axis=1) for t in self.b.tip], axis=0)
            rows = np.arange(len(gm.quad)).reshape(22, -1)
            w = np.where(near < 0.025, 2.0, 1.0)
            w[rows[15:, :6].ravel()] = w[rows[15:, -6:].ravel()] = 1.5
            amount = np.bincount(gm.fabric, ae * ply, 6)
            use = float((ae * ply * w * C[gm.fabric]).sum() + 2 * gm.strap_w * 0.42 * C[d["strap"]]) / CLOTH
            amount[d["strap"]] += 2 * gm.strap_w * 0.42
            if gm.back:                           # 背中の布も数える。下の3段は2枚重ねの帯
                B = gm.back; fb = np.repeat(np.where(np.arange(22) < 3, d["band"], d.get("back", gm.fabric.reshape(22, -1)[:, 0])), B["ids"].shape[1] - 1)
                ab = np.asarray(s.area_e[-len(gm.quad) - len(fb):-len(gm.quad)]) * np.repeat(np.where(np.arange(22) < 3, 2, 1), B["ids"].shape[1] - 1)
                amount += np.bincount(fb, ab, 6); use = (use * CLOTH + float((ab * C[fb]).sum())) / CLOTH_ALL
                pb, aw = s.bpress.numpy() / 1000, np.asarray(s.back["area"]); nb = len(B["idx"])
                pb, aw = pb[:nb], aw[:nb]
                return dict(body=float(np.sqrt((p ** 2 * a).sum() / AREA)), back=float(np.sqrt((pb ** 2 * aw).sum() / AREA_BACK)), side=float(side), strap=float(strap), hard=use, frac=[float(v) / CLOTH_ALL for v in amount], cloth=float(amount.sum()), aback=float(aw.sum()))
            return dict(body=float(np.sqrt((p ** 2 * a).sum() / AREA)), side=float(side), strap=float(strap), hard=use, frac=[float(v) / CLOTH for v in amount])
