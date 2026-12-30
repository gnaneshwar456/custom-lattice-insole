# Custom lattice insole

Turns a **foot scan** and the **size of the shoe's own insole** into a lattice insole you can 3D print, then checks whether it fits the shoe.

![Finished insole](images/hero.jpg)

> **Status: prototype.** The design has not been printed or worn yet. The shoe in this example is a typical EU 36 safety work shoe with placeholder sizes, not a real model.
>
> **Coming next:** stay tuned for Rhino/Grasshopper integration for easy customization.

## What it does

- Takes the **outline from the shoe** and the **top surface from the foot**, including the arch and a heel cup
- Fills the insole with a **gyroid lattice**: thin walls under the heel and ball (softer), thick walls under the arch (firmer)
- Adds a solid rim, side windows, a honeycomb bottom and a separate top cover with air holes
- Runs an **automatic fit check** and marks each line `OK` or `CHANGE`

| Heel | Underside |
|---|---|
| ![Heel](images/heel.jpg) | ![Underside](images/under.jpg) |

## Run it

You need Python 3.10 or newer.

```
pip install -r requirements.txt
python insole_for_shoe.py
```

It takes well under a minute on a normal computer. The results are in the `output` folder:

| File | What it is |
|---|---|
| `insole_lattice.stl` | The insole (over 100 MB at the default detail) |
| `insole_cover.stl` | The top cover |
| `insole_shape.stl` | The plain solid shape, for other CAD tools |
| `fit_check.png` | Drawing of the insole inside the shoe |
| `foot_in_shoe.stl`, `shoe_inside.stl` | The foot and the shoe, to look at |

## Use your own foot and shoe

Everything you change is at the top of `insole_for_shoe.py`.

1. **Foot:** replace `foot_scan.obj` with your scan and set `FOOT_LENGTH` to the real heel-to-toe length in mm. The scan must be a left foot with the toes pointing to -X, the big toe towards +Y and up as +Z.
2. **Shoe:** take out the shoe's own insole. Set `SHOE_LENGTH`, then either fill in the `STATIONS` table with its widths, or set `SHOE_PHOTO` to a photo of the insole, dark on white paper, toes up.
3. **Thickness:** set `OLD_HEEL`, `OLD_BALL` and `OLD_TOE` to the thickness of the shoe's own insole.
4. Run the script and change the numbers until every line says `OK`.

Other useful settings: `ARCH_FILL` (arch height), `HEEL_CUP`, the four `WALL_...` values (thinner is softer), `CELL` (lattice size) and `VOX` (detail; a bigger number gives smaller files).

## The fit check

```
FIT CHECK: Safety work shoe with toe cap, EU 36 (placeholder sizes)
  OK     Toe room in front of the foot             11.1 mm   (wanted 8 to 16)
  OK     Smallest gap between insole and shoe       0.0 mm   (wanted 0 to 3)
  OK     Foot raised at the heel                    2.3 mm   (wanted -1 to 3)
  OK     Foot raised at the ball                    1.5 mm   (wanted -1 to 2)
  OK     Height added under the toe cap            -0.2 mm   (wanted -3 to 0)
  OK     Foot wider than the insole at the ball     5.1 mm   (wanted -5 to 8)
```

![Fit check](images/fit_check.png)

The wanted ranges are rules of thumb, not values from a standard. The shape of the shoe's side walls is an assumption.

## How it works

1. Load the scan, scale it to the real foot length and centre it in the shoe
2. Read the sole as a height map, one height per grid point
3. Build the top surface from simple parts: base thickness, heel cup, arch and rim
4. Curve the underside so it clears the corners of the shoe
5. Set the lattice wall thickness for each zone
6. Describe the insole as a distance field, combine the parts with `min` and `max`, and mesh it with marching cubes

## Pictures in Blender (optional)

`blender_scene.py` puts the parts into a Blender file with materials, lights and a camera. It was tested with Blender 5.1. Run `insole_for_shoe.py` first, then:

```
blender --background --python blender_scene.py -- save
```

## Safety

**Not a medical device and not approved safety equipment.** Certified safety shoes may only be used with insoles that were tested with that shoe.
