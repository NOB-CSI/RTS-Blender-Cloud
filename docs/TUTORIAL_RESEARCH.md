# Advanced Blender Tutorial Research — Human Peasant

Research is grouped by the component it improves. Each entry records the production lesson and how it is translated into this repository's Blender Python pipeline. Links are kept with the code so later iterations can revisit the source rather than rediscovering it.

## 1. Whole character, sculpting and production order

### Blender Studio — Stylized Character Workflow
https://studio.blender.org/training/stylized-character-workflow/

Julien Kaspar's course covers head sculpting, planar anatomy, hands/feet, clothing basemeshes, stretching versus compression, wrinkles/folds, surface polish, retopology, UVs and final shading. The important lesson is to solve the design and primary forms before surface noise. It also shows how large stylized wrinkles can be modeled into the mesh instead of relying on a normal map. The full course is subscription content, with selected lessons and overviews free.

**Implementation:** keep L0 silhouette, L1 anatomy, L2 cloth construction and L3 surface details as distinct authoring stages. Do not let procedural noise stand in for sculpted forms.

### Blender Studio — Realistic Human Research
https://studio.blender.org/training/realistic-human-research/

This free research series is especially useful for non-destructive sculpt layers, facial shape changes, aging/wrinkles, clothing shape deformation and high-to-low baking. It stresses locking topology before detailed sculpting and separating tertiary details into layers.

**Implementation:** retain editable source collections; separate broad form, wrinkles, seams and microdetail. Bake only after the form is approved.

### Blender Studio — Generic Retopology
https://studio.blender.org/training/realistic-human-research/retopology/

The production advice is to lock topology before proceeding; generic topology can be sufficient when details are baked later.

**Implementation:** face loops around eyes/mouth and deformation loops around shoulders, elbows, hips and knees are treated as mandatory topology checks, not optional polygon decoration.

## 2. Face, eyes, nose, mouth and ears

### Blender Studio — Head Sculpting
https://studio.blender.org/training/stylized-character-workflow/chapter/5d384e5fa5b8f5c2c32c8503/

The sequence defines goals and references first, blocks a primitive head, develops a complete planar head, smooths and stylizes it, then studies hair and design variations.

**Implementation:** rework the MakeHuman-derived face in the correct order: cranial/jaw proportions → cheek/brow planes → nose and mouth → eyelids → ears → facial expression and age. The existing face projection must be validated in profile, not only front view.

### Blender Studio — Blenderella Head Modeling
https://studio.blender.org/training/blenderella/chapter/56040ecf044a2a00a515ada6/

The chapter sequence explicitly separates eyeball/cornea, eye socket, nose, mouth, eye fitting, eye detail, mouth detail, nose detail, cheek/jaw/forehead/scalp and ear construction.

**Implementation:** eye socket, eyeball, iris, cornea, eyelid and brow are separate named authoring elements. A single sphere or painted stripe is not an acceptable facial solution.

### Blender Studio — Creating Facial Shapes
https://studio.blender.org/training/realistic-human-research/creating-facial-shapes/

The key concept is skin sliding: facial features and wrinkles move with the underlying facial shapes. Wrinkle details should not swim independently over the face.

**Implementation:** facial folds and brows are attached to the head surface; keep facial shape and skin detail maps in the same UV/shape coordinate system.

### TomCAT — Eyelashes and Eyebrows
https://www.youtube.com/watch?v=K2fEdcz70Jw

The tutorial demonstrates eyebrow and eyelash geometry, curve layout, UV alignment, strand-like transparency and artistically shaped brows.

**Implementation:** use tapered curves or a groom/strand atlas for individual hairs. Avoid one solid dark brow tube or a thick painted rectangular stripe.

## 3. Hair, moustache and beard

### Blender Studio — Stylized Character Hair Sculpting
https://studio.blender.org/training/stylized-character-workflow/chapter/5d384e5fa5b8f5c2c32c8503/

The head chapter includes a dedicated hair-sculpting timelapse and design-variation pass.

**Implementation:** establish the scalp silhouette and hairline first; then build broad locks, secondary clumps and fine strands. The beard top edge must follow the cheek and mouth anatomy.

### Blender Studio — Hair Curves and Geometry Nodes
https://docs.blender.org/manual/en/latest/modeling/geometry_nodes/hair/

The curve-based workflow is appropriate for directional strands and repeated grooming guides.

**Implementation:** use tapered curve splines for beard locks, moustache tips, sideburns and rear hair; bake or convert them to mesh for GLB export.

## 4. Shirt, tabard, cloth folds and seams

### Blender Studio — Body & Outfit Sculpting
https://studio.blender.org/training/stylized-character-workflow/chapter/5d384eb4a5b8f5c2c32c8505/

This chapter covers body proportions, hands/feet, clothing basemeshes, stretching/compression and folds. The key distinction is between tension folds radiating from attachment points and compression folds accumulating where fabric is pushed together.

**Implementation:** sleeve folds radiate from shoulder/elbow/cuff; shirt folds radiate from armpit, chest and waist; trouser folds gather at crotch, knee and ankle. Use geometry for the large folds.

### Blender Studio — Sculpting Wrinkles & Folds
https://studio.blender.org/training/stylized-character-workflow/5d7f9598e7de39444aa9171f/

This lesson focuses on sculpting folds onto base meshes before the final polish.

**Implementation:** create separate sculpt/fold layers and preserve the base garment so the folds can be adjusted without destroying the garment silhouette.

### PixelicaCG — How to Sculpt Clothes in Blender
https://www.youtube.com/watch?v=8nLT8z7iMKw

The tutorial builds a jacket basemesh, sculpts folds, then models collars, shoulder accessories and straps. It is a useful practical sequence for the shirt/tabard/harness combination.

**Implementation:** build the shirt and tabard as fitted shells first, then add collar, armhole trim, straps and hem details as separate components.

### Outgang — Fold Sculpting
https://outgang.studio/lecture/fold-sculpting-blender/

The course separates garment cleanup, sculpting, texturing and alpha-stamp passes; it also explains seam puckers and the difference between memory wrinkles and dynamic wrinkles. Some content is paid.

**Implementation:** seam puckers and fold direction are geometry/high-poly details; fine woven fibres and tiny wear are texture details.

## 5. Gloves, hands, boots and footwear

### Blender Studio — Sculpting Planar Hands & Feet
https://studio.blender.org/training/stylized-character-workflow/5d7f7f4c9bc439fdf7f65b31/

The lesson emphasizes hand/foot planes and stylized anatomy.

**Implementation:** palm mass, thumb web, knuckle arc and each finger must be distinct and readable. A mitten-shaped hand is not accepted.

### Blender Studio — Low Poly Character Creation: Shoe Details
https://studio.blender.org/training/low-poly-character-creation/597889398119172e1250451a/

The production sequence includes a high-poly shoe, low-poly shoe, UV/baking, pants and hand details.

**Implementation:** author the high-poly boot from separate shaft, vamp, toe, heel and outsole panels; then bake detail into a game-ready boot.

### PixelicaCG — Realistic Shoes in Blender
https://www.youtube.com/watch?v=KznMWG1QywM

The tutorial demonstrates shoe basemesh, outer layer, lace holes, folds, stitching and shoelaces.

**Implementation:** the worker boot needs a real toe/vamp/shaft structure, eyelets or strap hardware, stitches and sole construction—not a single brown cylinder with a buckle.

### 80 Level — Modeling and Texturing Leather Boots
https://80.lv/articles/how-to-model-texture-a-pair-of-dr-martens-boots-using-blender

This case study uses separate leather panels, bevel/subdivision, curve-made laces/stitches, high-poly sculpting and normal baking.

**Implementation:** boot panel seams and laces are curves/geometry; leather creases and scuffs are baked to normal/roughness maps.

## 6. Belt, pouches, leather and hardware

### Poly Haven — Brown Leather
https://polyhaven.com/a/brown_leather

CC0 material with diffuse, normal, roughness, AO and displacement maps.

**Implementation:** use the real material maps as a base, then apply local wear masks to strap edges, pouch corners, belt holes and glove creases.

### Poly Haven — Fabric Leather 01
https://polyhaven.com/a/fabric_leather_01

CC0 leather surface with visible grain, stitching and worn creases; useful as a secondary leather reference.

**Implementation:** use as a reference for leather grain scale and edge wear, not as a full replacement for the pouch's modeled seams and flap.

### CG Fast Track — Hard Surface Boot Camp: Dragon Axe
https://www.cgfasttrack.com/tutorials/polygon-modeling-boot-camp-vol-2-dragon-axe

This advanced prop workflow builds broad blade forms first, then bevels, high-poly details, organic wood grip and normal maps.

**Implementation:** axe blade cross-section, cutting bevel and handle/socket connection are real geometry; scratches and hammer marks are baked detail.

## 7. Rope and braided fibres

### LooseEdges — Braided Curves with Geometry Nodes
https://www.youtube.com/watch?v=b4SpP4CT0d4

Demonstrates twisting guide curves into multiple strands and weaving them into a braid.

### Deayan Studios — Rope/Cable Generator
https://www.youtube.com/watch?v=-Vcoi2_oPLc

Covers base rope, sub-strands, twisting, fuzz and procedural material.

**Implementation:** keep the rope's large oval coil as geometry; create three twisted strands and subtle fibre fuzz. The coil must be irregular and tied to the belt, not a perfectly uniform torus.

## 8. PBR, UVs and baking

### CG Thoughts — Game Asset Workflow, Modeling, Texturing, UV and Baking
https://www.youtube.com/watch?v=NamnBJ4KVeU

A practical high-poly → UV → bake → export workflow with real bevels and difficult geometry, rather than a simplified cube example.

**Implementation:** use a high-poly authoring collection and a lower-resolution export mesh; bake normal, AO, curvature, roughness and colour maps after geometry is approved.

### Blender Studio — The 3 Levels of Baking
https://studio.blender.org/training/realistic-human-research/workflow/

Separates detail into corrective base shapes, displacement and bump. This is a useful model for keeping large forms out of microtexture maps.

**Implementation:** L0/L1 remains mesh shape, L2/L3 is baked displacement/normal, L4 is bump/roughness/albedo.

### Poly Haven — CC0 PBR library and API
https://polyhaven.com/our-api

The API supplies asset metadata and download links. Poly Haven materials are CC0; use of the live API requires a clear Poly Haven attribution and a project-specific User-Agent.

**Assets selected for this character:**
- Brown Leather: https://polyhaven.com/a/brown_leather
- Rough Linen: https://polyhaven.com/a/rough_linen
- Fine Grained Wood: https://polyhaven.com/a/fine_grained_wood
- Metal Plate 02: https://polyhaven.com/a/metal_plate_02

**Implementation:** use the 1K diffuse, normal-GL, roughness, AO and displacement maps as source scans; tint them to the reference palette and blend with locally authored seam/fold/wear masks. If a source map fails to download, record it as missing and fail the material-quality gate rather than silently pretending procedural noise is a photographic scan.

## 9. Production conclusion

The tutorial consensus is consistent: block and validate silhouette, build primary anatomy and clothing volumes, create clean topology, add secondary construction, sculpt tertiary details on separate layers, bake to game-ready maps, then test deformation and all views. The code is being reorganized around that sequence.
