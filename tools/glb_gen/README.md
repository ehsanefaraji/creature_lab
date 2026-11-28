# GLB Generator

This directory contains the Python script that generates the 10 creature GLB files programmatically.

## Usage

```bash
pip install -r requirements.txt
python3 creature_glb_gen.py ../../assets/creatures/models/
```

This will regenerate all 10 GLB files (`slimy.glb`, `flame_tail.glb`, ..., `bloom_tail.glb`) in the project's `assets/creatures/models/` directory.

## What it produces

Each GLB file contains:
- A mesh (per-species silhouette using UV spheres, cones, cylinders, boxes)
- A 21-bone skeleton (Root, Spine, Chest, Neck, Head, Eye_L/R, Jaw, Ear_L/R, Arm_L/R, Hand_L/R, Leg_L/R, Foot_L/R, Tail_01/02/03)
- Vertex skinning (each vertex weighted to one bone via JOINTS_0/WEIGHTS_0)
- 14 bone-based keyframe animations (idle, walk, run, jump, land, happy, sad, hungry, eat, play, sleep, discover, evolve, reaction)
- A PBR material with the species color

## Why programmatic generation?

This project does not have access to Blender or commercial 3D modeling tools. The GLB files here are real, valid glTF 2.0 binary files with rigging and bone animations — they are not Godot Placeholder primitives. A 3D artist can later replace them with hand-modeled high-quality GLB files using the same slug names and the same 14 animation names; no code changes are required for the swap.
