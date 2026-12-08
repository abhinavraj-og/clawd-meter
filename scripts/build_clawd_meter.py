import json
import math
import os
import struct
import zipfile
import zlib

SRC_DIR = "/data/user/0/ai.antigem/files/home/.gemini/antigravity-cli/brain/45fc7dee-77f7-40c8-8e69-7153e18a7d94/scratch/clawd_src"
OUT_DIR = "/data/user/0/ai.antigem/files/home/.gemini/antigravity-cli/brain/45fc7dee-77f7-40c8-8e69-7153e18a7d94/scratch/clawd_meter"
ZIP_PATH = "/data/user/0/ai.antigem/files/home/.gemini/antigravity-cli/brain/45fc7dee-77f7-40c8-8e69-7153e18a7d94/scratch/clawd-meter.zip"
os.makedirs(OUT_DIR, exist_ok=True)


def paeth(a, b, c):
    p = a + b - c
    pa = abs(p - a)
    pb = abs(p - b)
    pc = abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def read_rgba_png(path):
    with open(path, "rb") as f:
        data = f.read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    pos = 8
    w = h = 0
    idat = bytearray()
    while pos < len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        ctype = data[pos + 4:pos + 8]
        cdata = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if ctype == b"IHDR":
            w, h, bd, ct, comp, filt, inter = struct.unpack(">IIBBBBB", cdata)
            assert bd == 8 and ct == 6 and inter == 0
        elif ctype == b"IDAT":
            idat.extend(cdata)
        elif ctype == b"IEND":
            break
    raw = zlib.decompress(bytes(idat))
    stride = w * 4
    rows = []
    idx = 0
    prev = bytearray(stride)
    for _ in range(h):
        ftype = raw[idx]
        idx += 1
        row = bytearray(raw[idx:idx + stride])
        idx += stride
        if ftype == 1:
            for i in range(4, stride):
                row[i] = (row[i] + row[i - 4]) & 0xFF
        elif ftype == 2:
            for i in range(stride):
                row[i] = (row[i] + prev[i]) & 0xFF
        elif ftype == 3:
            for i in range(stride):
                left = row[i - 4] if i >= 4 else 0
                row[i] = (row[i] + ((left + prev[i]) >> 1)) & 0xFF
        elif ftype == 4:
            for i in range(stride):
                left = row[i - 4] if i >= 4 else 0
                up = prev[i]
                ul = prev[i - 4] if i >= 4 else 0
                row[i] = (row[i] + paeth(left, up, ul)) & 0xFF
        elif ftype != 0:
            raise ValueError(f"Unknown PNG filter {ftype}")
        rows.append(row)
        prev = row
    return w, h, rows


def write_rgba_png(path, w, h, rows):
    raw = bytearray()
    for row in rows:
        raw.append(0)
        raw.extend(row)

    def chunk(ctype, cdata):
        return (
            struct.pack(">I", len(cdata))
            + ctype
            + cdata
            + struct.pack(">I", zlib.crc32(ctype + cdata) & 0xFFFFFFFF)
        )

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    idat = zlib.compress(bytes(raw), 9)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")
        f.write(chunk(b"IHDR", ihdr))
        f.write(chunk(b"IDAT", idat))
        f.write(chunk(b"IEND", b""))


def make_canvas(w, h):
    return [bytearray(w * 4) for _ in range(h)]


def set_px(rows, x, y, rgba):
    if 0 <= y < len(rows) and 0 <= x < (len(rows[0]) // 4):
        off = x * 4
        rows[y][off:off + 4] = bytes(rgba)


def blit(dst_rows, src_rows, sx, sy, sw, sh, dx, dy):
    dh = len(dst_rows)
    dw = len(dst_rows[0]) // 4
    for row_i in range(sh):
        ty = dy + row_i
        if ty < 0 or ty >= dh:
            continue
        srow = src_rows[sy + row_i]
        drow = dst_rows[ty]
        for col_i in range(sw):
            tx = dx + col_i
            if tx < 0 or tx >= dw:
                continue
            soff = (sx + col_i) * 4
            a = srow[soff + 3]
            if a == 0:
                continue
            doff = tx * 4
            if a == 255 or drow[doff + 3] == 0:
                drow[doff:doff + 4] = srow[soff:soff + 4]
            else:
                inv = 255 - a
                drow[doff] = (srow[soff] * a + drow[doff] * inv) // 255
                drow[doff + 1] = (srow[soff + 1] * a + drow[doff + 1] * inv) // 255
                drow[doff + 2] = (srow[soff + 2] * a + drow[doff + 2] * inv) // 255
                drow[doff + 3] = min(255, a + (drow[doff + 3] * inv) // 255)


FONT = {
    "0": ["###", "#.#", "#.#", "#.#", "###"],
    "1": [".#", "##", ".#", ".#", "##"],
    "2": ["###", "..#", "###", "#..", "###"],
    "3": ["###", "..#", "###", "..#", "###"],
    "4": ["#.#", "#.#", "###", "..#", "..#"],
    "5": ["###", "#..", "###", "..#", "###"],
    "6": ["###", "#..", "###", "#.#", "###"],
    "7": ["###", "..#", "..#", ".#.", ".#."],
    "8": ["###", "#.#", "###", "#.#", "###"],
    "9": ["###", "#.#", "###", "..#", "###"],
    "%": ["#.#", "..#", ".#.", "#..", "#.#"],
    "-": ["..", "..", "##", "..", ".."],
    "!": ["#", "#", "#", ".", "#"],
    "W": ["#.#", "#.#", "###", "###", "#.#"],
    "A": [".#.", "#.#", "###", "#.#", "#.#"],
    "I": ["###", ".#.", ".#.", ".#.", "###"],
    "T": ["###", ".#.", ".#.", ".#.", ".#."],
    "E": ["###", "#..", "##.", "#..", "###"],
    "R": ["##.", "#.#", "##.", "#.#", "#.#"],
}


def text_width(txt):
    if not txt:
        return 0
    return sum(len(FONT[c][0]) for c in txt) + (len(txt) - 1)


def draw_text(rows, x, y, txt, rgba):
    cx = x
    for ch in txt:
        bmp = FONT[ch]
        for ry, line in enumerate(bmp):
            for rx, bit in enumerate(line):
                if bit == "#":
                    set_px(rows, cx + rx, y + ry, rgba)
        cx += len(bmp[0]) + 1


def draw_hud(rows, pct_done, fill_rgba, mode="pct", bar_pct=None):
    px0, py0, pw, ph = 6, 2, 38, 9
    bg = (16, 18, 24, 185)
    track = (72, 78, 94, 160)
    done_txt_color = (242, 242, 240, 255)
    rem_txt_color = (156, 163, 175, 235)

    for yy in range(py0, py0 + ph):
        for xx in range(px0, px0 + pw):
            if (xx in (px0, px0 + pw - 1)) and (yy in (py0, py0 + ph - 1)):
                continue
            set_px(rows, xx, yy, bg)

    if mode == "pct":
        left_txt = f"{pct_done}%"
        right_txt = f"-{100 - pct_done}%"
        lw = text_width(left_txt)
        rw = text_width(right_txt)
        gap = 3
        total_w = lw + gap + rw
        tx = px0 + (pw - total_w) // 2
        draw_text(rows, tx, py0 + 1, left_txt, done_txt_color)
        draw_text(rows, tx + lw + gap, py0 + 1, right_txt, rem_txt_color)
    else:
        tw = text_width(mode)
        tx = px0 + (pw - tw) // 2
        draw_text(rows, tx, py0 + 1, mode, fill_rgba)

    bx0, by0, bw = 9, py0 + 7, 32
    effective_pct = pct_done if bar_pct is None else bar_pct
    filled = round(bw * effective_pct / 100.0)
    for xx in range(bx0, bx0 + bw):
        col = fill_rgba if (xx - bx0 < filled) else track
        set_px(rows, xx, by0, col)


def draw_nerd_glyphs_thinking_pose(pose_idx, idle_rows):
    """
    Build a 50x45 frame of Genius Nerd Clawd (centered, wearing sleek nerd glasses
    with bridge-push & lens glint) surrounded by gently floating code/math glyphs
    ({}, ?, 01, pi, and a glowing lightbulb spark!).
    HUD sits cleanly at y=2..10; Clawd stands on baseline y=45.
    """
    canvas = make_canvas(50, 45)

    C = (216, 119, 86, 255)        # Clawd coral
    D = (191, 105, 77, 255)        # Clawd shade
    K = (20, 20, 19, 255)          # Glasses / eyes
    G_LENS = (236, 248, 255, 225)  # Glasses shine glint

    # Crisp nerdy glyph palette (visible on both light and dark screens)
    C_BRACES = (245, 158, 11, 255)  # Amber-gold {}
    C_BIN = (14, 165, 233, 255)     # Cyan-blue 01
    C_Q = (168, 85, 247, 255)       # Violet ?
    C_PI = (34, 197, 94, 255)       # Emerald pi
    C_BULB = (250, 204, 21, 255)    # Bright gold lightbulb
    C_BULB_RIM = (217, 119, 6, 255) # Amber lightbulb rim
    C_BULB_HI = (254, 249, 195, 255)
    C_SPARK = (148, 163, 184, 200)  # Subtle floating dust/spark

    # 1) Centered authentic Clawd (x0=13, y0=29..45 -> matches idle contentBox!)
    # Subtle 1px thinking bob on frames 2,3
    bob = 1 if pose_idx in (2, 3) else 0
    x0 = 13
    y0 = 29 + bob

    blit(canvas, idle_rows, 0, 0, 24, 16, x0, y0)
    # Keep feet anchored at baseline y=45
    if bob == 1:
        for lx in (x0 + 4, x0 + 5, x0 + 8, x0 + 9, x0 + 14, x0 + 15, x0 + 18, x0 + 19):
            set_px(canvas, lx, 44, C)

    # Clear original eyes back to coral before drawing fitted glasses + moving pupils
    for ey in (y0 + 2, y0 + 3):
        for ex in range(x0 + 6, x0 + 18):
            set_px(canvas, ex, ey, C)

    # 2) Sleek nerd glasses fitted cleanly on Clawd's face (gy = y0+1 .. y0+5)
    gy = y0 + 1
    for rx in range(x0 + 5, x0 + 11):
        set_px(canvas, rx, gy, K)
        set_px(canvas, rx, gy + 4, K)
    for rx in range(x0 + 13, x0 + 19):
        set_px(canvas, rx, gy, K)
        set_px(canvas, rx, gy + 4, K)
    for ry in range(gy + 1, gy + 4):
        set_px(canvas, x0 + 5, ry, K)
        set_px(canvas, x0 + 10, ry, K)
        set_px(canvas, x0 + 13, ry, K)
        set_px(canvas, x0 + 18, ry, K)
    # Bridge & temples
    set_px(canvas, x0 + 11, gy + 1, K)
    set_px(canvas, x0 + 12, gy + 1, K)
    set_px(canvas, x0 + 4, gy + 1, K)
    set_px(canvas, x0 + 19, gy + 1, K)

    # Pupils inside glasses looking smoothly across glyphs:
    # 0-1: up-left (at {} and ?), 2-3: up-right (at 01 and pi), 4-5: glasses-push focus, 6-7: eureka!
    if pose_idx in (0, 1):
        for py in (gy + 1, gy + 2):
            for px in (x0 + 6, x0 + 7, x0 + 14, x0 + 15):
                set_px(canvas, px, py, K)
    elif pose_idx in (2, 3):
        for py in (gy + 1, gy + 2):
            for px in (x0 + 8, x0 + 9, x0 + 16, x0 + 17):
                set_px(canvas, px, py, K)
    elif pose_idx == 4:
        # Squint + paw pushing glasses up at the bridge!
        for px in (x0 + 7, x0 + 8, x0 + 9, x0 + 15, x0 + 16, x0 + 17):
            set_px(canvas, px, gy + 2, K)
        # Cute paw reaching up to adjust bridge
        for py in range(gy + 2, gy + 6):
            set_px(canvas, x0 + 11, py, D)
            set_px(canvas, x0 + 12, py, D)
        set_px(canvas, x0 + 11, gy + 6, D)
    elif pose_idx == 5:
        for py in (gy + 2, gy + 3):
            for px in (x0 + 7, x0 + 8, x0 + 15, x0 + 16):
                set_px(canvas, px, py, K)
    else:
        # Happy eureka eyes ^_^ looking slightly up at the glowing bulb
        for px in (x0 + 7, x0 + 8, x0 + 15, x0 + 16):
            set_px(canvas, px, gy + 2, K)
        set_px(canvas, x0 + 6, gy + 3, K)
        set_px(canvas, x0 + 9, gy + 3, K)
        set_px(canvas, x0 + 14, gy + 3, K)
        set_px(canvas, x0 + 17, gy + 3, K)

    # Classic diagonal anime/nerd lens glint sweep on frames 4, 5, 6!
    if pose_idx == 4:
        set_px(canvas, x0 + 6, gy + 1, G_LENS)
        set_px(canvas, x0 + 14, gy + 1, G_LENS)
    elif pose_idx == 5:
        set_px(canvas, x0 + 7, gy + 1, G_LENS)
        set_px(canvas, x0 + 6, gy + 2, G_LENS)
        set_px(canvas, x0 + 15, gy + 1, G_LENS)
        set_px(canvas, x0 + 14, gy + 2, G_LENS)
    elif pose_idx == 6:
        set_px(canvas, x0 + 9, gy + 2, G_LENS)
        set_px(canvas, x0 + 8, gy + 3, G_LENS)
        set_px(canvas, x0 + 17, gy + 2, G_LENS)
        set_px(canvas, x0 + 16, gy + 3, G_LENS)

    # 3) Floating code/math glyphs orbiting smoothly around Clawd (below HUD y>=13)
    def draw_glyph(gx, gy_pos, rows_bmp, col):
        for r_i, r_str in enumerate(rows_bmp):
            for c_i, ch in enumerate(r_str):
                if ch == "#":
                    set_px(canvas, gx + c_i, gy_pos + r_i, col)

    G_BRACES = [
        ".##.##.",
        ".#...#.",
        "#.....#",
        ".#...#.",
        ".##.##.",
    ]
    G_Q = [
        "###",
        "..#",
        ".##",
        "...",
        ".#.",
    ]
    G_01 = [
        "###..#.",
        "#.#.##.",
        "#.#..#.",
        "#.#..#.",
        "###.###",
    ]
    G_PI = [
        "#####",
        ".#.#.",
        ".#.#.",
        ".#.#.",
        ".#..#",
    ]

    # Out-of-phase gentle floating offsets (-1, 0, +1)
    f_l = [0, -1, -1, 0, 1, 1, 0, 0][pose_idx]
    f_tl = [-1, 0, 1, 1, 0, -1, -1, 0][pose_idx]
    f_tr = [1, 1, 0, -1, -1, 0, 1, 0][pose_idx]
    f_r = [0, 1, 1, 0, -1, -1, 0, 0][pose_idx]

    draw_glyph(3, 24 + f_l, G_BRACES, C_BRACES)
    draw_glyph(12, 15 + f_tl, G_Q, C_Q)
    draw_glyph(34, 15 + f_tr, G_01, C_BIN)
    draw_glyph(41, 24 + f_r, G_PI, C_PI)

    # Center-top: subtle drifting math sparks on frames 0..5, glowing lightbulb on frames 6..7!
    if pose_idx in (6, 7):
        bx, by = 24, 15
        bulb = [
            (0, 0, C_BULB_RIM), (-1, 1, C_BULB_RIM), (0, 1, C_BULB_HI), (1, 1, C_BULB_RIM),
            (-1, 2, C_BULB_RIM), (0, 2, C_BULB), (1, 2, C_BULB_RIM),
            (0, 3, C_BULB),
            (0, 4, K),
        ]
        for dx, dy, col in bulb:
            set_px(canvas, bx + dx, by + dy, col)
        rays = [(-3, 0), (3, 0), (-2, -1), (2, -1), (0, -2)]
        if pose_idx == 7:
            rays += [(-3, 2), (3, 2)]
        for dx, dy in rays:
            set_px(canvas, bx + dx, by + dy, C_BULB if pose_idx == 6 else C_BULB_HI)
    else:
        # Floating mini orbit sparks in center-top arc
        sp_pts = [(22, 18), (24, 16), (26, 17), (25, 19), (23, 17), (24, 15)]
        sx, sy = sp_pts[pose_idx]
        set_px(canvas, sx, sy, C_BULB)
        set_px(canvas, 48 - sx if 20 <= (48 - sx) <= 28 else sx + 2, sy + 2, C_SPARK)

    return canvas


def main():
    with open(os.path.join(SRC_DIR, "pack.json")) as f:
        pack = json.load(f)

    for old_f in os.listdir(OUT_DIR):
        os.remove(os.path.join(OUT_DIR, old_f))

    sheets = {}
    for anim_name, anim in pack["animations"].items():
        sh_name = anim["sheet"]
        if sh_name not in sheets:
            sheets[sh_name] = read_rgba_png(os.path.join(SRC_DIR, sh_name))

    HUD_H = 12
    CANVAS_W = 50
    CANVAS_H = 45

    coral = (224, 128, 96, 255)
    soft_coral = (212, 148, 120, 255)
    sage = (134, 218, 166, 255)
    amber = (232, 196, 108, 255)
    soft_red = (226, 120, 120, 255)

    count_0_100 = list(range(101))
    counting_anims = {
        "thinking": (160, lambda p: sage if p == 100 else soft_coral, count_0_100),
        "working": (120, lambda p: sage if p == 100 else coral, count_0_100),
        "working_fast": (90, lambda p: sage if p == 100 else coral, count_0_100),
        "juggling": (110, lambda p: sage if p == 100 else coral, count_0_100),
        "sweeping": (140, lambda p: sage if p == 100 else coral, count_0_100),
        "race": (90, lambda p: sage if p == 100 else coral, count_0_100),
    }

    fixed_hud_specs = {
        "laptop_in": lambda idx, n: (idx, soft_coral, "pct", None),
        "attention": lambda idx, n: (100, sage, "pct", None),
        "notification": lambda idx, n: (50, amber, "WAIT", 50),
        "error": lambda idx, n: (0, soft_red, "ERR!", 100),
    }

    new_anims = {}
    for anim_name, anim in pack["animations"].items():
        sh_w, sh_h, sh_rows = sheets[anim["sheet"]]
        fw, fh = anim["frameW"], anim["frameH"]
        cols = anim["cols"]
        box = anim["box"]
        bx = int(round(box["x"]))
        by = int(round(box["y"])) + HUD_H
        frames_meta = anim["frames"]

        if anim_name in counting_anims or anim_name in fixed_hud_specs:
            is_laptop_anim = anim_name in ("laptop_in", "thinking", "working", "working_fast")

            if anim_name in counting_anims:
                step_ms, color_fn, pcts = counting_anims[anim_name]
                # Use the white laptop typing animation for thinking as well
                src_anim = pack["animations"]["working"] if anim_name == "thinking" else anim
                sh_w, sh_h, sh_rows = sheets[src_anim["sheet"]]
                fw, fh = src_anim["frameW"], src_anim["frameH"]
                cols = src_anim["cols"]
                box = src_anim["box"]
                bx = int(round(box["x"]))
                by = int(round(box["y"])) + HUD_H
                pose_seq = [fm["i"] for fm in src_anim["frames"]]
                steps = [
                    (idx, pose_seq[idx % len(pose_seq)], step_ms, pct, color_fn(pct), "pct", None)
                    for idx, pct in enumerate(pcts)
                ]
            else:
                fn = fixed_hud_specs[anim_name]
                steps = []
                for idx, fm in enumerate(frames_meta):
                    pct, fill_c, mode, bpct = fn(idx, len(frames_meta))
                    steps.append((idx, fm["i"], fm["ms"], pct, fill_c, mode, bpct))

            rendered = []
            for step_idx, src_i, ms, pct, fill_c, mode, bpct in steps:
                sc = (src_i % cols) * fw
                sr = (src_i // cols) * fh
                canvas = make_canvas(CANVAS_W, CANVAS_H)
                blit(canvas, sh_rows, sc, sr, fw, fh, bx, by)
                if is_laptop_anim:
                    for ly in range(fh):
                        cy = by + ly
                        for lx in range(fw):
                            if lx >= 22 or (ly <= 8 and lx >= 21):
                                cx = bx + lx
                                off = cx * 4
                                if tuple(canvas[cy][off:off + 4]) == (20, 20, 19, 255):
                                    col = (206, 212, 222, 255) if ly >= 21 else (248, 249, 252, 255)
                                    set_px(canvas, cx, cy, col)
                draw_hud(canvas, pct, fill_c, mode=mode, bar_pct=bpct)
                rendered.append((canvas, ms))
        else:
            rendered = None

        if rendered is not None:
            min_x, min_y, max_x, max_y = CANVAS_W, CANVAS_H, 0, 0
            for c_rows, _ in rendered:
                for yy in range(CANVAS_H):
                    row = c_rows[yy]
                    for xx in range(CANVAS_W):
                        if row[xx * 4 + 3] > 0:
                            if xx < min_x: min_x = xx
                            if xx > max_x: max_x = xx
                            if yy < min_y: min_y = yy
                            if yy > max_y: max_y = yy
            out_w = max_x - min_x + 1
            out_h = max_y - min_y + 1
            n_imgs = len(rendered)
            sheet_cols = min(n_imgs, 12)
            sheet_rows_cnt = math.ceil(n_imgs / sheet_cols)
            sheet_rows = make_canvas(out_w * sheet_cols, out_h * sheet_rows_cnt)
            out_frames = []
            for idx, (c_rows, ms) in enumerate(rendered):
                sc_x = (idx % sheet_cols) * out_w
                sc_y = (idx // sheet_cols) * out_h
                blit(sheet_rows, c_rows, min_x, min_y, out_w, out_h, sc_x, sc_y)
                out_frames.append({"i": idx, "ms": ms})
            out_sheet = f"{anim_name}.png"
            write_rgba_png(os.path.join(OUT_DIR, out_sheet), out_w * sheet_cols, out_h * sheet_rows_cnt, sheet_rows)
            new_anims[anim_name] = {
                "sheet": out_sheet,
                "frameW": out_w,
                "frameH": out_h,
                "cols": sheet_cols,
                "box": {"x": min_x, "y": min_y, "w": out_w, "h": out_h},
                "loop": anim.get("loop", True),
                "frames": out_frames,
            }
        else:
            out_sheet = f"{anim_name}.png"
            with open(os.path.join(SRC_DIR, anim["sheet"]), "rb") as sf, open(os.path.join(OUT_DIR, out_sheet), "wb") as df:
                df.write(sf.read())
            new_anims[anim_name] = {
                "sheet": out_sheet,
                "frameW": fw,
                "frameH": fh,
                "cols": cols,
                "box": {"x": box["x"], "y": box["y"] + HUD_H, "w": fw, "h": fh},
                "loop": anim.get("loop", True),
                "frames": frames_meta,
            }

    new_pack = dict(pack)
    new_pack["id"] = "clawd-meter"
    new_pack["name"] = "Clawd Meter"
    new_pack["author"] = "Abhinav Raj"
    new_pack["description"] = (
        "Clawd, the Claude Code mascot, with a minimal pixel Progress HUD counting every percentage from 0% to 100% (-100% to -0% remaining) and a white laptop."
    )
    new_pack["canvas"] = {"w": CANVAS_W, "h": CANVAS_H}
    new_pack["contentBox"] = {
        "x": pack["contentBox"]["x"],
        "y": pack["contentBox"]["y"] + HUD_H,
        "w": pack["contentBox"]["w"],
        "h": pack["contentBox"]["h"],
    }
    new_pack["anchor"] = {
        "x": pack["anchor"]["x"],
        "baseline": pack["anchor"]["baseline"] + HUD_H,
    }
    new_pack["animations"] = new_anims

    antigem = dict(pack.get("antigem", {}))
    antigem["about"] = (
        "Clawd Meter by Abhinav Raj: Claude Code pixel mascot with a minimal 0%–100% counting Progress HUD and white laptop!"
    )
    antigem["tag"] = "Claude Code HUD"
    antigem["lines"] = {
        "hello": ["Clawd Meter online!", "Ready to track 0%–100%!"],
        "name": ["I'm Clawd Meter!"],
        "tap": ["Hey there!", "*crab wiggle*", "Checking progress!"],
        "work": ["Counting up to 100%...", "Running tools...", "Making progress!"],
        "done": ["100% done! -0% left ✨", "Task complete!"],
        "waiting": ["{chat} paused — needs you!", "Waiting on you!"],
        "error": ["Hit an error! (ERR)", "Uh oh...!"],
        "wake": ["*big stretch*", "Morning! Time for ☕"],
        "grab": ["Whoa—!", "Hanging on!"],
        "dance": ["*happy sway*", "♪ Crab rave! ♪"],
        "eat": ["Fresh coffee! ☕", "Fueling up!"],
        "special": ["Sparkler time! ✨", "100% celebration!"],
        "nap": ["Zzz...", "Standby mode..."],
        "bye": ["See ya soon!"],
    }
    new_pack["antigem"] = antigem

    with open(os.path.join(OUT_DIR, "pack.json"), "w") as f:
        json.dump(new_pack, f, indent=2)

    with zipfile.ZipFile(ZIP_PATH, "w", zipfile.ZIP_DEFLATED) as zf:
        for fn in sorted(os.listdir(OUT_DIR)):
            zf.write(os.path.join(OUT_DIR, fn), arcname=fn)

    print("Wrote", ZIP_PATH, "size=", os.path.getsize(ZIP_PATH))


if __name__ == "__main__":
    main()
