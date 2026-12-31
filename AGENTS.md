# AGENTS.md

AI エージェントがこのリポジトリで作業するときの案内です。人向けの説明は [README.md](README.md)。

## 何のプログラムか

胸の揺れを有限要素法（GPU、NVIDIA Warp）で計算し、揺れ・付け根の負荷・きつさ・硬い生地の量で採点しながら、ブラの型を進化計算で探す。

プログラムは2つあり、互いに import しない。

| 場所 | 中身 |
|---|---|
| いちばん上の階層 | evolved-bra V1（スポーツブラと普通のブラ） |
| `v2/` | evolved-bra V2（スポーツブラ、6つの大きさの体）。説明は [v2/README.md](v2/README.md) |

`solver.py`・`model.py`・`multi.py` など同じ名前のファイルが両方にあるが、中身は違う。片方の直しをもう片方へ写さない。両方のフォルダーを同時に `sys.path` へ入れない。報告では「evolved-bra V1」「evolved-bra V2」と書き分ける。

# evolved-bra V1（いちばん上の階層）

## 命令

```
pip install -r requirements.txt
python test_evolve.py                 # GPU 不要、数秒。探索が記録と同じ案を提案するか
python test_fem.py                    # 計算の正しさ
python test_back.py                   # 背中の帯・着け方の条件
python export.py                      # 結果の表と立体。約20分
python export.py --only sports_evolved --moves run      # 1つだけ
python validate.py sports hold        # 学習に使っていない場面
python evolve.py sports               # 学習。続きから再開できる
python serve.py --no-open             # http://localhost:9655
```

変更したら、少なくとも上の3つの試験を通す。Windows で日本語の出力が崩れるときは `python -X utf8` を使う。

## 流れ

`design_*.py`（0〜1 の数の並び → 型）→ `model.py`（体・動き・布の網目）→ `run.py`（着せて動かす）→ `solver.py`（GPU の計算）→ `evaluate.py`・`multi.py`（測る）→ `score.py`（点）→ `evolve.py`（次の案）

- スポブラの型は `design_full.py`（53個）で、`design_soft.py` と `design.py` を土台にする。普通のブラの型は `design_bra_full.py`（34個）で、`design_bra.py` を土台にする。
- `multi.Scene.dress` は、型の値の数（53 か 34）で種類を見分ける。数を変えるときはここも見る。
- 材料と動きの値は `materials.py`。変えたら `python param_list.py` で `docs/PARAMETERS.md` を作り直す。

## 気をつけること

- **`logs/` は公開した結果の記録。書き換えない。** 新しい学習は `runs/` に入る。
- `data/back.json` は計算が読む背中の形。変えると全部の結果が変わる。
- `model.py` の設定（`NX`・`V`・`COND`・`MOVE` など）はモジュールの変数で、`set_size`・`set_side`・`set_move`・`set_cond` で切り替える。1つの処理の中で体を2つ使うときは、着せる前に必ず切り替え直す（`multi.Scene` がしている）。
- GPU の計算は1つずつ動かす。同時に動かしても速くならない。
- 型によっては計算が発散して `FloatingPointError` になる。学習では失敗として記録し、使わない。
- 揺れを減らすだけなら、きつく締めればよい。結果を比べるときは、揺れと一緒に、きつさと肩の圧力も必ず書く。
- 実測に合わせるためだけに `materials.py` の値を変えない。変えるときは出どころを書き、文献にないものは「仮定」と書く。
- 長さは m、x＝左右（左が正）、y＝上、z＝前。画面に出すときは mm と kPa。

# evolved-bra V2（`v2/`）

## 命令

`v2` に移ってから動かす。

```
cd v2
python test_search.py                       # GPU 不要、数秒。12 / 12 合格になるか
python check.py transfer 200                # 表3の値。公開した値と並べて出る
python check.py flat 728 --strap-bug        # ほかの場面。checks.json と比べるときは --strap-bug を付ける
python search.py 728                        # 探索。続きから再開できる
```

変更したら `test_search.py` を通し、計算に関わる所を変えたときは `check.py transfer 200` の値が公開した値と合うかも見る。

## 流れ

`design_full.py`・`design_soft.py`（53個の値 → 型）→ `model.py`（体・動き・腕・布の網目）→ `run.py`（着せて動かす）→ `solver.py`（GPU の計算）→ `multi.py`・`evaluate.py`（測る）→ `lab.py`（1つの体での採点）→ `score.py`（点）→ `search.py`（次の案）・`check.py`（答え合わせ）

## 気をつけること

- **`../docs/v2/data/` は公開した結果の記録。書き換えない。** 新しい計算は `v2/runs/` に入る。
- `model.STRAP_WEB` は肩ひもの計算の切り替え。100 が直した後、0 が直す前。探索の記録と `checks.json` は 0、`strap_corrected.json` は 100 の値なので、混ぜて比べない。
- `lab.SizeLab` は `model`・`multi` のモジュールの変数を書き換える。**1つの処理で作るのは1つだけ**にし、別の体は別の処理で計算する。
- 使うのは `model.use_v2` の設定だけ。`V`・`ANAT`・`SIZES` の初めの値は evolved-bra V1 のもので、`use_v2` が上書きする。
- 点の式が evolved-bra V1 と違う。evolved-bra V1 の `logs/` の点と、evolved-bra V2 の点をそのまま比べない。
- 付け根の負担は網目の細かさで大きく動く。点には入れず、evolved-bra V1 のほうが小さいことを隠さずに書く。
- `data/motion/` は CC BY 4.0 の計測データを加工したもの。出どころの表記を消さない。
- 発散した設計は `fail` として記録し、使わない。
