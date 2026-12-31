# 使っているもの

| もの | ライセンス | 使っている所 |
|---|---|---|
| [three.js](https://github.com/mrdoob/three.js) r170 | MIT | `web/three.module.min.js`、`web/OrbitControls.js` |
| [MakeHuman](https://github.com/makehumancommunity/makehuman) の人体モデル | CC0 | `web/data/body.json`（まわりの体の線）と `data/back.json`（背中の面）は、標準体型の人体モデルを変形して作った。`docs/v2/` の画像の体も同じ |
| [NVIDIA Warp](https://github.com/NVIDIA/warp) | Apache-2.0 | GPU の計算（同梱していない。pip で入れる） |
| [NumPy](https://github.com/numpy/numpy)、[SciPy](https://github.com/scipy/scipy) | BSD-3-Clause | 同上 |
| [走行の計測データ](https://doi.org/10.15125/BATH-01341)（Carter, Chen, Cazzola, Trewartha, Preatoni 2024） | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | `v2/data/motion/` と、それを使った `docs/v2/` の結果。1人分の胴と腕の動きを周期で平均し、左右をそろえ、上腕の向きを体の大きさごとに直した（元のデータは同梱していない） |

## three.js

Copyright © 2010-2024 three.js authors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in
all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
THE SOFTWARE.
