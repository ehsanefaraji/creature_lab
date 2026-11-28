# GLB Asset Setup

This directory contains the scripts that download, remap, and tint the creature GLB files used in the project.

## Source

The creature GLB files in `assets/creatures/models/` are derived from the
**Vuena Free Low-Poly Animals CC0** pack, available at:

- https://github.com/Vuena/free-low-poly-animals-cc0

**License:** CC0 1.0 Universal (Public Domain). No attribution required, free for
commercial use. See the LICENSE file in the source repo for full terms.

## What the scripts do

There are two scripts, run in sequence:

### 1. `remap_anim_names.py`

The source GLB files contain 12 animations named: `idle`, `idle_alt`, `walk`,
`run` (or `fly` for the owl), `jump`, `eat`, `sit`, `sleep`, `attack`, `call`,
`hit`, `death`.

The project's `AnimNames` constants (see `scripts/animation/animation_names.gd`)
require 14 animations with different names: `idle`, `walk`, `run`, `jump`,
`land`, `happy`, `sad`, `hungry`, `eat`, `play`, `sleep`, `discover`, `evolve`,
`reaction`.

This script remaps the source animations to the project's names by:
- Renaming matching animations directly (idle, walk, run, jump, eat, sleep)
- Mapping `idle_alt` → `happy`, `sit` → `sad`, `attack` → `play`, `call` →
  `discover`, `hit` → `reaction`, `death` → `evolve`
- Copying `jump` to `land` and `eat` to `hungry`
- For the owl (which has `fly` instead of `run`), mapping `fly` → `run`

### 2. `clone_glb_to_species.py`

The project has 10 species but only 3 source animals (cat, fox, owl). This
script clones each source GLB and tints its material to a per-species color
defined in `scripts/creatures/species_catalog.gd`.

Mapping:
- **cat** → slimy, moss_foot, stone_hide, pearl_shell
- **fox** → flame_tail, bloom_tail, frost_horn
- **owl** → night_glow, wind_balloon, cloud_wool

## How to regenerate

```bash
# 1. Download the source GLBs from Vuena's CC0 repo
mkdir -p /tmp/vuena_glb
cd /tmp/vuena_glb
for slug in cat fox owl; do
    curl -L -o "animal_${slug}.glb" \
        "https://raw.githubusercontent.com/Vuena/free-low-poly-animals-cc0/main/GLB/animal_${slug}.glb"
done

# 2. Remap animation names
python3 ../../tools/glb_gen/remap_anim_names.py \
    /tmp/vuena_glb/animal_cat.glb \
    /tmp/vuena_glb/animal_fox.glb \
    /tmp/vuena_glb/animal_owl.glb

# 3. Clone and tint to 10 species
python3 ../../tools/glb_gen/clone_glb_to_species.py \
    /tmp/vuena_glb \
    ../../assets/creatures/models/
```

## Model specs

Each creature GLB contains:
- ~4200-4700 vertices, ~7000-7900 triangles (LOD0)
- ~1600-1800 vertices, ~2400-2700 triangles (LOD1)
- 19-bone skeleton (cat/fox) or 13-bone skeleton (owl)
- Vertex skinning (4 joints per vertex)
- 14 keyframe animations with proper bone channels
- Embedded PBR material (albedo tinted per species)

## Why use third-party assets?

Earlier versions of this project used programmatically generated GLB files
(created with Python + pygltflib). Those files had correct rigging and
animations but the mesh quality was poor (UV spheres + cones). The Vuena CC0
pack provides hand-modeled, professionally textured, production-quality low-poly
animals with real animations — a major visual upgrade at zero cost.

If a 3D artist later wants to replace these with custom hand-modeled creatures
matching each species' silhouette more closely, they can drop new GLB files in
`assets/creatures/models/` using the same slug names and the same 14 animation
names; no code changes required.
