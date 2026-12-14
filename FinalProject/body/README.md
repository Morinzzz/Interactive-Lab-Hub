# MIMO body (3D print)

The 7 inch HDMI monitor is MIMO's face.
- **Monitor:** stands in a holder on the head, leaning back on two posts. A bar on top of the posts holds it in and carries the light sensor.
- **Head:** rolls on printed rollers on the base. The 9 g servo inside the base turns it left and right, and two printed pins lock it onto the base.
- **Pi:** sits right behind MIMO.

**Everything is printed. The only other parts are the ones in the class kit.**

![MIMO](renders/1_mimo.png)

## What you need

Print these 7 files. Each one is in `stl/` and also in `3mf/` as a .3mf (same shape, already sitting on the bed the right way up). Use whichever your slicer likes.

**Bambu Lab X1 Carbon:** `gcode_3mf_x1c/` has all 7 already sliced as `.gcode.3mf` (0.4 mm nozzle, Textured PEI plate, Bambu PLA Basic, the settings below). Send them straight to the printer. About 10 h 45 min and 565 g in total. The head file has supports turned on (see below). They were sliced with OrcaSlicer 2.5.2 using Bambu Studio's own X1C printer, process and filament profiles, because Bambu Studio 2.03's command line crashes. For PLA on the X1C, open the front door or take off the top glass, as Bambu recommends.

| File | What it is |
|---|---|
| `stl/base.stl` | Base. The servo goes in from below. |
| `stl/head.stl` | Holds the monitor. Rolls on the base and turns. Has 2 posts, and a hook at the back for cables. |
| `stl/top_bar.stl` | Goes on top of the posts. Holds the monitor in and holds the light sensor. |
| `stl/coupler.stl` | Sits on the servo horn. Its 2 pins turn the head. |
| `stl/roller_cage.stl` | Ring that keeps the rollers spaced out |
| `stl/small_parts.stl` | 12 rollers (10 plus 2 spare), 2 lock pins for the head, 2 long pins that hold the servo, 4 horn pegs (only for the servo's metal horn) |
| `stl/horn_set.stl` | Printed servo horns, in case the servo's own horn is lost: 6 hole sizes (1 to 6 notches), 2 of each |

From the class kit:
- the 7" monitor and its cables
- Raspberry Pi 5 and its power supply
- Servo pHAT
- the 9 g servo (if its horn is lost, use the printed horn set)
- APDS-9960 sensor
- the 500 mm Qwiic cable
- the micro HDMI cable

Also a small Phillips screwdriver (PH0 or PH1) from the lab. Nothing else to buy.

## How it works

![Cut in half](renders/5_cut_in_half.png)

- **Rolling:** the head rolls on 10 printed rollers in a groove around the base's collar. Rolling takes far less force than sliding, so the small servo turns it easily and no grease is needed.
- **Turning:** the coupler sits on the servo horn. Its 2 pins, front and back, poke up into 2 slots under the head.
  - The pair turns the head without pushing it sideways.
  - The slots run outward from the middle, so the head still turns smoothly if the servo isn't perfectly centered.
- **Servo:** two long printed pins slide in from the side of the base, under the servo's tabs, and hold it up. No screws needed.
- **Lock pins:** two lock pins slide into the back of the head and pass under a ledge on the collar. The head can turn but can't lift or tip off.
- **Monitor:**
  - It sits in the holder and leans back on the two posts under its own weight. The front lip, the posts, and the top bar's lip hold it from all sides.
  - It doesn't need to be a snug fit, so any thickness from 8.5 to 12 mm works.

## Sizes it was designed around

We couldn't measure the parts, so the sizes come from store listings and datasheets.
Since those don't all agree, every fit works over a range. `mimo_body.py` checks the
smallest and largest size of each.

| Part | Size from listings | The design works for |
|---|---|---|
| HMTECH 7" monitor | 165.1 x 103.9 x 9.9 mm, about 0.48 kg | 162 to 170.5 mm wide, 8.5 to 12 mm thick, 101.5 to 106 mm tall |
| Kit servo (DFRobot SER0048, SG90 size) | 22.9 x 12.2 x 28.5 mm, round metal horn with M3 holes | bodies up to 23.1 x 13 mm, tabs up to 33 mm, screw holes 27.4 to 28.4 mm apart, horn 2 mm higher or lower than expected, round metal horn or plastic arm horn |
| APDS-9960 board | 1.0 x 0.7 inch (25.4 x 17.8 mm) | pocket with small ribs that grip the board |
| Servo shaft (for the printed horn) | 21 teeth, about 4.6 to 4.9 mm across (makers differ); sticks out about 3.5 mm above the case (SG90 datasheet: 32 mm to the shaft top, 28.5 mm to the case top) | 6 hole sizes, 4.25 to 5.00 mm, cover shafts 4.5 to 5.0 mm on printers that print holes up to 0.3 mm small; the horn stops on the shaft top, so it can't touch the servo if the shaft sticks out at least 3 mm |

## Before you print

1. **Check the monitor:**
   - Take off its stand.
   - It should be no thicker than 12 mm.
   - No port or button should be:
     - on the bottom edge
     - in the lowest 10 mm of the left or right side
     - behind the posts: 56 to 68 mm left and right of the middle, on the back
     - on the top edge, which the top bar covers, or in the top 7 mm of the front glass, which its lip covers
   - If one is, turn the monitor upside down. The picture can be flipped in the Pi's display settings.
2. **Check the servo bag:** a round metal horn, or a plastic arm horn? If the horn is lost, print `horn_set.stl`. Screws aren't needed.
3. **Print `small_parts.stl`, `coupler.stl` and (if needed) `horn_set.stl` first.** They're quick, and they show whether your printer gets small parts right.
   - **Metal horn:** the pegs should drop through the coupler's slots into two opposite holes in the horn.
   - **Plastic arm horn:** the arm should fit in the groove under the coupler.

## Print settings

- PLA, 0.2 mm layers, 3 walls. Supports off, except for the head.
- Every sideways hole has a pointed top, and every ledge is sloped, so nothing prints over air where a part has to slide. (The first base printed with flat-topped holes, and loose strands blocked the servo pin holes.)
- Infill:
  - **Base: 40%.** The weight keeps MIMO steady.
  - Everything else: 15%.
- **Head:**
  - Add a 5 mm brim. The file is turned 45 degrees so it fits a 180 mm printer, and it is 150 mm tall.
  - Turn supports on, **build plate only**. They only fill the round hole underneath, under its flat ceiling. Pull them out after printing.
- **Small parts:** print slowly so the rollers come out round. Turn on your slicer's minimum layer time or slow-down-for-small-layers setting.
- **Horn set:** 100% infill, print slowly, and don't scale it. It's already turned top face down.

## Wiring and power

![Cables](renders/3_cables_from_behind.png)

| Cable | From | To | Notes |
|---|---|---|---|
| Micro HDMI cable (kit) | Pi's HDMI 0 port, next to the USB-C power | monitor | |
| Monitor's USB cable | Pi USB-A port | monitor power port | The Pi's official 27 W supply gives enough power for this. |
| Qwiic cable, 500 mm (kit) | sensor | Servo pHAT Qwiic port | |
| Servo cable | servo | Servo pHAT channel 0 | Brown or black wire to GND. Plug it in **before** turning the Pi on. About 7 cm of it stays inside the base, so the Pi has to sit right behind MIMO. |
| 5 V USB-C power supply | wall | Servo pHAT's USB-C port | Powers the servo (see below). |
| Pi power supply (kit) | wall | Pi | |

**Servo power:** the Mini PiTFT sits on the Pi's pins, so the Servo pHAT is connected by the
Qwiic cable. Then the servo gets power only from the pHAT's own USB-C port, so plug a 5 V
USB-C supply into it. (If the pHAT ever sits on the Pi's pins instead, it runs the servo
from the Pi and its USB-C port can stay empty.)

## Center the servo (before the horn goes on)

With the servo plugged into channel 0, the pHAT powered, I2C turned on, and MIMO not
running, run this on the Pi:

```bash
cd ~/Interactive-Lab-Hub/"Final Project" && .venv/bin/python -c "from mimo.head import ServoHead; ServoHead().open()"
```

It prints `Servo: channel 0, center 100`. It uses MIMO's own head code (`mimo/head.py`),
so the servo goes to the same center MIMO turns around (position 100 of 180), and the servo
board is set up the way MIMO sets it up. A plain `pi_servo_hat` command centers at a
different spot and may not move this servo at all. The servo stays there after the command
ends, so leave it plugged in while you put the horn on. You can't center this servo by
hand, because it has no end stops.

## Putting it together

![How it goes together](renders/4_how_it_goes_together.png)

1. **Servo into the base:**
   - Turn the base upside down and rest it on something round, like a mug, because it rocks on the collar.
   - The **front** of the base is the side away from the cable notch.
   - Push the servo up into its pocket with its **shaft and cable end toward the front**, until the tabs touch the ledge.
   - Hold it there and slide the 2 long servo pins all the way in through the 2 small holes in the left side of the base. They pass under the servo's tabs and snap in at the end.
   - Lay the cable in the groove: it goes toward the side, then to the back.
   - Turn the base back over. If the servo bag has small screws, you can also screw the tabs in, but you don't need to.
2. **Center the servo** (see above).
3. **Horn:** put the horn on the shaft with its holes as close to left and right as the teeth allow. Screw in its center screw.
   - **Printed horn** (if the servo's horn is lost): the hole is a bit smaller than the shaft, so the shaft's metal teeth cut their own grooves.
     - Always press on the middle of the horn with the screwdriver handle, straight down. A tilted horn can feel tight when it isn't.
     - Start with the 1-notch horn (biggest hole), arm left and right. If it slides down with hardly any push, pull it off and try 2 notches, then 3, and so on.
     - The first one that grips: pull it off too, and press on the next size (one more notch). Keep that one. Press until it stops.
     - If it won't go all the way down, pull it down with the center screw, or use the spare of the size that first gripped.
     - Check: with the servo powered and centered, twist the arm gently and let go. It should spring back. If it stays moved, it's slipping: use the next size.
     - Press each horn on only once (each size has a spare).
4. **Coupler:** set it on the horn with its **2 pins front and back**. Its middle hole goes over the horn's center screw.
   - **Metal horn:** turn the coupler a little until two opposite horn holes show through its slots. Push a printed peg through each slot into the hole. It's fine if the coupler ends up a bit crooked; the code's center setting fixes that.
   - **Plastic arm horn or printed horn:** the arm sits in the groove underneath. No pegs needed.
5. **Rollers:**
   - Put the roller ring in the groove around the collar.
   - Lay one roller in each of its 10 pockets, on its side and pointing out from the middle like a spoke.

   ![Rollers](renders/7_rollers.png)
6. **Head:**
   - Hold the head facing forward and centered, and lower it over the collar.
   - Turn it slowly left and right until it drops the last 8 mm or so. That means the pins found their slots.
   - It should sit level on the rollers.
   - Slide the 2 short lock pins all the way into the 2 small holes at the bottom of the back of the head, until they snap in.
   - Each lock pin fits only one hole: sloped edge on top, facing the middle. If one won't slide in, try the other pin.
7. **Monitor:**
   - Hold the head still with one hand, so the twist doesn't go into the servo.
   - Lower the monitor's bottom edge into the holder in front of the posts, then tilt it back against the posts.
8. **Top bar:**
   - Press the APDS-9960 into the pocket on top of the bar, sensor chip up, with its plugs toward the sides. The small ribs hold it.
   - Plug in the Qwiic cable from the side.
   - Push the bar down onto the pegs on top of the two posts, with its lip in front of the screen.
9. **Cables:**
   - Run the sensor and monitor cables down the back between the posts.
   - Push them one at a time through the 8 mm opening into the hook.
   - Lay them into the notch at the back of the base. Leave about 3 cm of slack between the hook and the notch, with that loop up off the top of the base.

## Using it

- **The code should:**
  - start with the head in the middle and finish there
  - turn it slowly, 1 to 2 degrees every 20 ms
  - never turn more than 40 degrees each way (check the real angle by eye the first time, since the library's default pulse settings don't use this servo's full range)
  - have a center setting, to fix a slightly crooked coupler
- **Petting and poking:** do it from the top. Wave above the sensor, or tap the top bar downward. Don't push the screen itself.
- **Carrying:** unplug the cables, then carry MIMO by the base with your other hand on the monitor. The top bar lifts off if you tip MIMO over.
- **Taking the head off:** pull out the two lock pins at the back, then lift.

## If something doesn't fit

| Problem | Fix |
|---|---|
| Head doesn't drop onto the base | Make sure the lock pins are out and all the support is out of the hole underneath. Scrape the inside of the round hole with the screwdriver blade. |
| A lock pin won't slide in | Use the other pin. Each one fits only its own side, sloped edge on top facing the middle. |
| Head rocks or isn't level | A roller is standing up or out of its pocket. Lift the head and lay it down. |
| Head turns stiffly or jerks | Lift the head and check the rollers sit in their pockets. Scrape off any blobs on the rollers or in the groove. Use the 2 spare rollers if one is badly out of round. |
| A pin is too tight | Scrape its sides with the screwdriver blade. Pins should slide in by hand. |
| Pegs are too tight for the metal horn | Scrape the thin end. Loose is fine; they only need to push sideways. |
| Every printed horn slides on easily, even 6 notches | Use the 6-notch spare with the center screw. Or lower `HORN_HOLES` in `mimo_body.py` by 0.3 and print the set again. |
| Printed horn went on tilted | Lever it off and press on the spare of the same size, straight down. |
| Sensor board is loose in its pocket | It still stays put as long as the cable isn't pulled. Route the cable down the back so it isn't. |
| Top bar doesn't go on | Scrape the pegs on the posts a little. |
| A gap between the monitor and the lips | That's normal. The monitor leans on the posts, and the lips only stop it from falling forward. |

## Changing the design

All the sizes are at the top of `mimo_body.py`. To make new files:

```bash
pip install manifold3d numpy pillow
python mimo_body.py
```

It checks the following, using the smallest and largest sizes:
- the servo, horn, and coupler: metal and arm horns, 2 mm higher or lower, and up to 1 mm off center
- the printed horn: that one of its 6 holes fits each shaft size and printer, that it never touches the servo or the base, that the coupler sits on it, and how much slack it adds
- that the servo pins hold the servo up
- how much the head can wobble on its drive, and the thinnest walls of the coupler and the roller ring
- the rollers, cage, and head turned 40 degrees each way
- that the lock pins catch the ledge
- monitors of different widths, thicknesses, and heights, both in place and going in
- that the top bar sits on the posts
- that each part is one solid piece
- that nothing prints over air where a part has to slide: every downward-facing surface is either 45 degrees or steeper, a short span (4 mm or less), or one of two named exceptions (the head's inner ceiling, printed on support; the coupler's 8 mm groove)
- that a lock pin put in upside down or on the wrong side won't go in

## Sources

- HMTECH 7" monitor listings: [Amazon B09MFNLRQQ](https://www.amazon.com/HMTECH-Raspberry-Pi-Monitor-Non-Touch/dp/B09MFNLRQQ), [Amazon B0C6963887](https://www.amazon.com/HMTECH-Raspberry-800x480-Dual-Speaker-Non-Touch/dp/B0C6963887), [eBay 640x480 with stand](https://www.ebay.com/itm/387793433783)
- Kit servo: [DFRobot SER0048, 9g Servo for Maqueen Mechanic](https://littlebirdelectronics.com.au/products/9g-servo-for-maqueen-mechanic)
- SG90 sizes: [M5Stack SG90](https://docs.m5stack.com/en/accessory/SG90_Servo), [SG90 datasheet](https://www.friendlywire.com/projects/ne555-servo-safe/SG90-datasheet.pdf)
- Servo pHAT: [SparkFun Pi Servo pHAT v2 guide](https://www.digikey.com/en/maker/tutorials/2026/pi-servo-phat-v2-hookup-guide)
- APDS-9960 board: [Pimoroni listing](https://shop.pimoroni.com/products/adafruit-apds9960-proximity-light-rgb-and-gesture-sensor)
