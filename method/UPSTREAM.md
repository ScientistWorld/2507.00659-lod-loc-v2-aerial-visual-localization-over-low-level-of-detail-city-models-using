# Upstream Code Reference

The paper links to `https://github.com/VictorZoo/LoD-Loc-v2`. I verified the
repository is reachable at commit `abd7e18be5b46e68cbe230a9dcce092dbbcf3fc4`
and inspected it during reproduction setup.

The upstream release notes that its public code substitutes a Blender-based
renderer for the OSG renderer described in the paper because of project
intellectual-property constraints. It also points the building-segmentation
stage to the SAM2-UNet segmentation paradigm rather than bundling the full
paper dataset and trained segmentation weights.

This packaged reproduction keeps a compact standalone implementation in
`method/lodloc_v2.py` so the gym can run without the unpublished datasets,
Blender scene setup, or external trained weights.
