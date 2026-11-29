# GLB Generator v2 — 10 Unique Species Models

This directory contains the Python scripts that generate 10 species-specific
GLB files programmatically. Each species has unique topology, bone weights,
and animations — they are NOT derived from a shared base model.

## Files

- `creature_mesh_builder.py` — Mesh primitives library (UV sphere, cylinder,
  cone, box, torus, hemisphere) with proper normals and a MeshPart/MeshBuilder
  system for assembling compound meshes with per-vertex bone weights.
- `build_10_species.py` — One builder function per species (build_slimy,
  build_flame_tail, ..., build_bloom_tail). Each species has a distinct
  silhouette and feature set:
  - slimy: jelly blob, no legs, spots
  - flame_tail: round body, flame cone tail, pointy ears, 4 legs
  - cloud_wool: multi-sphere puff cloud, no legs, sleeping eyes
  - night_glow: star body, glowing antennae tips, 5 back spots
  - moss_foot: heavy body, 6 moss-covered feet, 3 head leaves
  - frost_horn: deer-like, crystal horns with branches, 4 long legs
  - stone_hide: large armored body, 3 stone plates on back, 4 thick legs
  - pearl_shell: open bivalve shell with floating pearl inside, no legs
  - wind_balloon: balloon body, wind tassels below, knot, big eyes
  - bloom_tail: fox-like, flower tail with 3 buds, head flowers, 4 legs
- `generate_glb_v2.py` — Assembles a complete GLB per species: mesh + 21-bone
  skeleton + vertex skinning + 14 keyframe animations + PBR material.

## How to regenerate

```bash
python3 tools/glb_gen/generate_glb_v2.py assets/creatures/models/
```

This will overwrite the 10 <slug>.glb files in assets/creatures/models/.

## Model specs per species

- ~1300–2200 vertices, ~2200–3600 triangles (mobile-friendly)
- 21-bone skeleton with rest positions and inverse bind matrices
- Vertex skinning: each vertex weighted to 1–2 bones via JOINTS_0/WEIGHTS_0
- 14 keyframe animations matching the project's AnimNames constants:
  idle, walk, run, jump, land, happy, sad, hungry, eat, play, sleep,
  discover, evolve, reaction
- PBR material with per-species baseColorFactor (no textures — pure color)

## Validation

- All 10 GLB files validated with trimesh (correct vertex/face counts)
- All 10 import cleanly in Godot 4.3 (one warning about non-finite normal
  at UV sphere poles — non-blocking)
- Runtime log shows "Using real GLB animations for visual_root: Visual"
  (not Placeholder) for every species
