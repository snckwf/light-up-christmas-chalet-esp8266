# Light-up Christmas chalet on a log slice, with LEDs and ESP8266

> 📖 **Full article with step-by-step explanations (in Italian):**  
> **[Baita di Natale luminosa su un tronco - www.emgi.it](https://www.emgi.it/2026/12/25/baita-di-natale-luminosa-su-un-tronco/)**
>
> More electronics, Arduino, ESP32, Home Assistant and 3D printing projects at **[www.emgi.it](https://www.emgi.it)**

![Light-up Christmas chalet on a log slice](images/cover.png)

[![3D animation of the chalet turning on in the dark](images/christmas_chalet_en.gif)](video/christmas_chalet_en.mp4)

**[Watch the full 30-second 3D animation](video/christmas_chalet_en.mp4)**

A snowy log cabin, three decorated fir trees and a stone path, all sitting on a slice of log. When the room gets dark the fireplace lights up behind the windows, followed by the spotlights in the snow, the trees and the coloured lights.

It uses **100 LEDs** driven by an ESP8266. The trees are printed in green with thin walls: four white LEDs inside make each one glow, and 26 small lights come out of its branches. There is nothing to set up, the chalet turns on and off by itself.

## What it does

- **turns on by itself** after 30 seconds of darkness and off after one minute of light
- **78 coloured lights** on the trees, on two lines that alternate, crossfade, sparkle or chase each other
- **breathing trees**: each one changes brightness at its own pace
- **fireplace** with three flickering LEDs, seen through the windows
- **seven spotlights** hidden behind the rocks, changing at random
- **no WiFi** and no app needed

![The chalet by day (render)](images/day.png)

## Step-by-step guides

| Guide | English | Italian |
|---|---|---|
| Assembly | [PDF](guides/assembly_guide_en.pdf) · [HTML](guides/assembly_guide_en.html) | [PDF](guides/guida_montaggio_baita_natale.pdf) · [HTML](guides/guida_montaggio_baita_natale.html) |
| Wiring and LED map | [PDF](guides/wiring_guide_en.pdf) · [HTML](guides/wiring_guide_en.html) | [PDF](guides/guida_cablaggio_baita_natale.pdf) · [HTML](guides/guida_cablaggio_baita_natale.html) |

## Hardware

| Part | Qty | Notes |
|---|---|---|
| Wemos D1 mini (ESP8266) | 1 | on a socket |
| PCA9685 module | 1 | drives spotlights and fireplace |
| BC337 transistor | 5 | one for each LED group in the trees |
| 3 mm diffused LED | 78 | 18 red, 15 yellow, 15 green, 15 blue, 15 white |
| 5 mm white diffused LED | 12 | four per tree |
| 3 mm clear LED | 7 | spotlights: 3 yellow, 2 red, 2 white |
| 5 mm flickering LED | 3 | fireplace: red, yellow, orange |
| 330 Ω, 270 Ω, 220 Ω resistors | 33 + 35 + 27 | one per tree LED, plus 5 for the transistors |
| 10 kΩ and 1 kΩ resistors | 5 + 1 |  |
| GL5528 photoresistor | 1 | with black sleeve behind it |
| 50 kΩ trimmer | 1 | sets the light sensitivity |
| USB-C panel socket | 1 | with 5.1 kΩ resistors on CC1 and CC2 |
| KCD11 10×15 rocker switch | 1 |  |
| Polyfuse | 1 | 1.85 A hold |
| Perfboard 90×70 mm | 1 | 8 M2 self-tapping screws, PCA9685 included |
| 4-pin and 2-pin connectors | 3 + 11 | so the ground can be lifted off |
| 5 V USB-C power supply | 1 | 3 A or more |
| Cyanoacrylate and hot glue |  |  |

## 3D printing

The finished chalet is about **312×334×315 mm**. Log, ground and ring are single pieces, so you need a **bed of at least 340×340 mm**. There are 52 files, two of them test pieces, each in **a single colour**: a multi-colour printer is not needed.

| Filament | Used for | Weight |
|---|---|---|
| Brown | log, chalet, roof, tree trunks | about 344 g |
| White | ground, snow, windows, LED stems | about 258 g |
| Green | tree halves and wreath | about 200 g |
| Grey | rocks, stones, base, chimney | about 48 g |
| Light wood | ring on the log | about 23 g |

- 0.2 mm layers, 0.4 mm nozzle, PLA, 2 to 3 walls, **no supports**
- **start with the two test pieces**: they check the holes and show how much light goes through the green wall
- **measure your socket and switch** before you print the rear panel
- **4 mm brim** on roof, tree trunks, handrail snow, stones and tree halves
- light **lightning** infill for log and ground

| Plate | Time | Weight |
|---|---|---|
| Brown test piece | 14 min | 5 g |
| Green test piece | 12 min | 5 g |
| Log | 9 h 59 min | 250 g |
| Chalet, roof, trunks, panel, balcony | 3 h 55 min | 90 g |
| Ring | 1 h 08 min | 23 g |
| Snowy ground | 7 h 59 min | 179 g |
| LED stems, windows, snow | 4 h 07 min | 78 g |
| Rocks, stones, base, chimney | 2 h 25 min | 48 g |
| Tree halves and wreath | 16 h 02 min | 196 g |

Times and weights are calculated by the slicer with a Kobra 3 Max profile: about **46 hours and 870 g** in total. The 3MF file holds the nine plates.

![All printed parts, numbered](images/parts.png)

| Folder | Parts (number in the picture) |
|---|---|
| `stl/1_brown` | `balcony` (36), `chalet_walls` (37), `rear_panel` (38), `tree_rear_trunk` (39), `tree_right_trunk` (40), `tree_left_trunk` (41), `test_piece_brown` (42), `roof` (43), `log_base` (44) |
| `stl/2_light_wood` | `wood_ring` (35) |
| `stl/3_white` | `window_top` (1), `window_front_right` (2), `window_front_left` (3), `window_side_right` (4), `window_side_left` (5), `window_door` (6), `snow_chimney` (7), `snow_handrail` (8), `snow_roof_right` (9), `snow_roof_left` (10), `tree_rear_led_stem` (11), `tree_right_led_stem` (12), `tree_left_led_stem` (13), `snowy_ground` (14) |
| `stl/4_grey` | `chalet_base` (15), `chimney` (16), `stone_1` (17), `stone_2` (18), `stone_3` (19), `stone_4` (20), `stone_5` (21), `stone_6` (22), `stone_7` (23), `rock_1` (24), `rock_10` (25), `rock_11` (26), `rock_2` (27), `rock_3` (28), `rock_4` (29), `rock_5` (30), `rock_6` (31), `rock_7` (32), `rock_8` (33), `rock_9` (34) |
| `stl/5_green` | `wreath` (45), `tree_rear_front_half` (46), `tree_rear_back_half` (47), `tree_right_front_half` (48), `tree_right_back_half` (49), `tree_left_front_half` (50), `tree_left_back_half` (51), `test_piece_green` (52) |

## Assembly

1. Glue the ring to the log and mount the rear panel with socket and switch.
2. Push the photoresistor into the left side of the log, with the black sleeve behind it.
3. Screw perfboard and PCA9685 inside the log.
4. Fit the white LEDs on the stems and the coloured ones in the tree halves.
5. **Test every LED**, then glue the two halves of each tree.
6. Add spotlights, rocks and stones to the ground, then the base with the fireplace LEDs and the chalet.
7. Fit the trees, **the rear one first**.
8. Plug in the connectors, check the current and rest the ground on the log, without glue.
9. Fit the roof **last, from the front**: 70 mm back, then 9 mm down, without glue.

![Rear tree first, then left and right](images/trees_step.png)

## Wiring

![Wiring block diagram](images/wiring_diagram.png)

| D1 mini pin | Connection |
|---|---|
| D1 and D2 | SCL and SDA of the PCA9685 |
| D5 and D6 | coloured lines A and B, 39 LEDs each |
| D7, D0, D8 | white LEDs of the left, rear and right tree |
| A0 | photoresistor to 3V3, trimmer and 1 kΩ to GND |
| 5V | +5 V after switch and polyfuse |

Each BC337 has 270 Ω on the base and 10 kΩ from base to GND. The PCA9685 needs **3.3 V on VCC** and **5 V on V+**: channels 0 to 6 are the spotlights, 7 to 9 the fireplace. The resistors for these ten LEDs are already on the module.

- **One resistor per LED**: 330 Ω for red and yellow, 270 Ω for green and 3 mm white, 220 Ω for blue and 5 mm white.
- **Test the coloured LEDs before you glue** the trees: you cannot reach them afterwards.
- **Check the USB-C socket**: without the two 5.1 kΩ resistors on CC1 and CC2 many power supplies give no voltage.
- **Measure the current before you close it**: with everything on, the calculated value is about 0.95 A.
- **Never connect the D1 mini USB and the power supply together.**

Full schematic: [images/schematic.png](images/schematic.png). The [wiring guide](guides/wiring_guide_en.pdf) has the map of all 78 coloured LEDs, hole by hole.

![LED map of one tree half, from outside and from inside](images/led_map.png)

## Getting started

1. Install the **esp8266** core in the Arduino IDE. No other library is needed.
2. Take the D1 mini out of its socket and connect it to the PC.
3. Open `firmware/baita_natale/baita_natale.ino`, select **LOLIN(WEMOS) D1 R2 & mini** and upload.
4. Unplug the USB and put the board back in its socket.

The photoresistor sits in the side of the log and can also see the chalet's own LEDs. Before it decides that daylight is back, the firmware **measures with the LEDs off**, so the chalet does not switch itself off. Effects change every 20 to 40 seconds and never flash more than 3 times per second.

To set the trimmer, open the serial monitor at 115200 with the power supply disconnected and the three tree connectors unplugged. In the evening, with the light level at which the chalet should turn on, turn the trimmer until you read about 280.

| Parameter (top of the sketch) | Default | Meaning |
|---|---|---|
| `SOGLIA_BUIO` | 300 | dark threshold |
| `ISTERESI_LUCE` | 60 | hysteresis |
| `CONFERMA_BUIO_MS` / `CONFERMA_LUCE_MS` | 30000 / 60000 | wait before turning on / off, in ms |
| `ORE_MASSIME` | 0 | turn off after this many hours, 0 = no limit |
| `MAX_COLORI`, `MAX_CHIOME`, `MAX_FARETTI` | 1.00, 0.85, 1.00 | maximum brightness of coloured lights, trees, spotlights |
| `EFFETTO_MIN_MS` / `EFFETTO_MAX_MS` | 20000 / 40000 | length of each effect, in ms |

Hole sizes for socket, switch and boards are parameters at the top of `source/christmas_chalet.py` (`FORO_USB`, `FORO_INT`, `MF_FORI`, `PCA_FORI`): measure your component and adapt the parameter.

## Files

| Folder | Content |
|---|---|
| `stl/` | parts sorted by filament colour |
| `step/` | STEP files of the mechanical parts |
| `3mf/` | project with nine plates for the Kobra 3 Max |
| `source/` | parametric CadQuery source, surfaces and LED positions |
| `firmware/` | Arduino sketch for the D1 mini |
| `guides/` | guides in English and Italian |
| `images/` | renders and wiring diagrams |
| `video/` | 3D animation, English and Italian |
| `downloads/` | zip packages and a preview STL with all the parts |

Last modified: 28/12/2026

## See also

This is the second light-up scene that turns on by itself in the dark. The first is a glow-in-the-dark zen garden with a bonsai: [glow-zen-garden-bonsai-uv-led-esp8266](https://github.com/snckwf/glow-zen-garden-bonsai-uv-led-esp8266).

## License

- Code: [MIT](LICENSE)
- 3D models, diagrams and images: [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

---

**Author:** Massimiliano Sandrin - **[eMGi.it](https://www.emgi.it)** · Questions and comments below the article on the website.
