# Overview

- **Paper ID:** 2507.00659
- **Title:** LoD-Loc v2: Aerial Visual Localization over Low Level-of-Detail City Models using Explicit Silhouette Alignment
- **Domain:** Computer Vision / UAV Visual Localization
- **TL;DR:** LoD-Loc v2 estimates aerial camera pose from a query image, a noisy prior pose, and lightweight low-LoD city models by aligning building silhouettes instead of relying on textured or high-detail 3D maps.

## Short Summary

The paper targets 4-DoF UAV localization over LoD1 city models, which are far more widely available, compact, and privacy-preserving than textured meshes or higher-LoD models. Its method extracts building silhouettes from the query image, searches a 4-DoF pose cost volume around the sensor prior using silhouette IoU, and refines the selected pose with weighted multi-beam particle filtering. The authors introduce UAVD4L-LoDv2 and Swiss-EPFLv2, two LoD1 benchmark datasets covering 10.7 km^2 with real drone queries and pose annotations. Experiments report strong accuracy on LoD1 maps, improved performance on LoD2/LoD3 maps, and robustness to larger prior translation errors.

## Key Results

- On UAVD4L-LoDv2 LoD1, the full method reports 93.70 / 98.40 / 99.50% recall at 2m-2deg / 3m-3deg / 5m-5deg for in-trajectory queries and 97.90 / 99.80 / 100.00% for out-of-trajectory queries.
- On Swiss-EPFLv2 LoD1, it reports 54.20 / 74.60 / 92.00% recall for in-place queries and 31.40 / 58.53 / 86.30% for out-of-place queries.
- Under added UAVD4L-LoDv2 translation prior errors up to +/-200 m, LoD-Loc v2 remains above 90% at 2m-2deg in the reported settings, while prior LoD-Loc drops near zero.

## Packaged Reproduction Scope

The current gym scores a synthetic LoD1 substitute because the real released datasets and trained segmentation weights are unavailable here. It reproduces the explicit silhouette-alignment localization stages and keeps Swiss-EPFLv2, high-LoD generalization, and segmentation-backbone ablations as documented future extensions rather than scored claims.
