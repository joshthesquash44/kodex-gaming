import array
import copy
import math
import random
import pygame

pygame.mixer.pre_init(44100, -16, 1, 512)
pygame.init()

W, H = 800, 500
SCALE = 2
screen = pygame.display.set_mode((W, H))
hd = pygame.Surface((W * SCALE, H * SCALE))
pygame.display.set_caption("Super Mario HD - 200 Levels & Castle Bosses")
clock = pygame.time.Clock()
font = pygame.font.SysFont("georgia", 16, bold=True)
sfont = pygame.font.SysFont("georgia", 14 * SCALE, bold=True)
qfont = pygame.font.SysFont("georgia", 20 * SCALE, bold=True)
big = pygame.font.SysFont("georgia", 36, bold=True)

# --- PROCEDURAL AUDIO ENGINE ---
SAMPLE_RATE = 44100
music_muted = False

def make_tone(freq, dur, wave="square", vol=0.12, slide=0):
    n_samples = int(SAMPLE_RATE * dur)
    buf = array.array("h")
    phase = 0.0
    for i in range(n_samples):
        t = i / n_samples
        cur_f = freq + slide * t
        env = min(1.0, i / 150.0) * (1.0 - t * 0.7)
        if cur_f <= 0:
            val = 0.0
        elif wave == "square":
            val = 1.0 if phase < 0.5 else -1.0
        elif wave == "triangle":
            val = 4.0 * abs(phase - 0.5) - 1.0
        else:
            val = math.sin(2 * math.pi * phase)
        buf.append(int(val * 32767 * vol * env))
        phase = (phase + cur_f / SAMPLE_RATE) % 1.0
    return pygame.mixer.Sound(buffer=buf)

def build_bgm():
    notes = {
        "A3": 220.00, "B3": 246.94, "C4": 261.63, "D4": 293.66, "E4": 329.63,
        "F4": 349.23, "G4": 392.00, "A4": 440.00, "B4": 493.88, "C5": 523.25,
        "A2": 110.00, "E3": 164.81, "F3": 174.61, "G3": 196.00, "R": 0.0,
    }
    melody = [
        ("A3", 2), ("C4", 1), ("E4", 1), ("A4", 2), ("G4", 1), ("E4", 1),
        ("F4", 2), ("E4", 1), ("D4", 1), ("E4", 3), ("R", 1),
        ("C4", 2), ("D4", 1), ("E4", 1), ("G4", 2), ("F4", 1), ("D4", 1),
        ("E4", 2), ("B3", 2), ("A3", 3), ("R", 1),
    ]
    bass = [
        ("A2", 2), ("E3", 2), ("A2", 2), ("E3", 2),
        ("F3", 2), ("C4", 2), ("E3", 2), ("B3", 2),
        ("A2", 2), ("G3", 2), ("F3", 2), ("G3", 2),
        ("E3", 2), ("E3", 2), ("A2", 3), ("R", 1),
    ]
    step_dur = 0.16
    total_steps = sum(d for _, d in melody)
    total_samples = int(total_steps * step_dur * SAMPLE_RATE)
    buf = array.array("h", [0] * total_samples)

    def render_track(seq, wave, vol):
        cursor = 0
        for note, steps in seq:
            freq = notes[note]
            n_samp = int(steps * step_dur * SAMPLE_RATE)
            phase = 0.0
            for i in range(n_samp):
                if cursor + i >= total_samples:
                    break
                if freq > 0:
                    t = i / n_samp
                    env = min(1.0, i / 180.0) * (1.0 - t * 0.4)
                    v = (1.0 if phase < 0.5 else -1.0) if wave == "square" else (4.0 * abs(phase - 0.5) - 1.0)
                    sample = buf[cursor + i] + int(v * 32767 * vol * env)
                    buf[cursor + i] = max(-32768, min(32767, sample))
                    phase = (phase + freq / SAMPLE_RATE) % 1.0
            cursor += n_samp

    render_track(melody, "triangle", 0.09)
    render_track(bass, "triangle", 0.12)
    return pygame.mixer.Sound(buffer=buf)

BGM = build_bgm()
SFX_JUMP = make_tone(190, 0.14, "triangle", 0.12, slide=160)
SFX_COIN = make_tone(784, 0.14, "triangle", 0.10, slide=260)
SFX_STOMP = make_tone(130, 0.14, "triangle", 0.16, slide=-80)
SFX_BUMP = make_tone(110, 0.10, "square", 0.10, slide=-40)
SFX_HURT = make_tone(220, 0.25, "square", 0.12, slide=-150)
SFX_BOSS = make_tone(95, 0.35, "square", 0.15, slide=-45)
SFX_WONDER = make_tone(330, 0.45, "triangle", 0.15, slide=440)
SFX_WIN = make_tone(440, 0.35, "triangle", 0.14, slide=440)

BGM.play(loops=-1)
# -------------------------------

THEMES = [
    ((22, 36, 58), (74, 100, 126), (50, 46, 44), (46, 76, 52),
     (36, 50, 70), (30, 44, 52), (215, 222, 235), "rain"),
    ((56, 30, 32), (142, 84, 60), (46, 34, 32), (90, 52, 40),
     (76, 42, 40), (60, 34, 34), (235, 165, 110), "ember"),
    ((14, 24, 34), (42, 68, 82), (34, 44, 48), (44, 88, 82),
     (24, 42, 52), (20, 36, 44), (175, 210, 215), "mist"),
    ((48, 42, 36), (124, 108, 88), (68, 56, 44), (112, 92, 66),
     (76, 66, 56), (62, 54, 46), (225, 205, 170), "dust"),
    ((26, 12, 16), (92, 26, 22), (38, 26, 28), (115, 38, 26),
     (48, 18, 22), (36, 14, 18), (235, 115, 55), "ember"),
    ((12, 16, 28), (34, 46, 72), (28, 32, 44), (48, 68, 88),
     (18, 24, 42), (14, 20, 34), (205, 215, 235), "snow"),
]

TALK_LINES = ["Stay sharp.", "The relic is near.", "Watch the ledge.", "Press on.", "Hit the Axe!", "Careful."]

CHARS = [
    ("Mario", 6.0, -15.8, 0.82, (165, 34, 34), (36, 56, 115), "Wall Jump + Slam"),
    ("Luigi", 5.8, -17.5, 0.75, (38, 115, 52), (36, 56, 115), "High Leap"),
    ("Peach", 5.4, -15.5, 0.78, (178, 82, 118), (195, 162, 68), "Hold Jump: Glide"),
    ("Toad", 7.6, -15.0, 0.85, (195, 192, 185), (42, 68, 128), "Sprint"),
    ("Wario", 6.6, -15.2, 0.92, (185, 152, 38), (82, 38, 105), "Heavy Charge"),
    ("Yoshi", 6.5, -16.0, 0.80, (48, 122, 54), (165, 52, 36), "2x Jump + [E] Lash"),
]
def gen_level(idx):
    rng = random.Random(idx * 9973 + 17)
    diff = min(1.0, idx / 199.0)
    is_boss = ((idx + 1) % 10 == 0)
    plats, qblocks, pipes, coins, enemies, talkers = [], [], [], [], [], []

    if is_boss:
        lvl_w = 1040
        plats.append(pygame.Rect(0, 440, 220, 60))
        plats.append(pygame.Rect(220, 440, 560, 24))
        plats.append(pygame.Rect(780, 440, 260, 60))
        plats.append(pygame.Rect(340, 315, 130, 22))
        qblocks.append([pygame.Rect(391, 230, 28, 28), False, 0])
        talkers.append([120, 440, "Hit the Axe behind Bowser!"])
        tier = (idx + 1) // 10
        hp = 5 + tier
        boss_data = [pygame.Rect(630, 352, 68, 88), -1, 240, 750, 2.0 + diff * 1.8, hp, hp, 0, 0.0, False]
        axe_rect = pygame.Rect(830, 396, 26, 36)
        goal_rect = pygame.Rect(940, 240, 12, 200)
        return (4, lvl_w, goal_rect, plats, qblocks, pipes, coins, enemies, None, talkers, boss_data, axe_rect)

    num_plats = 12 + int(diff * 10)
    cx, cy = 220, 340
    wonder_flower = None

    for p_i in range(num_plats):
        w = max(65, rng.randint(105 - int(diff * 35), 150 - int(diff * 45)))
        p = pygame.Rect(cx, cy, w, 26)
        plats.append(p)
        if p_i == num_plats // 2:
            wonder_flower = pygame.Rect(p.centerx - 14, p.top - 42, 28, 28)
        elif rng.random() < 0.45:
            qblocks.append([pygame.Rect(p.centerx - 14, p.top - 95, 28, 28), False, 0])
        if rng.random() < 0.75:
            for co in (-22, 0, 22):
                coins.append(pygame.Rect(p.centerx + co - 8, p.top - 34, 16, 20))
        if rng.random() < (0.25 + diff * 0.55):
            etype = rng.choice(["goomba", "koopa", "hoppo"])
            spd = 2.0 + diff * 3.4
            enemies.append([
                pygame.Rect(p.x + 10, p.top - 36, 34, 36),
                rng.choice([-1, 1]), p.left + 2, p.right - 2, spd, etype,
            ])
        if p_i in (1, num_plats - 2):
            talkers.append([p.left + 16, p.top, rng.choice(TALK_LINES)])
        gap_min = w + 55 + int(diff * 25)
        gap_max = w + 110 + int(diff * 45)
        cx += rng.randint(gap_min, gap_max)
        cy = max(155, min(370, cy + rng.randint(-70, 70)))

    lvl_w = cx + 280
    pipe_step = max(290, int(430 - diff * 130))
    for px in range(380, lvl_w - 350, pipe_step):
        ph = rng.randint(55, 105)
        pipes.append(pygame.Rect(px, 440 - ph, 48, ph))

    step = max(125, int(300 - diff * 175))
    for gx in range(320, lvl_w - 280, step):
        pool = ["goomba", "koopa", "hoppo", "boo"] if idx >= 2 else ["goomba", "hoppo"]
        etype = rng.choice(pool)
        spd = 2.2 + diff * 3.6
        enemies.append([
            pygame.Rect(gx, 404, 34, 36), rng.choice([-1, 1]),
            gx - 95, gx + 95, spd, etype,
        ])

    goal_rect = pygame.Rect(lvl_w - 150, 240, 12, 200)
    return (
        (idx // 4) % len(THEMES), lvl_w, goal_rect, plats, qblocks,
        pipes, coins, enemies, wonder_flower, talkers, None, None,
    )

TOTAL = 200
LEVELS = [gen_level(i) for i in range(TOTAL)]
player = pygame.Rect(60, 356, 32, 44)
vx = vy = cam_x = coyote = jbuf = lvl = score = tick = 0
char_i = tongue_t = inv_t = wall_dir = wonder_t = seeds = 0
facing = 1
on_ground = over = won = dbl_used = is_big = pounding = is_castle = False
theme = THEMES[0]
lvl_w = 2400
goal = pygame.Rect(0, 0, 1, 1)
wflower = None
boss = None
axe = None
plats, qblocks, pipes, coins, enemies, items, sparks, talkers, fireballs = [], [], [], [], [], [], [], [], []
clouds = [
    [random.randint(0, 2800), random.randint(35, 145),
     random.uniform(0.15, 0.35), random.randint(110, 180)]
    for _ in range(14)
]
weather = [[random.randint(0, W), random.randint(0, 440), random.uniform(2.0, 5.0)] for _ in range(45)]

def clamp_col(col, delta):
    return tuple(max(0, min(255, c + delta)) for c in col)

def spawn_sparks(x, y, col, count=10):
    for _ in range(count):
        ang = random.uniform(0, math.pi * 2)
        spd = random.uniform(1.5, 5.5)
        sparks.append([x, y, math.cos(ang) * spd, math.sin(ang) * spd - 2.0, random.randint(14, 26), col])

def hd_rect(col, rect, rad=0, width=0, outline=None):
    r = pygame.Rect(
        int(rect[0] * SCALE), int(rect[1] * SCALE),
        int(rect[2] * SCALE), int(rect[3] * SCALE),
    )
    pygame.draw.rect(hd, col, r, int(width * SCALE) if width else 0, border_radius=int(rad * SCALE))
    if outline:
        pygame.draw.rect(hd, outline, r, SCALE, border_radius=int(rad * SCALE))

def hd_ellipse(col, rect, width=0, outline=None):
    r = pygame.Rect(
        int(rect[0] * SCALE), int(rect[1] * SCALE),
        int(rect[2] * SCALE), int(rect[3] * SCALE),
    )
    pygame.draw.ellipse(hd, col, r, int(width * SCALE) if width else 0)
    if outline:
        pygame.draw.ellipse(hd, outline, r, SCALE)

def hd_circle(col, pos, rad, outline=None):
    p = (int(pos[0] * SCALE), int(pos[1] * SCALE))
    rd = int(rad * SCALE)
    pygame.draw.circle(hd, col, p, rd)
    if outline:
        pygame.draw.circle(hd, outline, p, rd, SCALE)

def hd_poly(col, pts, outline=None):
    spts = [(int(x * SCALE), int(y * SCALE)) for x, y in pts]
    pygame.draw.polygon(hd, col, spts)
    if outline:
        pygame.draw.polygon(hd, outline, spts, SCALE)

def set_sz(big_state):
    global is_big
    old_b = player.bottom
    is_big = big_state
    player.height = 58 if is_big else 44
    player.bottom = old_b

def load(i):
    global theme, lvl_w, goal, plats, qblocks, pipes, coins, enemies, items, sparks, wflower, talkers
    global boss, axe, is_castle, fireballs, vx, vy, cam_x, on_ground, coyote, jbuf
    global dbl_used, tongue_t, pounding, wall_dir, wonder_t
    tid, lw, g, pl, qb, pi, co, en, wf, tk, bd, ax = LEVELS[i]
    theme, lvl_w, goal = THEMES[tid], lw, g.copy()
    plats, qblocks = copy.deepcopy(pl), copy.deepcopy(qb)
    pipes, coins, enemies = copy.deepcopy(pi), copy.deepcopy(co), copy.deepcopy(en)
    wflower = wf.copy() if wf else None
    talkers = copy.deepcopy(tk)
    boss = copy.deepcopy(bd) if bd else None
    axe = ax.copy() if ax else None
    is_castle = (bd is not None)
    items, sparks, fireballs = [], [], []
    set_sz(is_big)
    player.bottomleft = (60, 440)
    vx = vy = cam_x = coyote = jbuf = tongue_t = wall_dir = wonder_t = 0
    on_ground = dbl_used = pounding = False
def draw_char(r, ci, face, fr):
    name, _, _, _, c1, c2, _ = CHARS[ci]
    moving = abs(vx) > 0.5 and on_ground
    st = int(math.sin(fr * 0.35) * 4) if moving else 0
    bob = abs(st) // 2 if on_ground else -2
    y = r.y + bob
    d = 1 if face == 1 else -1
    ink = (14, 12, 18)
    skin = (228, 178, 142)
    skin_sh = (184, 132, 98)
    hair_dk = (52, 26, 12)

    hd_ellipse((8, 10, 16), (r.x + 2, r.bottom - 2, r.width - 4, 5))
    if wonder_t > 0:
        w_glow = (
            int(120 + 95 * math.sin(fr * 0.14)),
            int(160 + 90 * math.sin(fr * 0.14 + 2.0)),
            int(200 + 55 * math.sin(fr * 0.14 + 4.0)),
        )
        hd_ellipse(w_glow, (r.x - 4, y - 5, r.width + 8, r.height + 10), 2)

    if name == "Yoshi":
        for bx_o in (r.x + 5 + st // 2, r.right - 14 - st // 2):
            hd_rect((165, 78, 32), (bx_o, r.bottom - 9, 9, 9), 2, outline=ink)
        tx_b = r.left - 6 if face == 1 else r.right - 2
        hd_poly(c1, [(tx_b, r.bottom - 12), (tx_b + 10, r.bottom - 18), (tx_b + 10, r.bottom - 9)], outline=ink)
        for sy in (y + 9, y + 16, y + 23):
            hd_poly((185, 68, 32), [(r.centerx - 7 * d, sy - 2), (r.centerx - 12 * d, sy), (r.centerx - 7 * d, sy + 2)])
        hd_ellipse(c1, (r.x + 6, y + 14, 18, r.height - 21), outline=ink)
        hd_ellipse((222, 224, 218), (r.x + (12 if face == 1 else 7), y + 17, 10, r.height - 26))
        sx = r.x + (5 if face == 1 else 18)
        hd_ellipse(c2, (sx, y + 17, 9, 7), outline=ink)
        hd_circle(c1, (r.x + 15, y + 8), 7.5, outline=ink)
        snout_x = r.x + (15 if face == 1 else 2)
        hd_ellipse(c1, (snout_x, y + 5, 15, 10), outline=ink)
        hd_circle(clamp_col(c1, -45), (snout_x + (11 if face == 1 else 4), y + 8), 1.2)
        ex, ey = r.x + (17 if face == 1 else 15), y + 4
        hd_ellipse((240, 242, 235), (ex - 3, ey - 3.5, 6, 7), outline=ink)
        hd_circle((15, 15, 18), (ex + 1.0 * d, ey), 1.6)
        if tongue_t > 0:
            tx = r.right if face == 1 else r.left - 64
            hd_rect((195, 48, 72), (tx, y + 10, 64, 4), 2, outline=ink)
        return

    shoe_c = (42, 72, 42) if name == "Wario" else ((145, 52, 88) if name == "Peach" else (68, 36, 18))
    for sx_b, sy_b in ((r.x + 4, r.bottom - 9 + st), (r.right - 13, r.bottom - 9 - st)):
        hd_rect(shoe_c, (sx_b, sy_b, 9, 9), 2, outline=ink)
        hd_rect((28, 24, 22), (sx_b, sy_b + 6, 9, 3), 1)

    if name == "Peach":
        pts = [(r.x + 8, y + 15), (r.right - 8, y + 15), (r.right + 1, r.bottom - 6), (r.x - 1, r.bottom - 6)]
        hd_poly(c1, pts, outline=ink)
        dress_sh = [
            (r.x + 14, y + 15), (r.right - 8, y + 15),
            (r.right + 1, r.bottom - 6), (r.x + 16, r.bottom - 6),
        ]
        hd_poly(clamp_col(c1, -28), dress_sh)
        hd_circle((68, 148, 195), (r.centerx + 2 * d, y + 19), 2.0, outline=ink)
    elif name == "Toad":
        hd_rect((215, 212, 204), (r.x + 6, y + 24, 20, r.height - 32), 3, outline=ink)
        hd_rect(skin, (r.x + 8, y + 15, 16, 10), 2)
        hd_rect(c2, (r.x + 6, y + 15, 6, 10), 1, outline=ink)
        hd_rect(c2, (r.right - 12, y + 15, 6, 10), 1, outline=ink)
    else:
        bx = r.x + 4 if name == "Wario" else r.x + 6
        bw = 24 if name == "Wario" else 20
        hd_rect(c1, (bx, y + 15, bw, r.height - 28), 3, outline=ink)
        hd_rect(c2, (bx + 2, y + 20, bw - 4, r.height - 28), 2, outline=ink)
        hd_rect(clamp_col(c2, -22), (bx + bw // 2, y + 20, bw // 2 - 2, r.height - 28), 1)
        hd_circle((215, 182, 52), (bx + 5, y + 22), 1.6)
        hd_circle((215, 182, 52), (bx + bw - 5, y + 22), 1.6)

    arm_y = y + 20 - st // 2
    hd_rect(c1, (r.x + 3, y + 16, 4, 6), 1, outline=ink)
    hd_rect(c1, (r.right - 7, y + 16, 4, 6), 1, outline=ink)
    hd_circle((228, 228, 224), (r.x + 5, arm_y), 3.2, outline=ink)
    hd_circle((228, 228, 224), (r.right - 5, arm_y + st), 3.2, outline=ink)

    hd_rect(skin, (r.x + 8, y + 4, 16, 12), 4, outline=ink)
    ear_x = r.x + (9.5 if face == 1 else 22.5)
    hd_circle(skin_sh, (ear_x, y + 10), 2.2)

    if name == "Peach":
        gold = (218, 178, 68)
        hd_ellipse(gold, (r.x + 6, y + 1, 20, 12), outline=ink)
        hair_pts = [
            (r.x + (6 if face == 1 else 18), y + 9),
            (r.x + (4 if face == 1 else 22), y + 21),
            (r.x + (11 if face == 1 else 26), y + 19),
        ]
        hd_poly(gold, hair_pts, outline=ink)
        crown_pts = [
            (r.x + 11, y + 2), (r.x + 13.5, y - 3), (r.x + 16, y + 0.5),
            (r.x + 18.5, y - 3), (r.x + 21, y + 2),
        ]
        hd_poly((225, 185, 48), crown_pts, outline=ink)
    elif name == "Toad":
        hd_ellipse((228, 226, 220), (r.x + 3, y - 4, 26, 12), outline=ink)
        hd_circle((175, 36, 38), (r.x + 9, y + 2), 3.0)
        hd_circle((175, 36, 38), (r.right - 9, y + 2), 3.0)
    else:
        hd_rect(hair_dk, (r.x + (7.5 if face == 1 else 19.5), y + 7, 4.5, 5), 1)
        hd_rect(c1, (r.x + 7, y, 18, 6), 3, outline=ink)
        hd_rect(c1, (r.x + (13 if face == 1 else 3), y + 4, 16, 2.8), 1, outline=ink)

    ex, ey = r.x + (19 if face == 1 else 13), y + 8.5
    hd_rect(hair_dk, (ex - 2.5, ey - 3.0, 5, 1.4), 1)
    hd_ellipse((240, 240, 238), (ex - 2.2, ey - 1.6, 4.4, 3.4))
    hd_circle((35, 75, 125), (ex + 0.6 * d, ey), 1.4)

    nx = r.x + (23 if face == 1 else 9)
    nose_c = (195, 88, 102) if name == "Wario" else skin_sh
    hd_circle(nose_c, (nx, y + 11), 2.8 if name == "Wario" else 2.2)

    mx = r.x + (18 if face == 1 else 7)
    if name in ("Mario", "Luigi", "Wario"):
        hd_rect(hair_dk, (mx, y + 12.8, 7, 2.0), 1)

def draw_boss(b_data, fr):
    br, bdir, _, _, _, hp, max_hp, hurt_t, _, _ = b_data
    r = br.move(-cam_x, 0)
    ink = (14, 12, 18)
    st = int(math.sin(fr * 0.18) * 5)
    scale_c = (215, 75, 55) if hurt_t > 0 else (56, 128, 62)
    belly_c = (218, 182, 95)

    hd_rect(scale_c, (r.x + 8, r.bottom - 20 + st, 18, 20), 4, outline=ink)
    hd_rect(scale_c, (r.right - 26, r.bottom - 20 - st, 18, 20), 4, outline=ink)
    tail_x = r.right - 4 if bdir == -1 else r.x - 16
    hd_poly(scale_c, [(r.centerx, r.bottom - 24), (tail_x, r.bottom - 14), (r.centerx, r.bottom - 10)], outline=ink)

    shell_x = r.x + (22 if bdir == -1 else 2)
    hd_ellipse((42, 105, 48), (shell_x, r.y + 18, 44, 54), outline=ink)
    hd_ellipse((230, 225, 210), (shell_x, r.y + 18, 44, 54), 3)
    for sy_o in (r.y + 26, r.y + 42, r.y + 58):
        sp_tip = shell_x + (48 if bdir == -1 else -4)
        sp_base = shell_x + (38 if bdir == -1 else 6)
        hd_poly((235, 232, 220), [(sp_base, sy_o - 5), (sp_tip, sy_o), (sp_base, sy_o + 5)], outline=ink)

    body_x = r.x + (6 if bdir == -1 else 20)
    hd_ellipse(belly_c, (body_x, r.y + 24, 40, 46), outline=ink)

    arm_x = r.x + (4 if bdir == -1 else 44)
    hd_rect(scale_c, (arm_x, r.y + 34, 18, 12), 4, outline=ink)
    hd_rect((28, 28, 34), (arm_x + (4 if bdir == -1 else 10), r.y + 34, 5, 12), 1)

    hx = r.x + (6 if bdir == -1 else 22)
    hd_rect(scale_c, (hx, r.y + 2, 40, 26), 6, outline=ink)
    hd_ellipse((185, 42, 36), (hx + 10, r.y - 4, 20, 10), outline=ink)
    hd_poly((235, 228, 205), [(hx + 6, r.y + 6), (hx - 6, r.y - 8), (hx + 14, r.y + 4)], outline=ink)
    hd_poly((235, 228, 205), [(hx + 34, r.y + 6), (hx + 46, r.y - 8), (hx + 26, r.y + 4)], outline=ink)
    sn_x = hx + (-8 if bdir == -1 else 22)
    hd_ellipse(belly_c, (sn_x, r.y + 12, 26, 16), outline=ink)
    ex_o = hx + (8 if bdir == -1 else 26)
    hd_circle((245, 75, 45), (ex_o, r.y + 10), 3)

    bw = 76
    bx = r.centerx - bw // 2
    hd_rect((18, 20, 28), (bx, r.y - 20, bw, 8), 2, outline=ink)
    fill_w = max(0, int((bw - 2) * (hp / max_hp)))
    hd_rect((205, 42, 48), (bx + 1, r.y - 19, fill_w, 6), 1)
load(0)
running = True
while running:
    tick += 1
    cname, cspd, cjmp, cgrav, _, _, cspec = CHARS[char_i]
    inv_t = max(0, inv_t - 1)
    wonder_t = max(0, wonder_t - 1)
    w_boost = 1.25 if wonder_t > 0 else 1.0

    for e in pygame.event.get():
        if e.type == pygame.QUIT:
            running = False
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_m:
                music_muted = not music_muted
                BGM.set_volume(0.0 if music_muted else 1.0)
            if e.key in (pygame.K_SPACE, pygame.K_w, pygame.K_UP) and not over and not won:
                if on_ground or coyote > 0:
                    jbuf = 8
                elif wall_dir != 0:
                    vy, vx, wall_dir = cjmp * 0.92, -wall_dir * 7.5, 0
                    spawn_sparks(player.centerx, player.centery, (210, 220, 235), 8)
                    SFX_JUMP.play()
                elif cname == "Yoshi" and not dbl_used:
                    vy, dbl_used = cjmp * 0.9, True
                    spawn_sparks(player.centerx, player.bottom, (140, 215, 155), 8)
                    SFX_JUMP.play()
            if e.key in (pygame.K_DOWN, pygame.K_s) and not on_ground and not pounding and not over:
                pounding, vy, vx = True, 16.0, 0
            if e.key in (pygame.K_e, pygame.K_LSHIFT) and cname == "Yoshi" and tongue_t == 0:
                tongue_t = 10
                SFX_BUMP.play()
            if e.key == pygame.K_c:
                char_i = (char_i + 1) % len(CHARS)
                spawn_sparks(player.centerx, player.centery, CHARS[char_i][4], 12)
            if e.key == pygame.K_r and (over or won):
                if won:
                    lvl = score = seeds = 0
                over = won = False
                set_sz(False)
                load(lvl)
            if e.key == pygame.K_n and not won:
                over = False
                lvl += 1
                if lvl < TOTAL:
                    load(lvl)
                else:
                    won = True

    keys = pygame.key.get_pressed()
    solids = plats + pipes + [qb[0] for qb in qblocks]

    if not over and not won:
        if not pounding:
            move = (keys[pygame.K_RIGHT] or keys[pygame.K_d]) - (keys[pygame.K_LEFT] or keys[pygame.K_a])
            vx = move * cspd * w_boost
            if move != 0:
                facing = move
        coyote = 6 if on_ground else max(0, coyote - 1)
        jbuf = max(0, jbuf - 1)
        if jbuf > 0 and coyote > 0:
            vy, on_ground, coyote, jbuf = cjmp * (1.12 if wonder_t > 0 else 1.0), False, 0, 0
            spawn_sparks(player.centerx, player.bottom, (215, 220, 225), 6)
            SFX_JUMP.play()

        grav = cgrav * (0.65 if wonder_t > 0 else 1.0) * (
            0.28
            if cname == "Peach" and vy > 0 and (keys[pygame.K_SPACE] or keys[pygame.K_w] or keys[pygame.K_UP])
            else 1.0
        )
        vy = min(18.0, vy + grav)

        player.x += int(vx)
        player.left = max(0, player.left)
        wall_dir = 0
        for s in solids:
            if player.colliderect(s):
                if vx > 0:
                    player.right = s.left
                    if not on_ground and cname == "Mario":
                        wall_dir = 1
                elif vx < 0:
                    player.left = s.right
                    if not on_ground and cname == "Mario":
                        wall_dir = -1

        player.y += int(vy)
        on_ground = False
        if not is_castle and player.bottom >= 440:
            player.bottom = 440
            vy = 0
            on_ground = True
            dbl_used = False
            if pounding:
                pounding = False
                spawn_sparks(player.centerx, player.bottom, (215, 185, 130), 14)
                SFX_STOMP.play()

        for s in solids:
            if player.colliderect(s):
                if vy > 0:
                    player.bottom = s.top
                    vy = 0
                    on_ground = True
                    dbl_used = False
                    if pounding:
                        pounding = False
                        spawn_sparks(player.centerx, player.bottom, (215, 185, 130), 14)
                        SFX_STOMP.play()
                elif vy < 0:
                    player.top = s.bottom
                    vy = 0
                    SFX_BUMP.play()
                    for qb in qblocks:
                        if qb[0] == s and not qb[1]:
                            qb[1], qb[2] = True, 8
                            score += 100
                            spawn_sparks(s.centerx, s.top, (225, 195, 85), 14)
                            SFX_COIN.play()
                            if not is_big:
                                items.append(pygame.Rect(s.centerx - 12, s.top - 26, 24, 24))

        if is_castle and player.top > 455:
            over = True
            spawn_sparks(player.centerx, 450, (255, 110, 40), 25)
            SFX_HURT.play()
        if wflower and player.colliderect(wflower):
            wonder_t = 480
            score += 300
            spawn_sparks(wflower.centerx, wflower.centery, (95, 205, 235), 28)
            SFX_WONDER.play()
            wflower = None

        if wonder_t > 0 and tick % 3 == 0:
            r_col = (
                int(110 + 90 * math.sin(tick * 0.15)),
                int(150 + 80 * math.sin(tick * 0.15 + 2.1)),
                int(190 + 60 * math.sin(tick * 0.15 + 4.2)),
            )
            spawn_sparks(player.centerx, player.centery, r_col, 2)

        for c in coins[:]:
            if player.colliderect(c):
                coins.remove(c)
                score += 10
                spawn_sparks(c.centerx, c.centery, (225, 195, 85), 8)
                SFX_COIN.play()
        for it in items[:]:
            if player.colliderect(it):
                items.remove(it)
                set_sz(True)
                score += 200
                spawn_sparks(player.centerx, player.centery, (205, 75, 75), 16)
                SFX_COIN.play()

        if axe and player.colliderect(axe):
            axe = None
            SFX_BOSS.play()
            spawn_sparks(500, 440, (255, 145, 45), 35)
            plats = [p for p in plats if p.w != 560]
            fireballs.clear()
            if boss:
                boss[9] = True

        if boss:
            br, bdir, bl, bright, bspd, hp, max_hp, hurt_t, bvy, falling = boss
            boss[7] = max(0, hurt_t - 1)
            if falling:
                boss[8] += 0.7
                br.y += int(boss[8])
                if br.top > 500:
                    spawn_sparks(br.centerx, 450, (255, 120, 40), 40)
                    score += 1500
                    boss = None
            else:
                br.x += int(bdir * bspd)
                if br.left <= bl:
                    boss[1] = 1
                elif br.right >= bright:
                    boss[1] = -1
                if tick % 95 == 0 and br.bottom >= 440:
                    boss[8] = -11.5
                boss[8] += 0.65
                br.y += int(boss[8])
                if br.bottom >= 440:
                    br.bottom = 440
                    boss[8] = 0.0

                if tick % max(60, 110 - (lvl // 10) * 2) == 0:
                    aim = -1 if player.centerx < br.centerx else 1
                    boss[1] = aim
                    f_y = br.y + random.choice([18, 48])
                    f_spd = aim * (4.8 + (lvl / 200.0) * 2.5)
                    fireballs.append([pygame.Rect(br.centerx - 10, f_y, 22, 12), f_spd, 0.0])
                    SFX_BOSS.play()

                hit_boss = False
                if tongue_t > 0:
                    tx = player.right if facing == 1 else player.left - 62
                    if pygame.Rect(tx, player.y + 8, 62, 16).colliderect(br) and boss[7] == 0:
                        hit_boss = True
                if player.colliderect(br):
                    if (vy > 0 and player.bottom - vy <= br.top + 22) or pounding or (cname == "Wario" and abs(vx) > 4):
                        vy = -12.5
                        pounding = False
                        if boss[7] == 0:
                            hit_boss = True
                    elif inv_t == 0 and boss[7] == 0:
                        if is_big:
                            set_sz(False)
                            inv_t = 75
                            SFX_HURT.play()
                        else:
                            over = True
                            SFX_HURT.play()

                if hit_boss:
                    boss[5] -= 1
                    boss[7] = 28
                    score += 250
                    spawn_sparks(br.centerx, br.top + 16, (255, 140, 55), 22)
                    SFX_STOMP.play()
                    if boss[5] <= 0:
                        boss[9] = True
                        fireballs.clear()

        for fb in fireballs[:]:
            frect, fvx, fvy = fb
            frect.x += int(fvx)
            frect.y += int(fvy)
            if frect.right < 0 or frect.left > lvl_w:
                fireballs.remove(fb)
            elif player.colliderect(frect) and inv_t == 0:
                fireballs.remove(fb)
                if is_big:
                    set_sz(False)
                    inv_t = 75
                    SFX_HURT.play()
                else:
                    over = True
                    SFX_HURT.play()

        if tongue_t > 0:
            tongue_t -= 1
            tx = player.right if facing == 1 else player.left - 62
            trect = pygame.Rect(tx, player.y + 8, 62, 16)
            for en in enemies[:]:
                if trect.colliderect(en[0]):
                    enemies.remove(en)
                    score += 50
                    spawn_sparks(en[0].centerx, en[0].centery, (215, 145, 75), 12)
                    SFX_STOMP.play()

        for en in enemies[:]:
            er, ed, el, eright, espd, etype = en
            er.x += int(ed * espd)
            if er.left <= el or er.right >= eright:
                en[1] *= -1
            if player.colliderect(er):
                if (vy > 0 and player.bottom - vy <= er.top + 14) or pounding or (cname == "Wario" and abs(vx) > 4):
                    enemies.remove(en)
                    vy = -10.5 if not pounding else -6.0
                    score += 50
                    spawn_sparks(er.centerx, er.centery, (215, 175, 95), 12)
                    SFX_STOMP.play()
                elif inv_t == 0:
                    if is_big:
                        set_sz(False)
                        inv_t = 75
                        spawn_sparks(player.centerx, player.centery, (205, 85, 85), 14)
                        SFX_HURT.play()
                    else:
                        over = True
                        spawn_sparks(player.centerx, player.centery, (195, 55, 55), 20)
                        SFX_HURT.play()

        if player.colliderect(goal) and boss is None:
            SFX_WIN.play()
            score += 500
            seeds += 1
            lvl += 1
            if lvl < TOTAL:
                load(lvl)
            else:
                won = True

    cam_x = max(0, min(lvl_w - W, player.centerx - W // 3))

    # --- REALISTIC ATMOSPHERIC RENDER ---
    sky_top, sky_bot, ground_fill, grass_top, hill_far, hill_near, sun_col, w_type = theme
    if wonder_t > 0:
        shift = int(math.sin(tick * 0.08) * 45)
        sky_top = clamp_col(sky_top, shift)
        sky_bot = clamp_col(sky_bot, shift)

    for y in range(0, 440, 4):
        t = y / 440
        c = tuple(int(sky_top[i] * (1 - t) + sky_bot[i] * t) for i in range(3))
        hd_rect(c, (0, y, W, 4))

    hd_circle(clamp_col(sun_col, -45), (650, 82), 56)
    hd_circle(clamp_col(sun_col, -20), (650, 82), 38)
    hd_circle(sun_col, (650, 82), 24)

    for cl in clouds:
        cl[0] = (cl[0] - cl[2]) % (lvl_w + 200)
        cx_s = cl[0] - cam_x * 0.2
        cw = cl[3]
        hd_ellipse(clamp_col(sky_bot, -15), (cx_s, cl[1] + 5, cw, 16))
        hd_ellipse(clamp_col(sky_bot, 18), (cx_s + 8, cl[1], cw - 16, 14))

    for hx in range(-200, lvl_w + 400, 340):
        fx = hx - cam_x * 0.22
        hd_poly(hill_far, [(fx, 440), (fx + 140, 210), (fx + 210, 265), (fx + 340, 440)])
        hd_poly(clamp_col(hill_far, 22), [(fx + 140, 210), (fx + 185, 268), (fx + 140, 255), (fx + 105, 265)])

    for hx in range(-150, lvl_w + 400, 220):
        nx = hx - cam_x * 0.48
        hd_poly(hill_near, [(nx - 20, 440), (nx + 95, 325), (nx + 230, 440)])
        for tx_o in (30, 75, 130):
            hd_poly(clamp_col(grass_top, -35), [(nx + tx_o, 365), (nx + tx_o + 12, 325), (nx + tx_o + 24, 365)])
            hd_poly(clamp_col(grass_top, -25), [(nx + tx_o + 2, 348), (nx + tx_o + 12, 314), (nx + tx_o + 22, 348)])
    ink = (14, 12, 18)
    if is_castle:
        hd_rect((195, 42, 18), (0, 464, W, 36))
        for lx in range(-(int(cam_x) % 32), W + 32, 32):
            wave = math.sin(tick * 0.12 + lx * 0.1) * 3
            hd_ellipse((245, 135, 32), (lx, 460 + wave, 28, 10))
    else:
        hd_rect(ground_fill, (0, 440, W, 60))
        for gx in range(-(int(cam_x) % 48), W + 48, 48):
            hd_rect(clamp_col(ground_fill, -18), (gx, 454, 44, 18), 2, outline=ink)
            hd_rect(clamp_col(ground_fill, 10), (gx + 24, 474, 44, 18), 2, outline=ink)
        hd_rect(clamp_col(grass_top, -35), (0, 440, W, 12))
        hd_rect(grass_top, (0, 440, W, 6))

    for p in plats:
        r = p.move(-cam_x, 0)
        if is_castle and p.w == 560:
            for bx in range(r.x, r.right, 28):
                hd_rect((165, 118, 42), (bx, r.y, 26, 16), 3, outline=ink)
                hd_rect((215, 165, 65), (bx + 4, r.y + 3, 18, 4), 1)
        else:
            hd_rect(clamp_col(ground_fill, -15), (r.x, r.y + 3, r.w, r.h), 2, outline=ink)
            hd_rect(clamp_col(ground_fill, 12), r, 2, outline=ink)
            for bx in range(r.x + 20, r.right - 10, 24):
                hd_rect(clamp_col(ground_fill, -25), (bx, r.y + 6, 2, r.h - 8))
            if not is_castle:
                hd_rect(grass_top, (r.x, r.y, r.w, 6), 2, outline=ink)

    if axe:
        ar = axe.move(-cam_x, int(math.sin(tick * 0.15) * 3))
        hd_rect((135, 85, 42), (ar.centerx - 2, ar.y + 4, 4, ar.h - 4), 1, outline=ink)
        axe_pts = [
            (ar.x, ar.y + 4), (ar.right, ar.y + 8),
            (ar.right, ar.y + 20), (ar.x, ar.y + 24),
        ]
        hd_poly((235, 195, 55), axe_pts, outline=ink)

    for tx, ty, line in talkers:
        sx = tx - cam_x
        if -80 < sx < W + 80:
            hd_rect((52, 46, 42), (sx - 2, ty - 26, 4, 26), 1, outline=ink)
            hd_circle((245, 185, 75), (sx, ty - 28), 11)
            hd_rect((235, 195, 95), (sx - 4, ty - 32, 8, 8), 2, outline=ink)
            if abs(player.centerx - tx) < 160:
                bw = len(line) * 8 + 18
                hd_rect((24, 28, 38), (sx - bw // 2, ty - 60, bw, 22), 4, outline=(180, 165, 125))
                t_surf = sfont.render(line, True, (235, 228, 210))
                hd.blit(t_surf, ((sx - bw // 2 + 9) * SCALE, (ty - 56) * SCALE))

    if wflower:
        r = wflower.move(-cam_x, int(math.sin(tick * 0.12) * 4))
        hd_circle((75, 185, 225), r.center, 18 + int(math.sin(tick * 0.2) * 3))
        pts = [
            (r.centerx, r.top), (r.right, r.centery),
            (r.centerx, r.bottom), (r.left, r.centery),
        ]
        hd_poly((115, 225, 245), pts, outline=ink)
        hd_circle((235, 250, 255), r.center, 4)

    for qb in qblocks:
        if qb[2] > 0:
            qb[2] -= 1
        r = qb[0].move(-cam_x, -qb[2])
        base = (68, 66, 72) if qb[1] else (178, 134, 48)
        hd_rect(clamp_col(base, -40), (r.x, r.y + 3, r.w, r.h), 2, outline=ink)
        hd_rect(base, r, 2, outline=ink)
        if not qb[1]:
            txt = qfont.render("?", True, (245, 225, 155))
            hd.blit(txt, (r.centerx * SCALE - txt.get_width() // 2, r.centery * SCALE - txt.get_height() // 2))

    for pi in pipes:
        wobble = int(math.sin(tick * 0.15 + pi.x) * 4) if wonder_t > 0 else 0
        r = pi.move(-cam_x + wobble, 0)
        hd_rect((52, 62, 68), r, 1, outline=ink)
        hd_rect((78, 90, 98), (r.x + 6, r.y, 12, r.h))
        hd_rect((118, 132, 140), (r.x + 10, r.y, 3, r.h))
        lip = (r.x - 4, r.y, r.w + 8, 14)
        hd_rect((62, 74, 80), lip, 2, outline=ink)
        hd_rect((98, 112, 120), (lip[0] + 6, lip[1] + 2, 14, lip[3] - 4), 1)

    spin_w = max(5, int(abs(math.cos(tick * 0.12)) * 14))
    for c in coins:
        r = c.move(-cam_x, 0)
        cx_c = r.centerx - spin_w // 2
        hd_ellipse((212, 172, 52), (cx_c, r.y, spin_w, r.h), outline=ink)
        if spin_w > 7:
            hd_rect((245, 225, 135), (r.centerx - 1, r.y + 4, 2, r.h - 8))

    for it in items:
        r = it.move(-cam_x, 0)
        hd_rect((165, 145, 120), (r.x + 8, r.y + 2, 8, 5), 1, outline=ink)
        hd_circle((175, 38, 42), (r.centerx, r.centery + 2), 10, outline=ink)
        hd_circle((235, 115, 115), (r.centerx - 3, r.centery - 1), 2.5)

    for er, ed, _, _, _, etype in enemies:
        r = er.move(-cam_x, 0)
        w_step = int(math.sin(tick * 0.25 + er.x) * 3)
        if etype == "goomba":
            hd_ellipse((98, 62, 38), (r.x + 2, r.y + 4, 30, 22), outline=ink)
            hd_rect((48, 34, 24), (r.x + 5, r.bottom - 7 + w_step, 9, 7), 2, outline=ink)
            hd_rect((48, 34, 24), (r.right - 14, r.bottom - 7 - w_step, 9, 7), 2, outline=ink)
        elif etype == "koopa":
            hd_ellipse((58, 72, 78), (r.x + 3, r.y + 8, 28, 24), outline=ink)
            hd_poly((185, 185, 195), [(r.x + 8, r.y + 10), (r.x + 12, r.y + 2), (r.x + 15, r.y + 10)])
        elif etype == "hoppo":
            hd_ellipse((115, 48, 58), (r.x, r.y + 2, 34, 34), outline=ink)
        else:
            hd_ellipse((165, 175, 188), r, outline=ink)
        hd_circle((235, 65, 55), (r.x + 11 + ed, r.y + 13), 2.2)
        hd_circle((235, 65, 55), (r.x + 23 + ed, r.y + 13), 2.2)

    if boss:
        draw_boss(boss, tick)

    for frect, _, _ in fireballs:
        fr_s = frect.move(-cam_x, 0)
        hd_ellipse((245, 95, 35), fr_s)
        hd_ellipse((255, 225, 85), (fr_s.x + 4, fr_s.y + 3, fr_s.w - 8, fr_s.h - 6))

    gr = goal.move(-cam_x, 0)
    hd_rect((95, 98, 108), gr, 2, outline=ink)
    orb_c = (215, 45, 45) if boss else (95, 205, 235)
    hd_circle(orb_c, (gr.centerx, gr.top - 10), 10, outline=ink)
    flag_c = (75, 75, 85) if boss else (165, 36, 42)
    flag_pts = [(gr.right, gr.top + 8), (gr.right + 42, gr.top + 22), (gr.right, gr.top + 36)]
    hd_poly(flag_c, flag_pts, outline=ink)

    for sp in sparks[:]:
        sp[0] += sp[2]
        sp[1] += sp[3]
        sp[3] += 0.25
        sp[4] -= 1
        if sp[4] <= 0:
            sparks.remove(sp)
        else:
            hd_circle(sp[5], (sp[0] - cam_x, sp[1]), max(1.5, sp[4] * 0.16))

    if inv_t % 6 < 4:
        draw_char(player.move(-cam_x, 0), char_i, facing, tick)

    for wp in weather:
        if w_type == "ember":
            wp[1] = (wp[1] - wp[2] * 0.6) % 440
            wp[0] = (wp[0] + math.sin(tick * 0.05 + wp[1]) * 0.8) % W
            hd_circle((245, 115, 45), (wp[0], wp[1]), 1.8)
        elif w_type == "rain":
            wp[1] = (wp[1] + wp[2] * 2.2) % 440
            wp[0] = (wp[0] - 1.5) % W
            hd_rect((165, 185, 210), (wp[0], wp[1], 1.5, 8))
        elif w_type == "snow":
            wp[1] = (wp[1] + wp[2] * 0.5) % 440
            wp[0] = (wp[0] + math.sin(tick * 0.04 + wp[1]) * 0.6) % W
            hd_circle((225, 232, 245), (wp[0], wp[1]), 2.0)

    if not is_castle:
        for fgx in range(-100, lvl_w + 400, 420):
            fx = fgx - cam_x * 1.35
            hd_poly((14, 18, 22), [(fx, 500), (fx + 45, 420), (fx + 90, 500)])

    pygame.transform.smoothscale(hd, (W, H), screen)

    hud_bar = pygame.Surface((W, 34), pygame.SRCALPHA)
    hud_bar.fill((10, 12, 18, 195))
    screen.blit(hud_bar, (0, 0))
    mute_lbl = "ON" if music_muted else "OFF"
    b_tag = " [CASTLE BOSS]" if is_castle else ""
    w_tag = " [RELIC SURGE]" if wonder_t > 0 else ""
    hud_txt = (
        f"STAGE {lvl + 1}/{TOTAL}{b_tag}   RELICS: {seeds}   SCORE: {score}   {cname.upper()}{w_tag}   "
        f"[C] Hero  [N] Next  [M] Mute: {mute_lbl}"
    )
    hud = font.render(hud_txt, True, (225, 220, 205))
    screen.blit(hud, (14, 8))

    if over or won:
        end_txt = "ALL 200 STAGES CONQUERED! [R] Restart" if won else "FALLEN IN BATTLE - Press [R] to Retry"
        msg = big.render(end_txt, True, (235, 205, 125))
        screen.blit(msg, (W // 2 - msg.get_width() // 2, H // 2 - 24))

    pygame.display.flip()
    clock.tick(60)

pygame.quit()

asyncio.run(main())
