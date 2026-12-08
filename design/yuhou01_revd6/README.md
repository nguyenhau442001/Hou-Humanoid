# YuHou-01 Rev.D6 — home-companion shell concept (1.74 m)

Appearance model only: the shell's look and proportions at human scale. It is **not** the engineering robot:
joints, actuators, masses and the frame stay in `hardware/mechanical/` and are not derived from these files.

| File | What |
| --- | --- |
| `concept_sheet_revd5.dc.html` | 2D concept sheet Rev.D5: front/side/back, key heights, palette, expressions, materials |
| `yuhou01.py` | build123d model of the Rev.D6 shell (68 parts, 1740 mm tall) |
| `render.py` | Cycles draft render: matte shell, powder-coated navy joints, 2.5D cover glass, studio light |
| `renders/` | Draft renders, 3/4 front and 3/4 back (48 samples) |

## Design decisions (Rev.D5 → D6)

- YuHou-00 DNA kept: white matte shell, navy face/joints/soles, orange accents, head about 1/6 of the height.
- Head: one smooth loft from the flat face to a rounded nape (no envelope creases), tilted 3° forward.
- Ears: white pods with a thin recessed orange mic stripe; no top or rear vents.
- Orange only on the ear stripes, a thin ring around the knee caps and the VN flag (outer-front of the left upper arm).
- Back: tool-less battery hatch with a 1.2 mm panel gap, magnetic accessory rail, hidden handle with a frosted
  "breathing" status LED; charging moved to magnetic contacts under the soles (floor dock).
- Home safety: 1.2 mm U panel lines, TPU bumpers on the soles and hips, slimmer 364 mm torso.

## Rebuild

```bash
cad run yuhou01.py                                  # prints the model id
cad model export <id> scene.glb --tolerance 0.2 --angle 8
cad run render.py front 48                          # or: back 48
```

## Open items

- Spine curvature needs a chest/abdomen split (a structural change, not a shell edit).
- The magnetic rail only breaks the surface for a short length; it should follow the back's curvature.
- Joint covers are not yet checked at full flexion (the shell has no joints).
