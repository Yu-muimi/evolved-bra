![Bodies of different sizes wearing evolved-bra V2 designs](images/evolved-bra-v2.png)

# evolved-bra V2

[日本語](README.md) | English

This study improves the evolved-bra V1 sports-bra design on six bodies of 200 to 1,200 mL per breast.

**Paper: [English (PDF)](evolved-bra-v2.en.pdf), [Japanese (PDF)](evolved-bra-v2.ja.pdf)** (not peer reviewed)

## Findings

- One design (#96), found on the 1,200 mL body, scored 3.5 to 10.7 points higher than evolved-bra V1 on all 21 bodies tested, which differed in size, asymmetry and build.
- Separate designs for each size showed no advantage.
- The gain in motion reduction was small, 0.7 to 2.5 percentage points. Most of the score difference came from using less stiff fabric and, on the largest body, from less band slip.
- Compared with a uniform version at the same tightness, with the cups, straps, band and back all in 1.68 MPa fabric, the stiff-fabric index was 40–54% as large. Most of this difference comes from softer fabric in the straps, band and back, not from the stiffness layout of the cups. Motion was not reduced more.
- **Weakness: evolved-bra V1 reduced the load at the root of the breast more on all 21 bodies. At 850 and 1,200 mL, the new design raised that load above wearing no bra, by 3.2% and 8.8%.**

**All figures are simulation results, not measurements on people.**

![Scores for each pair of search body and wearing body](images/evolved-bra-v2-transfer.en.png)

![Comparison by size](images/evolved-bra-v2-sizes.en.png)

## Data

| File | Contents |
|---|---|
| `data/checks.json` | All check values: transfer between sizes, other bodies, uniform fabric, five conditions |
| `data/strap_corrected.json` | Values after a strap error was corrected. Tables 3 and 4 and Figure 4 of the paper use these |
| `data/search_{size}.jsonl` | Full search logs, one design per line. The two designs that diverged are marked `fail` |
| `images/` | Figures from the paper, in Japanese and English |

`checks.json` and the search logs are from before the strap correction. The correction changed scores by at most 0.56 points and did not change the conclusions.

| Field | Meaning |
|---|---|
| `score` | S − 15T − 30H − 200 max(μ − 0.23, 0) |
| `motion_reduction_pct` | Motion reduction S (%, relative to no bra) |
| `tightness` | Tightness T (about 1 for the standard bra) |
| `stiff_fabric_index` | Stiff-fabric index H (0 to 1) |
| `required_friction` | Friction μ needed to keep the band from slipping |
| `root_load_reduction_pct` | Root-load reduction (%). Not part of the score |
| `band_rise_mm` | Upward shift of the under-band (mm) |

In the search logs, `g` holds the 53 values that describe a design, `gen` the generation, `par` the parent IDs, `how` the way the design was made, and `r` the computed values.

The program is in [`v2/`](../../v2/README.en.md), along with instructions for recomputing these values. The program at the top level of the repository is evolved-bra V1.

## Data sources and license

The text, figures and values here are under the [MIT License](../../LICENSE).

Trunk and arm motion came from the [running data set](https://doi.org/10.15125/BATH-01341) by Carter, Chen, Cazzola, Trewartha and Preatoni (2024), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). One person's data were averaged over cycles. The averaged motion is in `v2/data/motion/`. The original data are not included.
