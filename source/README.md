# Source

`christmas_chalet.py` builds every STL and STEP file. It needs Python with numpy, trimesh, manifold3d and CadQuery. If CadQuery is in another Python, set the `CQ_PY` environment variable to that interpreter.

```
python christmas_chalet.py            # everything
python christmas_chalet.py provini    # only the two test pieces
```

The parameters are at the top of the file, with Italian comments. File names are Italian too: the English names in `stl/` follow the numbers in the main README. `superfici_blender.npz` holds the organic surfaces (bark, ground, rocks, trees), `led.json` the LED positions, `led_map.json` the numbered LED map.
