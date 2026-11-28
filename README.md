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

The 10 GLB files in `assets/creatures/models/` are derived from the
**Vuena Free Low-Poly Animals CC0** pack (https://github.com/Vuena/free-low-poly-animals-cc0).

Source: 3 hand-modeled animals (cat, fox, owl), each with:
- ~4200–4700 vertices and ~7000–7900 triangles (LOD0)
- 19-bone skeleton (cat/fox) or 13-bone skeleton (owl)
- 12 real keyframe animations (idle, walk, run, jump, eat, sit, sleep, attack, call, hit, death, idle_alt)
- Embedded PBR materials with albedo + ORM textures
- CC0 1.0 Universal license (public domain, commercial use, no attribution required)

The two scripts in `tools/glb_gen/`:
1. `remap_anim_names.py` — renames the source animations to the project's 14
   `AnimNames` constants (`land` reuses `jump`, `happy` reuses `idle_alt`,
   `play` reuses `attack`, `discover` reuses `call`, `evolve` reuses `death`,
   `reaction` reuses `hit`, `hungry` reuses `eat`, etc.)
2. `clone_glb_to_species.py` — clones each source animal to multiple species
   and tints the material's `baseColorFactor` to the per-species color from
   `scripts/creatures/species_catalog.gd`

Mapping:
- cat → slimy, moss_foot, stone_hide, pearl_shell
- fox → flame_tail, bloom_tail, frost_horn
- owl → night_glow, wind_balloon, cloud_wool

To regenerate the GLB files from the source:
```bash
# 1. Download the source GLBs from Vuena's CC0 repo
mkdir -p /tmp/vuena_glb && cd /tmp/vuena_glb
for slug in cat fox owl; do
    curl -L -o "animal_${slug}.glb" \
        "https://raw.githubusercontent.com/Vuena/free-low-poly-animals-cc0/main/GLB/animal_${slug}.glb"
done

# 2. Remap animation names
python3 tools/glb_gen/remap_anim_names.py \
    /tmp/vuena_glb/animal_cat.glb \
    /tmp/vuena_glb/animal_fox.glb \
    /tmp/vuena_glb/animal_owl.glb

# 3. Clone and tint to 10 species
python3 tools/glb_gen/clone_glb_to_species.py \
    /tmp/vuena_glb assets/creatures/models/
```

If a 3D artist later wants to replace these with custom hand-modeled creatures
matching each species' silhouette more closely, they can drop new GLB files in
`assets/creatures/models/` using the same slug names and the same 14 animation
names; no code changes required.

## Documentation

- `docs/Asset_Specification.pdf` — Full spec for 3D artists (10 species, rig, 14 animations, polygon budget, Blender export settings)
- `docs/Limitations_and_Roadmap.pdf` — Honest disclosure of v0.3 limitations and roadmap
- `README_FA.md` — Persian README

## License

MIT (see LICENSE file).

## Credits

Creature Lab v0.3 — generated architecture, procedural GLB generation, Godot integration.
