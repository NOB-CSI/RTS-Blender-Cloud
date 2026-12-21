# Human Peasant Reference Breakdown — v0.7 production specification

## 0. Reference lock and coordinate convention

The controlling source is the user's exact six-view sheet, `奇幻工匠六视图模型转面图.png` (1536×1024; six 512×512 orthographic panels). The target is the illustrated adult, stocky, bearded human worker in that sheet—not a generic low-poly peasant and not a loose interpretation of Warcraft III.

View order: front, back, left, right, top, bottom. Front of the character is Blender `-Y`; vertical is `+Z`. The model must preserve the same handedness of the axe, rope coil, pouch, shoulder straps and side profile in all views.

## 1. Detail-level system

Every component is authored and reviewed through the same levels. Do not skip a level and attempt to hide a primary-shape failure with texture.

- **L0 — silhouette and proportion:** outline, mass distribution, scale, overlap, negative spaces and six-view consistency.
- **L1 — primary form:** anatomical or manufactured volume; correct cross-section, taper, thickness and curvature.
- **L2 — secondary construction:** seams, panels, folds, cuffs, straps, gussets, layers, hardware and joins.
- **L3 — tertiary geometry:** stitches, rivets, eyelets, hair clumps, engraved/embroidered relief, edge bevels and tread.
- **L4 — surface response:** albedo, normal, roughness, metallic, AO and height/displacement; UV layout and texel density.
- **L5 — deformation and export:** skinning, joint weights, animation deformation, GLB materials, scale, orientation and runtime performance.

Geometry is mandatory for silhouette and readable construction. Normal/height maps are for micro-relief, not for replacing a missing cuff, finger, seam, blade bevel or pouch flap. Physically separate construction pieces may remain separate in the editable authoring scene; the game export can be joined while retaining material boundaries and skin weights.

## 2. Component-by-component decomposition

### A. Whole-body silhouette and anatomy
- **L0:** adult male worker; broad shoulders, thick upper arms and forearms, heavy torso, solid thighs, compact lower legs and large boots. Keep the head/torso/leg ratio consistent in front, back and profile.
- **L1:** clavicles, deltoids, biceps/triceps, elbow, forearm mass, wrist, palm, pelvis, thigh, knee, calf and ankle. Avoid uniform cylinders and balloon-like joints.
- **L2:** anatomical transitions and compression under clothing; shoulder and elbow contours must read in side view.
- **L3/L4:** subtle skin pores, tonal variation and roughness only after the form is correct.
- **L5:** shoulder/elbow/wrist/hip/knee/ankle deformation without volume collapse.

### B. Head, face and ears
- **L0:** mature, square-jawed face; forehead, cheek width, nose projection and beard outline must match the reference.
- **L1:** cranium, jaw, chin, cheekbones, brow ridge, eye sockets, nose bridge, tip, alar wings, nostrils, philtrum, lips and ears.
- **L2:** upper/lower eyelid rims, tear ducts, eyelid folds, nasolabial transition, ear helix/antihelix/concha and skin-to-beard boundary.
- **L3:** eyebrow hairs, crow's-feet, forehead creases, lip line, subtle pores and small asymmetry.
- **L4:** face-specific UV paint; skin colour variation, soft occlusion, roughness and subtle normal detail. Do not paint a dark eyebrow stripe that looks like a sticker.
- **L5:** face/head stays coherent under head turns; eye geometry remains seated in the sockets.

### C. Eyes and brows
- **L0:** eye spacing, scale, tilt and gaze.
- **L1:** eyeball, cornea, iris, pupil and socket depth.
- **L2:** continuous upper/lower eyelid geometry that wraps the eyeball; inner/outer canthi.
- **L3:** limbal ring, iris fibres, catchlight, individual brow hairs and eyelashes where visible.
- **L4:** sclera is warm rather than pure white; iris and pupil are UV-painted; cornea has a separate controlled specular response.
- **L5:** eyelids must not intersect the eyeball during expression or head motion.

### D. Hair, sideburns, moustache and beard
- **L0:** cap-visible hairline, back hair silhouette, sideburn mass and broad beard outline.
- **L1:** scalp cap, nape mass, cheek beard volume, moustache volume and tapered beard point.
- **L2:** hair clumps follow growth direction; beard upper edge follows cheek and mouth anatomy rather than a horizontal cylinder cut.
- **L3:** tapered locks, grooves between clumps, short flyaways and colour variation. Avoid repeated identical tubes.
- **L4:** anisotropic/rough hair response and directional strand normal detail.
- **L5:** head-attached hair and beard do not float or clip through cap, ears, collar or face.

### E. Work cap
- **L0:** low, soft, tan work cap with the same crown and brim silhouette.
- **L1:** crown volume and front visor/band.
- **L2:** sewn panels, lower band and turned edge.
- **L3:** seam piping, stitch marks, compressed cloth at the band and worn edge.
- **L4:** woven fabric colour, roughness and fine bump.
- **L5:** cap remains attached to the head and covers the hairline in all views.

### F. Shirt and sleeves
- **L0:** cream shirt visible at torso, shoulders, sleeves and collar.
- **L1:** torso fabric shell, shoulder volume, rolled short sleeves and cuff thickness.
- **L2:** collar flaps, shoulder seams, sleeve seams, underarm folds, elbow compression and waist tension.
- **L3:** stitch lines, small puckers, fabric weave and frayed edge accents.
- **L4:** rough linen diffuse/normal/roughness with low contrast; folds remain primarily geometric.
- **L5:** sleeves compress and stretch at shoulder/elbow without separating from the body.

### G. Blue tabard / sleeveless over-tunic
- **L0:** fitted blue torso garment and long front/back hanging panels.
- **L1:** separate front/back cloth surfaces with real thickness, side openings and shoulder coverage.
- **L2:** gold piping, neckline edge, armhole edge, lower hem and panel seams.
- **L3:** embroidered hammer/anvil/laurel emblem on the front; small gold heraldic mark at upper back; woven edge and stitch relief.
- **L4:** blue linen colour, fabric weave, edge wear, roughness and subtle normal.
- **L5:** chest and pelvis deformation without clipping through shirt or straps.

### H. Chest insignia
- **L0:** centered and readable at normal game-camera distance.
- **L1:** hammer head, shaft and anvil silhouette.
- **L2:** left/right laurel branches that follow the chest curvature.
- **L3:** individual leaf shapes, raised thread/embroidery and fine border.
- **L4:** gold thread/metallic response is restrained; avoid a flat yellow polygon.
- **L5:** conforms to the chest and follows the chest bone.

### I. Harness, suspenders and shoulder straps
- **L0:** two brown vertical straps over the blue tabard, continuing around the back.
- **L1:** strap width, thickness and curvature follow the torso.
- **L2:** layered strap ends, adjuster loops, buckle tongues, keeper loops and stitched edges.
- **L3:** rivets, punched holes, seam stitches, worn corners and edge bevels.
- **L4:** brown leather grain, darkened creases and variable roughness.
- **L5:** chest straps deform with the chest but do not stretch like rubber.

### J. Belt, buckle, pouches and satchel
- **L0:** wide leather belt, central metal buckle, side tool pouch and rear/side attachments.
- **L1:** belt thickness; pouch body with front/back faces and side gusset; separate flap.
- **L2:** folded flap edge, strap closure, belt loops, pouch bottom and side seam.
- **L3:** metal buckle frame/pin, rivets, punched holes, stitch dashes and corner wear.
- **L4:** worn leather albedo, grain, roughness, creases and edge darkening.
- **L5:** gear follows pelvis/waist; pouch does not float or intersect the tabard.

### K. Rope coil
- **L0:** thick oval loop hanging at the reference hip.
- **L1:** three-strand twisted rope with visible diameter.
- **L2:** consistent helical twist, coil overlap, tied end and attachment point.
- **L3:** small fibres/fuzz and strand separation.
- **L4:** hemp fibre colour, roughness and fine bump.
- **L5:** coil stays fixed to pelvis and does not collide with pouch or axe.

### L. Hands and gloves
- **L0:** hands large enough to read as adult worker hands; glove silhouette and finger spread match the reference.
- **L1:** palm, thumb, four fingers, knuckles and finger taper. The glove is a fitted shell over the hand, not a bare skin hand recoloured.
- **L2:** separate thumb web, finger gussets, palm panel, cuff overlap and wrist transition.
- **L3:** knuckle pads, seam piping, stitch dashes, creases and wear at fingertips.
- **L4:** dark brown leather with soft highlights and roughness variation.
- **L5:** all digits deform at the correct joints; grip hand remains wrapped around the axe handle.

### M. Trousers
- **L0:** dark, loose work trousers from waist to boot top; do not look like shorts.
- **L1:** pelvis/crotch, seat, thigh, knee and lower-leg volume.
- **L2:** outer/inner leg seams, crotch seam, knee panel, lower-leg folds and cuff.
- **L3:** stitch lines, reinforced patches, wrinkles at crotch/knee/ankle and edge wear.
- **L4:** dark brown woven fabric with low-contrast weave, dirt and roughness variation.
- **L5:** hips and knees bend without tearing or collapsing the crotch.

### N. Boots and soles
- **L0:** heavy brown leather work boots with substantial toe, heel, ankle and outsole.
- **L1:** boot shaft, vamp, toe cap, heel counter, tongue, midsole and outsole are distinct forms.
- **L2:** overlapping leather panels, cuff, instep straps, sole welt and heel block.
- **L3:** eyelets, laces/strap hardware, seam stitches, toe creases, sole grooves and tread blocks.
- **L4:** worn leather grain, darkened creases, scuffed toe, rough outsole rubber/leather.
- **L5:** ankle and foot deform without boot shaft collapse; bottom view must show the complete tread pattern.

### O. Axe
- **L0:** recognizable broad hatchet silhouette; blade and handle proportions match all orthographic views.
- **L1:** tapered wooden haft, grip wrap, socket/eye, forged blade body and cutting edge.
- **L2:** blade cheeks, wedge cross-section, bevel transition, poll and ferrule.
- **L3:** rivet, hammer marks, scratches, sharpened edge and wood grain.
- **L4:** steel metallic/roughness variation and wood albedo/normal.
- **L5:** haft is rigidly attached to the grip hand and follows the hand bone; no floating blade.

## 3. Modeling-versus-texture rules

- L0/L1 and all details that change the outline must be real geometry.
- Large stylized folds, collars, hems, pouch gussets, glove fingers, boot panels, axe bevels and emblem relief are geometry.
- L2/L3 can use geometry or high-poly sculpting, then bake to low-poly normal/AO/curvature/roughness maps.
- L4 uses material-specific UVs and actual source maps. Do not use one global triplanar noise pattern for every material.
- Keep a non-destructive authoring collection for body, clothing, leather, hardware, hair and weapon. The exported GLB may be consolidated, but the authoring project must retain named component collections and provenance.
- High-poly authoring and low-poly export are separate deliverables. Do not ship a 50+ MB atlas-heavy model merely because its triangle count is high.

## 4. Mandatory visual review

Review all six views and dedicated close-ups: face front/profile, cap/hair rear, chest emblem, back heraldry, both gloves, belt/pouch, rope, trousers/knees, boots front/profile/sole, axe front/profile. The reference silhouette comparison is only a first gate; a high silhouette score does not imply detail acceptance.

The model is not final until the six-view silhouette, part construction, material response, and all close-up views pass the manual review rubric in `docs/QA_ITERATION_RULES.md`.
