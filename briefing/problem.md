# Problem Definition

## Research Question

Can a UAV estimate its absolute camera pose accurately using only a query image, a noisy onboard pose prior, and a lightweight georeferenced low-LoD city model? The gap is that many localization systems depend on textured reconstructions, satellite imagery, or high-LoD geometry, while widely available LoD1 city models contain only coarse building volumes and lack texture or fine structural detail.

## Why It Matters

Reliable localization from low-LoD maps would make urban UAV navigation practical in many more regions because LoD1 models are compact, broadly available, and expose less sensitive visual detail than textured maps. It also matters when GPS or other onboard priors are noisy but still provide an approximate starting pose.

## Success Criteria

A successful system returns accurate 4-DoF pose estimates, measured by recall under translation/rotation thresholds such as 2m-2deg, 3m-3deg, and 5m-5deg, plus low median translation and yaw errors. It should work on LoD1 geometry, generalize across routes or places, and remain useful when the prior pose has substantial translation error.
