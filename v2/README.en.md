# evolved-bra V2 program

[日本語](README.md) | English

This is the program used for the evolved-bra V2 search and checks. The results and paper are in [docs/v2](../docs/v2/README.en.md). It runs separately from the evolved-bra V1 program at the top level of the repository.

Code comments and program output are in Japanese.

## Setup

The requirements are the same as for evolved-bra V1: an NVIDIA GPU and Python 3.10. Install once from the top level of the repository.

```
python -m venv .venv
.venv\Scripts\activate          (on Linux: source .venv/bin/activate)
pip install -r requirements.txt
cd v2
```

This has only been tested on Windows 11 with an RTX 4070 SUPER. If Japanese output is garbled, add `python -X utf8`.

## Try it first

Without a GPU, you can check in a few seconds that the search log is reproduced.

```
python test_search.py
```

With a GPU, you can fit three designs to the 200 mL body and see the results next to the published values. This took about 13 minutes on the author's machine with three other runs going at the same time.

```
python check.py transfer 200
```

## Recompute the values in the paper

```
python check.py CASE SIZE
```

`SIZE` is the volume per breast in mL: `200`, `310`, `515`, `728`, `850` or `1200`. Results are also saved to `runs/check_CASE_SIZE.json`.

| Case | What it does | Paper |
|---|---|---|
| `transfer` | Fits the shared design #96, the design found for that size, and evolved-bra V1 #306 | Table 3, Figure 4 |
| `transfer --all --strap-bug` | Fits all six designs | Figure 3 |
| `uniform` | Compares with a uniform fabric (1.68 MPa) of the same shape and tightness | Figure 6 |
| `asymmetry_1`, `asymmetry_2`, `asymmetry_3` | Bodies with different left-right differences | Figure 5 |
| `flat`, `projecting`, `soft`, `firm`, `ptotic`, `large_asymmetry` | Bodies with different shape or tissue | Figure 5 |
| `sweat_and_wear`, `deep_breath`, `bra_too_small`, `bra_too_large` | Sweat and worn fabric, deep breath, wrong bra size | Figure 7 |
| `fine_mesh` | Finer mesh | Figure 7 |

An error in the strap calculation was found partway through the study. By default the program uses the corrected calculation. Adding `--strap-bug` gives the calculation before the correction. Use them as follows.

| Published values | How to compute them |
|---|---|
| `docs/v2/data/strap_corrected.json` (`transfer` only) | As is |
| `docs/v2/data/checks.json` (all cases) | Add `--strap-bug` |
| `docs/v2/data/search_*.jsonl` (search logs) | Use `lab.py` with `model.STRAP_WEB = 0` |

Before publishing, only these files were copied to a separate location, run, and compared with the published values.

| Run | Design | Published score | This program |
|---|---|---|---|
| `transfer 200` | Design for that size | 52.74 | 52.78 |
| `transfer 200` | #96 | 53.41 | 53.45 |
| `transfer 200` | evolved-bra V1 #306 | 49.24 | 49.27 |
| `transfer 1200` (3 runs) | #96 | 43.61 | 43.52 to 43.72 |
| `transfer 1200` (3 runs) | evolved-bra V1 #306 | 33.54 | 33.00 to 34.37 |
| `uniform 200 --strap-bug` | Design for that size | 52.03 | 52.00 |
| `uniform 200 --strap-bug` | Uniform fabric | 45.31 | 45.35 |

Repeating the same run gives slightly different values, probably because the GPU adds forces in a different order each time. The range is wide for #306 on the 1,200 mL body because its required friction exceeds 0.23, where a change of 0.01 is worth 2 points. The program before this cleanup also varied from 33.1 to 33.5 points on the same run. Root load can also change by about 1 percentage point between runs. The other cases and sizes have not been recomputed with the cleaned-up program.

Values may differ slightly with a different GPU or driver.

## Run your own search

```
python search.py 728
```

This first computes the same 24 designs as the published log, then 12 designs per generation for 10 generations. That makes 144 designs. On the author's machine, with other runs going at the same time, each design took about 1 to 3 minutes and a full search about 2.5 to 6 hours. Results are appended to `runs/search_728.jsonl` one design at a time, so if you stop partway, the same command resumes from there. The second number sets how many generations to run, counting the first 24 designs as one.

```
python search.py 728 20
```

The published searches were run before the strap correction. Scores are now slightly different, so a search from the start will not necessarily arrive at the same design.

## Scoring

Score = S − 15T − 30H − 200 max(μ − 0.23, 0)

| Symbol | Meaning | Where it is computed |
|---|---|---|
| S | Motion reduction (%, relative to no bra), 60% running and 40% walking | `SHARE` in `lab.py` |
| T | Tightness, about 1 for the standard bra on the same body | `tight` in `score.py` |
| H | Stiff-fabric index (0 to 1) | `comfort` in `evaluate.py` |
| μ | Friction needed to keep the under-band from slipping | `need_fric` in `lab.py` |

The weights 15, 30 and 200 and the running-walking split are the author's choice. Root load depends strongly on mesh size, so it is recorded but not scored.

## Differences from the evolved-bra V1 program

| | evolved-bra V1 | evolved-bra V2 |
|---|---|---|
| Bra type | Sports bra and regular bra | Sports bra only |
| Design parameters | 53 values (sports bra) | Same |
| Bodies | Scored on a mix of three bodies | Separate searches on six bodies, 200 to 1,200 mL per breast |
| Trunk motion | Partly assumed | Measured running and walking |
| Arms | Contact with the breast not included | Upper arms touch the breast and bra |
| Band slip | Not scored | Friction needed to prevent slipping is scored |
| Root load | Scored | Recorded only |
| Viewer | Yes | No |

The two scores are computed differently and cannot be compared directly. Design #306 of evolved-bra V1 was measured again with the evolved-bra V2 program for the comparison.

## Files

| File | Contents |
|---|---|
| `search.py` | Search: evolutionary computation and Gaussian processes |
| `check.py` | Checks |
| `lab.py` | Scoring on one body |
| `score.py` | Formulas for tightness and score |
| `design_full.py`, `design_soft.py` | Conversion between the 53 values and a bra pattern |
| `model.py`, `materials.py` | Construction of the body, motion, arms and bra; material values and their sources |
| `run.py`, `multi.py`, `evaluate.py` | Fitting and moving, asymmetry and wearing conditions, measuring |
| `solver.py` | Finite element solver on the GPU |
| `test_search.py` | Test that the search is reproduced |
| `data/motion/run.json`, `walk.json` | Trunk and arm motion for running and walking (one person, averaged over cycles) |
| `data/motion/arm_*.json` | Upper-arm direction for each body size, opened so that the arm does not enter the trunk or breast |
| `runs/`, `cache/` | Results and caches created when you run the program |

The back shape is read from `../data/back.json` and the published values from `../docs/v2/data/`. The `v2` folder does not work by itself, so use the whole repository.

## Try a different design

To measure a single design:

```python
from lab import SizeLab, summary
from search import published

g = next(e for e in published("1200") if e["id"] == 96)["g"]     # The shared design: 53 values from 0 to 1
print(summary(SizeLab("515").run(g)))
```

| What to change | Where |
|---|---|
| How strongly to penalize tightness and stiff fabric | `WEIGHT` in `score.py` |
| Running-walking split | `SHARE` in `lab.py` |
| How strongly to penalize band slip | `NEED` in `lab.py` |
| Ranges of the design values, fabrics | `REST` and `CLOTHS` in `design_soft.py`, `BACK` in `design_full.py` |
| Body sizes | `V2_SIZES` in `model.py` |
| Tissue values | `materials.py`, and `V2_V` and `V2_ANAT` in `model.py` |

`g` holds 30 values for the stiffness map (6 from center to side, 5 from bottom to top), 12 for the stiff direction of the fabric, 8 for dimensions and fabrics, and 3 for the back.

## Limitations

These are all simulation results and have not been tested on people. See the [paper](../docs/v2/evolved-bra-v2.en.pdf) for details.

- evolved-bra V1 reduces the load at the root of the breast more.
- The bodies are deformed from a fixed shape and do not represent any particular person.
- The motion is an average from one person's measurements.

## License

The program is under the [MIT License](../LICENSE). The motion in `data/motion/` is adapted from the [running data set](https://doi.org/10.15125/BATH-01341) by Carter, Chen, Cazzola, Trewartha and Preatoni (2024), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). One person's data were averaged over cycles, made left-right symmetric, and the upper-arm direction was adjusted for each body size. Please credit this source when you use it.
