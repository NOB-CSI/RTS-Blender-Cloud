# v0.7.3 corrective pass after run 17

Run 17 / v0.7.2: build success, actual imported GLB rendered. Mean silhouette IoU 0.6493557 (v0.7.1: 0.6109488). Front/back/left/right IoU 0.6946743 / 0.6757536 / 0.6087928 / 0.6182020. Original six-view design remains the target. Structural PASS is not artistic approval.

## Observed failures from actual eight-view image
- Cap intersects/exposes cranium, especially top/rear views. Root cause: head profile mapped much deeper than independently fixed cap envelope. v0.7.3 measures mapped head geometry, builds fitted crown, and shortens excessive profile projection.
- Head/neck transition visibly separated; added anatomical neck bridge, overlapping head and body neck with mixed weights. Inspect profile and head-turn poses.
- Beard appears like a narrow vertical comb; replace exposed straight strands with rounded beard mass, irregular surface-projected curved locks, thicker swept moustache; nape strands now projected onto head.
- Axe resembles a patterned leaf; reference has a forged poll and broad flaring blade. Rebuild asymmetric blade/wedge and poll with restrained direct PBR metal, and orient it for front/profile readability.
- Waist gear undersized relative to reference; restore larger pouches, rope and buckle with matching existing stitches. Add short side panels. Expand upper arm muscle volume locally, enlarge boot cuffs.
- Run 17 GLB: 61,807,532 bytes, 277,646 triangles, 59 images, 18 joints, 10 clips. Authoring and game-ready asset must be separated; no runtime performance acceptance. Future LOD meshes should have tested skinning and baked material atlases, not simply decimated blindly. This pass preserves editable separate parts.

## Acceptance
Maintain earlier four-view comparison, do not weaken thresholds. Inspect all eight renders and detailed top/head profile, hand grip, axe, boots, shoulders, waist; use actual re-imported GLB. Continue only based on observed render, not assumed quality. v0.7.3 is an experimental corrective build until verified.
