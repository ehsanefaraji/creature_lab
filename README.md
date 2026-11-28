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

The 10 GLB files in `assets/creatures/models/` were generated programmatically by `scripts/glb_gen/creature_glb_gen.py` using:
- `numpy` for vertex/index math
- `pygltflib` for glTF 2.0 serialization
- A custom mesh builder combining UV spheres, cones, cylinders, and boxes per species silhouette
- A 21-bone skeleton with rest positions and inverse-bind matrices
- 14 procedural bone animations with keyframes per bone

To regenerate the GLB files:
```bash
pip install numpy pygltflib trimesh
python3 scripts/glb_gen/creature_glb_gen.py assets/creatures/models/
```

The generated meshes are intentionally simple (low-poly procedural). They are **real rigged GLB files** (not Godot Placeholder primitives) and serve as a working baseline. A 3D artist can later replace them with hand-modeled high-quality GLB files using the same slug names and the same 14 animation names — no code changes required.

## Documentation

- `docs/Asset_Specification.pdf` — Full spec for 3D artists (10 species, rig, 14 animations, polygon budget, Blender export settings)
- `docs/Limitations_and_Roadmap.pdf` — Honest disclosure of v0.3 limitations and roadmap
- `README_FA.md` — Persian README

## License

MIT (see LICENSE file).

## Credits

Creature Lab v0.3 — generated architecture, procedural GLB generation, Godot integration.
