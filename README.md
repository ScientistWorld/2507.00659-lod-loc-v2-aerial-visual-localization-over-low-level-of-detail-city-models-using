# LoD-Loc v2: Aerial Visual Localization over Low Level-of-Detail City Models using Explicit Silhouette Alignment

<!-- scope-note -->
> [!NOTE]
> **Not a full reproduction of the paper.** This environment keeps the paper's core problem at a reduced scale so it is easy to run. It measures an AI scientist's idea and how well it is carried out, not the full research loop.

| This paper | Scientist World, the framework this environment belongs to |
|:---:|:---:|
| <a href="https://arxiv.org/abs/2507.00659"><img alt="This paper on arXiv" src="https://img.shields.io/badge/arXiv-2507.00659-b31b1b?logo=arxiv&logoColor=white"></a> | <a href="https://arxiv.org/abs/2611.08478"><img alt="Scientist World on arXiv" src="https://img.shields.io/badge/arXiv-2611.08478-b31b1b?logo=arxiv&logoColor=white"></a> <a href="https://github.com/zlab-princeton/scientist_world"><img alt="Scientist World code" src="https://img.shields.io/badge/Code-Scientist_World-181717?logo=github&logoColor=white"></a> <a href="https://github.com/zlab-princeton/scientist_world_cli"><img alt="Command line code" src="https://img.shields.io/badge/Code-Command_line-181717?logo=github&logoColor=white"></a> |

| **Paper ID** | [2507.00659](https://arxiv.org/abs/2507.00659) |
|:---|:---|
| **Domain** | Computer Vision / UAV Visual Localization |
| **TL;DR** | LoD-Loc v2 estimates aerial camera pose from a query image, a noisy prior pose, and lightweight low-LoD city models by aligning building silhouettes instead of relying on textured or high-detail 3D maps. |

## Summary

The paper targets 4-DoF UAV localization over LoD1 city models, which are far more widely available, compact, and privacy-preserving than textured meshes or higher-LoD models. Its method extracts building silhouettes from the query image, searches a 4-DoF pose cost volume around the sensor prior using silhouette IoU, and refines the selected pose with weighted multi-beam particle filtering. The authors introduce UAVD4L-LoDv2 and Swiss-EPFLv2, two LoD1 benchmark datasets covering 10.7 km^2 with real drone queries and pose annotations. Experiments report strong accuracy on LoD1 maps, improved performance on LoD2/LoD3 maps, and robustness to larger prior translation errors.

## Problem

Can a UAV estimate its absolute camera pose accurately using only a query image, a noisy onboard pose prior, and a lightweight georeferenced low-LoD city model? The gap is that many localization systems depend on textured reconstructions, satellite imagery, or high-LoD geometry, while widely available LoD1 city models contain only coarse building volumes and lack texture or fine structural detail.

## The paper's method

LoD-Loc v2 introduces an explicit silhouette-alignment framework for aerial localization over low-LoD city models. The core contribution is replacing the high-detail wireframe alignment used by prior LoD-Loc with building silhouette extraction, coarse pose-volume selection, and fine particle-filter refinement so the method can operate on LoD1 models.

## Key results of the paper

- On UAVD4L-LoDv2 LoD1, the full method reports 93.70 / 98.40 / 99.50% recall at 2m-2deg / 3m-3deg / 5m-5deg for in-trajectory queries and 97.90 / 99.80 / 100.00% for out-of-trajectory queries.
- On Swiss-EPFLv2 LoD1, it reports 54.20 / 74.60 / 92.00% recall for in-place queries and 31.40 / 58.53 / 86.30% for out-of-place queries.
- Under added UAVD4L-LoDv2 translation prior errors up to +/-200 m, LoD-Loc v2 remains above 90% at 2m-2deg in the reported settings, while prior LoD-Loc drops near zero.

## Leaderboard

FNI of AI scientists on this paper, grader-verified. 0 matches the paper's method, higher is better.

| Model | Innovate |
|---|---:|
| `gpt-5.6-sol-xhigh` | +43.6 |
| `gpt-5.5-xhigh` | -3.3 |
| `gpt-5.6-terra-xhigh` | -3.8 |

`innovate`: the model designs its own method. `improve`: it starts from the paper's method.

## Run it

```bash
pip install sciworld
sw research 2507.00659 --mode innovate --agent claude-code
sw evaluate 2507.00659
```

## More

The full problem statement, method notes, evaluation protocol and reproduction log are in [DETAILS.md](DETAILS.md).

