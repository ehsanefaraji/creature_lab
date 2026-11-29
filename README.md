# Creature Lab — آزمایشگاه موجودات عجیب (v0.3)

A colorful 3D creature discovery and care game for children aged 8–10, built with Godot 4.3 and GDScript for Android.

## What's new in v0.3

This release ships **10 real GLB creature models** generated programmatically with Python (trimesh + pygltflib), each containing:
- A proper mesh (UV spheres + cones + cylinders + boxes combined per species)
- A 21-bone skeleton (Root → Spine → Chest → Neck → Head → Eye_L/R, Jaw, Ear_L/R, Arm_L/R, Hand_L/R, Leg_L/R, Foot_L/R, Tail_01/02/03)
- Vertex skinning (each vertex weighted to one bone)
- **14 bone-based keyframe animations**: idle, walk, run, jump, land, happy, sad, hungry, eat, play, sleep, discover, evolve, reaction
- A PBR material per species color

The Godot project loads these GLB files through an `AnimationTree` + `AnimationNodeStateMachine` architecture. The 10 species are defined in a data-driven catalog (autoload singleton) with personality traits, and a behavior system selects the right animation based on hunger/happiness/energy.

## Project structure

```
project.godot                       # Mobile renderer + shadow + texture settings
scenes/main.tscn                    # Main scene
scripts/
  main.gd                          # World, camera (orbit + pinch zoom), UI, game logic
  creatures/
    species_catalog.gd             # 10-species catalog (autoload)
    creature.gd                    # LabCreature - data + composer
    creature_visual.gd             # GLB loader + procedural Placeholder fallback
    creature_behavior.gd           # Per-species personality + intent system
  animation/
    animation_names.gd             # 14 animation name constants
    creature_animator.gd           # AnimationTree + StateMachine driver
    procedural_anim.gd             # Procedural AnimationLibrary (fallback only)
assets/creatures/
  models/*.glb                      # 10 real GLB creature files
  textures/, animations/, materials/ # README placeholders for artist extras
assets/environment/                # Environment (future)
assets/effects/                     # Effects (future)
docs/
  Asset_Specification.pdf          # Asset spec for 3D artists (PDF + DOCX)
  Limitations_and_Roadmap.pdf       # Honest limitations disclosure
.github/workflows/android.yml       # GitHub Actions: validate + export APK
export_presets.cfg                  # Android export presets
```

## Running in Godot

1. Install Godot 4.3 or newer.
2. Project Manager → Import → select `project.godot`.
3. Run the project.

You should see creatures with real GLB models, skeletons, and bone-based animations. The 14 animations are played through AnimationTree based on the creature's state (idle, walking, sleeping, eating, etc.).

## Building the APK on GitHub

1. Push this repository to GitHub.
2. Go to the **Actions** tab.
3. Run the **Build Android APK** workflow (or push to `main`).
4. Download the `creature-lab-debug-apk` artifact.

The workflow has two jobs:
- **Validate**: parses all GDScript and imports resources.
- **Export**: builds the APK, checks size > 1MB, uploads artifact.

## Controls

- Tap/click a creature to select
- One-finger drag: orbit camera
- Two-finger pinch: zoom
- Mouse wheel: zoom (desktop)
- Bottom buttons: feed, play, discover, mutate, upgrade habitat, save
- Auto-save on exit

## How the GLB files were generated

The 10 GLB files in `assets/creatures/models/` are **species-specific** — each
has unique topology, not a tinted clone of a shared base. They are generated
programmatically by Python scripts in `tools/glb_gen/`:

- `creature_mesh_builder.py` — mesh primitives (UV sphere, cylinder, cone,
  box, torus, hemisphere) with proper normals and a MeshBuilder system for
  per-vertex bone weights.
- `build_10_species.py` — one builder function per species. Each species has
  a distinct silhouette and feature set (see the table below).
- `generate_glb_v2.py` — assembles a complete GLB per species: mesh +
  21-bone skeleton + vertex skinning + 14 keyframe animations + PBR material.

### Per-species design

| Species | Silhouette | Distinctive features | Bones used |
|---|---|---|---|
| slimy | jelly blob | no legs, body+head+base, spots | Head, Neck, Spine, Root |
| flame_tail | round body | cone flame tail, pointy ears, 4 legs | full rig + Tail_01 |
| cloud_wool | multi-sphere cloud | no legs, 4 body puffs, sleeping eyes | Head, Neck, Chest, Spine, Root |
| night_glow | star body | 2 glowing antennae, 5 back spots, 2 legs | full rig (no tail) |
| moss_foot | heavy body | 6 moss feet, 3 head leaves, body moss | full rig (no tail) |
| frost_horn | deer-like | crystal horns with 2 branches each, 4 long legs | full rig (no tail) |
| stone_hide | large armored | 3 stone plates on back, 4 thick legs | full rig (no tail) |
| pearl_shell | open bivalve | upper+lower shell halves, hinge, floating pearl | Chest, Spine, Root, Head |
| wind_balloon | balloon | knot below, 3 wind tassels, big eyes | Head, Spine, Chest, Root, Tail_01 |
| bloom_tail | fox-like | flower tail with 3 buds, head flowers, 4 legs | full rig + Tail_01, Tail_02 |

### Per-file specs

- ~1300–2200 vertices, ~2200–3600 triangles (mobile-friendly, well within the
  8K tri budget)
- 21-bone skeleton with rest positions and inverse bind matrices
- Vertex skinning: each vertex weighted to 1–2 bones
- 14 animations matching the project's AnimNames constants:
  idle, walk, run, jump, land, happy, sad, hungry, eat, play, sleep,
  discover, evolve, reaction
- PBR material with per-species baseColorFactor (no textures — pure color)

### How to regenerate

```bash
python3 tools/glb_gen/generate_glb_v2.py assets/creatures/models/
```

This overwrites the 10 <slug>.glb files.

### Validation performed

- All 10 GLB files validated with trimesh (correct vertex/face counts, valid structure)
- All 10 import cleanly in Godot 4.3 headless editor (one non-blocking warning
  about non-finite normal at UV sphere poles)
- Runtime log confirms "Using real GLB animations for visual_root: Visual"
  for every species (not Placeholder)

If a 3D artist later wants to replace any species with a hand-modeled version,
they can drop a new GLB file using the same slug name and the same 14
animation names — no code changes required.

## Documentation

- `docs/Asset_Specification.pdf` — Full spec for 3D artists (10 species, rig, 14 animations, polygon budget, Blender export settings)
- `docs/Limitations_and_Roadmap.pdf` — Honest disclosure of v0.3 limitations and roadmap
- `README_FA.md` — Persian README

## License

MIT (see LICENSE file).

## Credits

Creature Lab v0.3 — generated architecture, procedural GLB generation, Godot integration.
