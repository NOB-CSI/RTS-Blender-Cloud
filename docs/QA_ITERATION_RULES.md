# Visual QA and Iteration Rules

## Build gates

1. **Source gate:** confirm the exact six-view reference and the current source commit.
2. **L0 gate:** compare front/back/left/right silhouette masks. Record raw width/height ratios and height-aligned IoU. Top/bottom are reviewed manually.
3. **L1 gate:** inspect head, torso, limbs, boots and axe cross-sections. A silhouette mismatch blocks all texture polish.
4. **L2 gate:** inspect collars, cuffs, tabard panels, straps, buckles, pouch gussets, boot panels and seams.
5. **L3 gate:** inspect beard locks, brow hairs, stitches, rivets, eyelets, emblem leaves, axe bevel and tread.
6. **L4 gate:** confirm that real material maps were loaded; inspect albedo, normal, roughness, metallic and displacement independently. No silent fallback.
7. **L5 gate:** validate GLB, armature, 10 named actions, skin weights, foot contact, grip and deformation.

## Visual scorecard

Score each item 0–5: 0 absent/broken, 1 recognisable only by colour, 2 rough approximation, 3 correct major construction but weak detail, 4 close to reference, 5 reference-level match.

- Whole-body proportion and silhouette
- Face/eyes/nose/ears
- Hair/cap/beard
- Shirt/collar/sleeves
- Tabard/trim/front and rear emblems
- Harness/belt/pouch/rope
- Hands/gloves
- Trousers
- Boots/sole
- Axe
- Surface materials and wear
- Six-view consistency

A final delivery requires every major part to score at least 4/5, no structural defects, all six views inspected, and all 10 actions to pass. A successful Blender build or GLB structural validation alone is not artistic acceptance.

## Automated silhouette comparison

`reference_compare.py` aligns the current front/back/left/right render to the reference height and bottom anchor, then reports IoU, precision, recall, and raw width/height ratios. This is a silhouette-only metric: it cannot certify face, folds, stitching, or material quality. The overlay is used to direct the next modeling pass, not to replace human visual inspection.

## Iteration policy

After every successful build:
- inspect the full six/eight-view sheet;
- inspect face front/profile, chest, back, belt/gear, gloves, axe, boots and soles;
- compare the same component against the reference;
- write the mismatches into the report;
- fix primary modeling direction before adjusting minor parameters;
- repeat until the visual scorecard passes.

Never describe an intermediate build as final. If the current build is still visibly far from the reference, keep it marked as work in progress.
