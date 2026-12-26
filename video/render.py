#!/usr/bin/env python3
"""Gateman demo film — cinematic frame renderer. 1280x720 @ 24fps."""
import math, os, random, subprocess
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1280, 720, 24
INK = (26, 18, 11); CREAM = (253, 246, 236); TERRA = (180, 85, 45)
AMBER = (232, 147, 60); DARKSKY = (13, 16, 32)
OUT = os.path.join(os.path.dirname(__file__), 'frames')
SC = os.path.join(os.path.dirname(__file__), 'scenes')

FB = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
FR = '/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf'
FI = '/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf'
def font(path, size): return ImageFont.truetype(path, size)

def lerp(a, b, t): return a + (b - a) * t
def ease(t): return t * t * (3 - 2 * t)
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))

def fadein(t, start, dur): return clamp((t - start) / dur)

def draw_center(draw, y, text, fnt, fill, spacing=0):
    bbox = draw.textbbox((0, 0), text, font=fnt)
    w = bbox[2] - bbox[0]
    draw.text(((W - w) / 2, y), text, font=fnt, fill=fill)

def alpha_compose(base, overlay, alpha):
    overlay = overlay.copy()
    a = overlay.getchannel('A').point(lambda v: int(v * clamp(alpha)))
    overlay.putalpha(a)
    base.alpha_composite(overlay)

def stars_layer(seed=7, n=130):
    random.seed(seed)
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for _ in range(n):
        x, y = random.randint(0, W), random.randint(0, int(H * 0.62))
        r = random.choice([1, 1, 1, 2])
        b = random.randint(120, 255)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(b, b, b, 255))
    return layer

def radial_glow(cx, cy, radius, color, intensity=1.0):
    glow = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(glow)
    steps = 26
    for i in range(steps, 0, -1):
        r = radius * i / steps
        a = int(60 * intensity * (1 - i / steps) ** 1.6)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color + (a,))
    return glow.filter(ImageFilter.GaussianBlur(18))

def lantern_draw(size=120):
    """small flat lantern as RGBA image"""
    s = size
    img = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = s // 2
    d.rectangle([cx - s * 0.06, s * 0.02, cx + s * 0.06, s * 0.1], fill=(60, 40, 30, 255))  # hanger
    d.rectangle([cx - s * 0.22, s * 0.1, cx + s * 0.22, s * 0.2], fill=(90, 50, 35, 255))  # cap
    body = [cx - s * 0.34, s * 0.2, cx + s * 0.34, s * 0.78]
    d.rounded_rectangle(body, radius=s * 0.18, fill=(215, 92, 44, 255))  # body
    inner = [cx - s * 0.2, s * 0.32, cx + s * 0.2, s * 0.66]
    d.rounded_rectangle(inner, radius=s * 0.12, fill=(246, 178, 86, 255))  # glow core
    d.rectangle([cx - s * 0.2, s * 0.78, cx + s * 0.2, s * 0.86], fill=(90, 50, 35, 255))  # base
    return img

def text_layer(lines):
    """lines: list of (text, font, color, center_y)"""
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for text, fnt, color, cy in lines:
        draw_center(d, cy, text, fnt, color + (255,))
    return layer

# ---------- SCENES ----------

def scene_s1(t, dur):
    still = Image.open(os.path.join(SC, 'ai-phone-dark.png')).convert('RGBA')
    # slow push-in toward the phone
    z = lerp(1.05, 1.38, ease(clamp(t / dur)))
    sw, sh = still.size
    cw, ch = int(sw / z), int(sh / z)
    # bias crop toward right-bottom where the phone is
    cx = int((sw - cw) * 0.72)
    cy = int((sh - ch) * 0.6)
    crop = still.crop((cx, cy, cx + cw, cy + ch)).resize((W, H), Image.LANCZOS)
    img = crop.copy()
    # darken left half slightly for text legibility
    shade = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shade)
    for x in range(0, W // 2 + 200):
        a = int(110 * (1 - x / (W // 2 + 200)))
        sd.line([x, 0, x, H], fill=(0, 0, 0, a))
    img.alpha_composite(shade)
    # scam chips appearing with the narration
    d = ImageDraw.Draw(img)
    chips = [
        ("\u201cYour account will be blocked.\u201d", 1.6),
        ("\u201cYou have won a prize.\u201d", 3.9),
        ("\u201cSend us the code we just sent you.\u201d", 5.6),
    ]
    f = font(FI, 33)
    y0 = 210
    for i, (txt, start) in enumerate(chips):
        a = fadein(t, start, 0.8)
        if a <= 0:
            continue
        tw = d.textlength(txt, font=f)
        bx, by = 70, y0 + i * 108
        chip = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        cd = ImageDraw.Draw(chip)
        cd.rounded_rectangle([bx - 18, by - 14, bx + tw + 24, by + 46], radius=18,
                             fill=(24, 30, 44, 215), outline=(90, 110, 160, 255), width=2)
        cd.text((bx + 3, by), txt, font=f, fill=(200, 214, 245, 255))
        alpha_compose(img, chip, a)
    # cold glow pulse on the phone area at end
    if t > dur - 1.8:
        a = clamp((t - (dur - 1.8)) / 1.2) * 0.22
        overlay = Image.new('RGBA', (W, H), (120, 150, 220, int(255 * a * (0.5 + 0.5 * math.sin(t * 7)))))
        img.alpha_composite(overlay)
    return img

def scene_s2(t, dur):
    img = Image.new('RGBA', (W, H), INK + (255,))
    big = font(FI, 64); small = font(FR, 34); med = font(FI, 48)
    acts = [
        (text_layer([("The targets are always the same.", med, CREAM, 300)]), 0.4, 3.6),
        (text_layer([("Our mothers.   Our fathers.", big, AMBER, 290)]), 4.0, 7.6),
        (text_layer([("the people who taught us to be careful —", small, (200, 180, 155), 280),
                     ("but never learned what a phishing link looks like.", small, (200, 180, 155), 330)]), 7.8, dur + 1),
    ]
    for layer, start, end in acts:
        a_in = fadein(t, start, 0.9)
        a_out = 1 - fadein(t, end - 0.5, 0.5) if end < dur else 1
        alpha_compose(img, layer, min(a_in, a_out))
    return img

def scene_s3(t, dur):
    still = Image.open(os.path.join(SC, 'ai-gate-night.png')).convert('RGBA')
    # slow lateral drift + slight zoom-out reveal
    z = lerp(1.32, 1.12, ease(clamp(t / dur)))
    sw, sh = still.size
    cw, ch = int(sw / z), int(sh / z)
    pan = lerp(0.15, 0.55, ease(clamp(t / dur)))
    cx = int((sw - cw) * pan)
    cy = int((sh - ch) * 0.35)
    crop = still.crop((cx, cy, cx + cw, cy + ch)).resize((W, H), Image.LANCZOS)
    img = crop.copy()
    # readability gradient behind text zones
    shade = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shade)
    for y in range(0, 260):
        sd.line([0, y, W, y], fill=(5, 8, 18, int(130 * (1 - y / 260))))
    img.alpha_composite(shade)
    f1 = font(FI, 46); f2 = font(FR, 31)
    acts = [
        (text_layer([("In every Nigerian home, there is a gateman.", f1, CREAM, 90)]), 1.0, 5.6),
        (text_layer([("He knows everyone.  He screens every visitor.", f2, (235, 214, 185), 100),
                     ("Nothing reaches the family without passing him first.", f2, (235, 214, 185), 150)]), 6.0, dur + 1),
    ]
    for layer, start, end in acts:
        a_in = fadein(t, start, 1.0)
        a_out = 1 - fadein(t, end - 0.6, 0.6) if end < dur else 1
        alpha_compose(img, layer, min(a_in, a_out))
    # cinematic letterbox
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 30], fill=(0, 0, 0, 255))
    d.rectangle([0, H - 30, W, H], fill=(0, 0, 0, 255))
    return img

def scene_s4(t, dur):
    img = Image.new('RGBA', (W, H), (8, 8, 10, 255))
    a = ease(fadein(t, 0.25, 1.4))
    scale = lerp(0.86, 1.0, a)
    f = font(FB, int(120 * scale))
    layer = text_layer([("Gateman", f, CREAM, 280)])
    alpha_compose(img, layer, a)
    sub = text_layer([("for the messages.", font(FI, 40), AMBER, 440)])
    alpha_compose(img, sub, fadein(t, 1.2, 1.0))
    return img

UI_STILLS = {}
def load_stills():
    for name in ['ui-home', 'ui-filled', 'ui-checking', 'ui-verdict', 'ui-card']:
        p = os.path.join(SC, name + '.png')
        if os.path.exists(p):
            UI_STILLS[name] = Image.open(p).convert('RGBA')

def kenburns_frame(still, zoom0, zoom1, t, dur, panx=0.0):
    z = lerp(zoom0, zoom1, ease(clamp(t / dur)))
    sw, sh = still.size
    cw, ch = int(sw / z), int(sh / z)
    cx = (sw - cw) // 2 + int(panx * (sw - cw) / 2)
    cy = (sh - ch) // 2
    crop = still.crop((cx, cy, cx + cw, cy + ch)).resize((W, H), Image.LANCZOS)
    return crop

def scene_s5(t, dur):
    load_stills()
    # timeline: 0-3.8 home zoom, 3.8-6.2 filled, 6.2-8.2 checking, 8.2-end verdict/card
    if t < 3.8:
        img = kenburns_frame(UI_STILLS['ui-home'], 1.0, 1.35, t, 3.8)
    elif t < 6.2:
        img = kenburns_frame(UI_STILLS['ui-filled'], 1.25, 1.5, t - 3.8, 2.4)
    elif t < 8.4:
        img = kenburns_frame(UI_STILLS['ui-checking'], 1.3, 1.45, t - 6.2, 2.2)
    else:
        tt = t - 8.4
        endt = dur - 8.4
        if tt < endt * 0.55:
            img = kenburns_frame(UI_STILLS['ui-verdict'], 1.15, 1.75, tt, endt * 0.6)
        else:
            img = kenburns_frame(UI_STILLS['ui-card'], 1.0, 1.12, tt - endt * 0.55, endt * 0.45)
    img = img.convert('RGBA')
    # dark vignette edge for cinema feel
    v = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    vd = ImageDraw.Draw(v)
    vd.rectangle([0, 0, W, 26], fill=(0, 0, 0, 220)); vd.rectangle([0, H - 26, W, H], fill=(0, 0, 0, 220))
    img.alpha_composite(v)
    return img

def scene_s6(t, dur):
    img = Image.new('RGBA', (W, H), DARKSKY + (255,))
    img.alpha_composite(GATE_STARS)
    d = ImageDraw.Draw(img)
    # clock top-right
    cx, cy, cr = W - 180, 150, 84
    d.ellipse([cx - cr, cy - cr, cx + cr, cy + cr], outline=(210, 200, 180, 255), width=5)
    # hands spin then settle at 2:00
    spin_t = clamp(t / 2.6)
    hour_angle = lerp(0, 60, ease(spin_t))  # 2am = 60deg
    minute_angle = lerp(0, 720 + 0, ease(spin_t)) % 360
    def hand(angle, length, width):
        rad = math.radians(angle - 90)
        x2 = cx + length * math.cos(rad); y2 = cy + length * math.sin(rad)
        d.line([cx, cy, x2, y2], fill=(230, 220, 200, 255), width=width)
    hand(hour_angle, cr * 0.5, 7)
    hand(minute_angle, cr * 0.78, 4)
    for hh in range(12):
        rad = math.radians(hh * 30 - 90)
        x1 = cx + (cr - 10) * math.cos(rad); y1 = cy + (cr - 10) * math.sin(rad)
        x2 = cx + (cr - 2) * math.cos(rad); y2 = cy + (cr - 2) * math.sin(rad)
        d.line([x1, y1, x2, y2], fill=(180, 170, 150, 255), width=3)
    # terminal card
    card_alpha = fadein(t, 2.8, 1.0)
    if card_alpha > 0:
        card = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        cd = ImageDraw.Draw(card)
        bx, by, bw, bh = 130, 190, 700, 380
        cd.rounded_rectangle([bx, by, bx + bw, by + bh], radius=14, fill=(14, 18, 16, 235), outline=(70, 90, 70, 255), width=2)
        cd.rectangle([bx, by, bx + bw, by + 34], fill=(24, 30, 26, 255))
        cd.ellipse([bx + 12, by + 11, bx + 24, by + 23], fill=(200, 80, 60, 255))
        cd.ellipse([bx + 32, by + 11, bx + 44, by + 23], fill=(210, 170, 70, 255))
        cd.ellipse([bx + 52, by + 11, bx + 64, by + 23], fill=(90, 180, 90, 255))
        tf = font(FR, 22)
        lines = [
            ("02:00 — gateman wakes himself", (150, 220, 150)),
            ("02:01 — reading tonight's fraud advisories", (200, 200, 190)),
            ("02:02 — FTC: 'cemetery plot' scam spreading", (200, 200, 190)),
            ("02:03 — IC3: fake courier fees on the rise", (200, 200, 190)),
            ("02:04 — extracting the new tricks…", (200, 200, 190)),
            ("02:05 — learned: 'customs release fee' shape", (150, 220, 150)),
            ("02:05 — learned: 'funeral donation' shape", (150, 220, 150)),
            ("02:06 — memory updated. 3 new tricks known.", (240, 210, 140)),
            ("02:06 — back to sleep. the gate stays watched.", (150, 220, 150)),
        ]
        for i, (ln, col) in enumerate(lines):
            appear = 3.6 + i * 1.05
            if t > appear:
                chars = int(clamp((t - appear) / 0.55) * len(ln))
                cd.text((bx + 22, by + 52 + i * 34), ln[:chars], font=tf, fill=col + (255,))
        alpha_compose(img, card, card_alpha)
    # dawn at the end
    if t > dur - 3.2:
        a = ease(fadein(t, dur - 3.2, 2.8))
        dawn = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        dd = ImageDraw.Draw(dawn)
        for y in range(H):
            frac = y / H
            alpha = int(200 * a * max(0, frac - 0.45) / 0.55)
            dd.line([0, y, W, y], fill=(240, 150, 80, alpha))
        img.alpha_composite(dawn)
    return img

def scene_s7(t, dur):
    img = Image.new('RGBA', (W, H), CREAM + (255,))
    # subtle warm vignette
    vg = radial_glow(W // 2, H // 2, 700, (240, 214, 170), 1.2)
    img.alpha_composite(vg)
    lant = lantern_draw(130)
    la = fadein(t, 0.3, 1.0)
    if la > 0:
        l2 = lant.copy()
        l2.putalpha(l2.getchannel('A').point(lambda v: int(v * la)))
        img.alpha_composite(l2, (W // 2 - 65, 88))
    layers = [
        (text_layer([("Gateman", font(FB, 96), INK, 250)]), 0.7),
        (text_layer([("the guard at the gate who never sleeps —", font(FI, 38), TERRA, 390),
                     ("even when your power does", font(FI, 38), TERRA, 440)]), 1.5),
        (text_layer([("built on Fly.io Sprites  ·  voice by Deepgram  ·  memory by Pinecone", font(FR, 27), (110, 80, 60), 540),
                     ("gateman-camog.sprites.app", font(FR, 27), (110, 80, 60), 585)]), 2.4),
    ]
    for layer, start in layers:
        alpha_compose(img, layer, fadein(t, start, 1.0))
    return img

# ---------- TIMELINE ----------

def dur_of(path):
    r = subprocess.run(['ffprobe', '-v', 'quiet', '-show_entries', 'format=duration',
                        '-of', 'csv=p=0', path], capture_output=True, text=True)
    return float(r.stdout.strip())

def main():
    here = os.path.dirname(__file__)
    aud = os.path.join(here, 'audio')
    segs = {
        's1': dur_of(f'{aud}/narr-S1.mp3') + 0.7,
        's2': dur_of(f'{aud}/narr-S2.mp3') + 0.7,
        's3': dur_of(f'{aud}/narr-S3.mp3') + 0.7,
        's4': dur_of(f'{aud}/narr-S4.mp3') + 0.5,
    }
    s5narr = dur_of(f'{aud}/narr-S5.mp3')
    prodlen = dur_of(f'{aud}/prodline.mp3')
    # S5: narration 0..9.7, product voice starts at 8.6s, plus tail
    segs['s5'] = max(s5narr + 0.7, 8.6 + prodlen + 1.2)
    segs['s6'] = dur_of(f'{aud}/narr-S6.mp3') + 0.7
    segs['s7'] = dur_of(f'{aud}/narr-S7.mp3') + 1.2
    renderers = {'s1': scene_s1, 's2': scene_s2, 's3': scene_s3, 's4': scene_s4,
                 's5': scene_s5, 's6': scene_s6, 's7': scene_s7}
    FADE = 5  # frames of black-fade at head/tail of each scene
    manifest = []
    os.makedirs(OUT, exist_ok=True)
    load_stills()
    import sys as _sys
    only = _sys.argv[1].split(',') if len(_sys.argv) > 1 else ['s1', 's2', 's3', 's4', 's5', 's6', 's7']
    for name in only:
        dur = segs[name]
        nframes = int(dur * FPS)
        fn = renderers[name]
        sdir = os.path.join(OUT, name)
        os.makedirs(sdir, exist_ok=True)
        for i in range(nframes):
            t = i / FPS
            img = fn(t, dur).convert('RGB')
            # head/tail black fades
            a = 1.0
            if i < FADE: a = i / FADE
            if i > nframes - FADE: a = min(a, (nframes - i) / FADE)
            if a < 1.0:
                black = Image.new('RGB', (W, H), (0, 0, 0))
                img = Image.blend(black, img, a)
            img.save(f'{sdir}/f{i:05d}.jpg', quality=88)
        manifest.append((name, nframes / FPS))
        print(name, 'rendered', nframes, 'frames')
    import json
    json.dump({'segments': manifest, 'fps': FPS}, open(os.path.join(here, 'build', 'manifest.json'), 'w'))
    print('total seconds:', sum(d for _, d in manifest))

if __name__ == '__main__':
    main()
