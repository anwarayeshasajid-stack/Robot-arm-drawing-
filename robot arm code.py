from pymycobot.mycobot import MyCobot
import time
import json
import argparse
import head

# ---------------------------------------------------------------------------
# Robot + drawing-surface configuration - tune these for your setup
# ---------------------------------------------------------------------------
PORT = '/dev/ttyAMA0'
BAUD = 1000000

# Fixed pen orientation, same as the straight-line ("zhixian") example.
RX, RY, RZ = 0, 180, 180

# Robot-space rectangle the image gets mapped onto (mm).
ORIGIN_X = 180          # robot X for image row 0   (top of the drawing)
ORIGIN_Y = 100           # robot Y for image column 0 (left edge of the drawing)
DRAW_DEPTH_MM = 120      # image height maps into this many mm along X
DRAW_WIDTH_MM = 120     # image width maps into this many mm along Y
FLIP_Y = True             # flip left/right if the drawing comes out mirrored

PEN_DOWN_Z = 140          # Z where the pen touches the paper
PEN_UP_Z = 180             # Z where the pen is lifted clear of the paper

TRAVEL_SPEED = 40          # speed for pen-up repositioning moves
DRAW_SPEED = 20             # speed for pen-down drawing moves
MODE = 1

SETTLE_UP = 0.4
SETTLE_DOWN = 0.3
SETTLE_DRAW = 0.5


def pixel_to_robot(px, py, width, height):
    """Map a pixel coordinate from the drawing-path JSON to a robot coord."""
    x = ORIGIN_X + (py / height) * DRAW_DEPTH_MM
    y_frac = px / width
    if FLIP_Y:
        y_frac = 1 - y_frac
    y = ORIGIN_Y + y_frac * DRAW_WIDTH_MM
    return [x, y, PEN_DOWN_Z, RX, RY, RZ]


def lift(coords):
    up = coords[:]
    up[2] = PEN_UP_Z
    return up


def draw_path(mc, drawing, stride=1):
    width = drawing["width"]
    height = drawing["height"]
    strokes = drawing["strokes"][::stride]
    total = len(drawing["strokes"])
    print("Drawing {0} strokes (of {1} total)".format(len(strokes), total))

    last_end = None
    for i, stroke in enumerate(strokes):
        if len(stroke) < 2:
            continue
        (px0, py0), (px1, py1) = stroke[0], stroke[-1]
        start = pixel_to_robot(px0, py0, width, height)
        end = pixel_to_robot(px1, py1, width, height)

        mc.send_coords(lift(start), TRAVEL_SPEED, MODE)
        time.sleep(SETTLE_UP)
        mc.send_coords(start, DRAW_SPEED, MODE)
        time.sleep(SETTLE_DOWN)
        mc.send_coords(end, DRAW_SPEED, MODE)
        time.sleep(SETTLE_DRAW)
        last_end = end

        if i % 50 == 0:
            print("  stroke {0}/{1}".format(i, len(strokes)))

    if last_end is not None:
        mc.send_coords(lift(last_end), TRAVEL_SPEED, MODE)
        time.sleep(1)


def main():
    parser = argparse.ArgumentParser(description="Draw a Tadpole_Draw figure with the MyCobot arm")
    parser.add_argument("json_path", help="Path to a figure_*.json drawing path from the tadpole pipeline")
    parser.add_argument("--stride", type=int, default=1,
                         help="Use every Nth stroke to speed things up (figures can have 500-1000+ strokes)")
    args = parser.parse_args()

    with open(args.json_path) as f:
        drawing = json.load(f)

    mc = MyCobot(PORT, BAUD)
    head.initialize()

    home = [ORIGIN_X, ORIGIN_Y, PEN_UP_Z, RX, RY, RZ]
    print("home", home)
    mc.send_coords(home, TRAVEL_SPEED, MODE)
    time.sleep(3)

    draw_path(mc, drawing, stride=args.stride)

    print("end draw_tadpole.py")
    head.close()


if __name__ == "__main__":
    main()
