import os
from PIL import Image
from collections import deque

BASE_DIR = '/home/thanh/LAMVIEC/GAME/tutienkitruyen'
UI_DIR = os.path.join(BASE_DIR, 'assets/ui')
ITEMS_DIR = os.path.join(BASE_DIR, 'assets/items')
MONSTERS_DIR = os.path.join(BASE_DIR, 'assets/monsters')
SCENE_DIR = os.path.join(BASE_DIR, 'assets/scene')

for d in [UI_DIR, ITEMS_DIR, MONSTERS_DIR, SCENE_DIR]:
    os.makedirs(d, exist_ok=True)

def remove_outer_bg(img, bg_thresh=25, bg_color=(0, 0, 0), glow_range=15):
    im = img.convert('RGBA')
    w, h = im.size
    pixels = im.load()
    
    is_bg = bytearray(w * h)
    
    def is_bg_pixel(x, y):
        r, g, b, _ = pixels[x, y]
        dist = ((r - bg_color[0])**2 + (g - bg_color[1])**2 + (b - bg_color[2])**2)**0.5
        return dist <= bg_thresh

    q = deque()
    for x in range(w):
        if is_bg_pixel(x, 0): q.append((x, 0)); is_bg[0 * w + x] = 1
        if is_bg_pixel(x, h - 1): q.append((x, h - 1)); is_bg[(h - 1) * w + x] = 1
    for y in range(h):
        if is_bg_pixel(0, y): q.append((0, y)); is_bg[y * w + 0] = 1
        if is_bg_pixel(w - 1, y): q.append((w - 1, y)); is_bg[y * w + w - 1] = 1
        
    while q:
        cx, cy = q.popleft()
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nx, ny = cx + dx, cy + dy
            if 0 <= nx < w and 0 <= ny < h:
                idx = ny * w + nx
                if not is_bg[idx] and is_bg_pixel(nx, ny):
                    is_bg[idx] = 1
                    q.append((nx, ny))
                    
    for y in range(h):
        for x in range(w):
            idx = y * w + x
            if is_bg[idx]:
                pixels[x, y] = (0, 0, 0, 0)
            else:
                r, g, b, _ = pixels[x, y]
                dist = ((r - bg_color[0])**2 + (g - bg_color[1])**2 + (b - bg_color[2])**2)**0.5
                if dist < bg_thresh + glow_range:
                    alpha = int(255 * (dist - bg_thresh) / glow_range)
                    pixels[x, y] = (r, g, b, max(0, min(255, alpha)))
                else:
                    pixels[x, y] = (r, g, b, 255)
    return im

def crop_tight_and_pad(img, pad=4):
    bbox = img.getbbox()
    if not bbox:
        return img
    cropped = img.crop(bbox)
    # create square image with padding
    w, h = cropped.size
    side = max(w, h) + pad * 2
    res = Image.new('RGBA', (side, side), (0, 0, 0, 0))
    res.paste(cropped, (pad + (side - pad*2 - w) // 2, pad + (side - pad*2 - h) // 2))
    return res

# 1. UI ICONS (Image 1)
def process_ui_icons(path):
    print("Processing UI Icons...")
    im = Image.open(path).convert('RGB')
    w, h = im.size
    cw, ch = w / 5, h / 2
    mapping = [
        ['icon_atk', 'icon_def', 'icon_spd', 'icon_crit', 'icon_hp'],
        ['icon_mp', 'icon_stone', 'icon_bag', 'icon_alchemy', 'icon_sect']
    ]
    for r in range(2):
        for c in range(5):
            name = mapping[r][c]
            x1, y1 = int(c * cw), int(r * ch)
            x2, y2 = int((c + 1) * cw), int((r + 1) * ch)
            sub = im.crop((x1, y1, x2, y2))
            transparent = remove_outer_bg(sub, bg_thresh=25, bg_color=(0, 0, 0))
            padded = crop_tight_and_pad(transparent, pad=4)
            # Resize cleanly to 96x96
            final_img = padded.resize((96, 96), Image.Resampling.LANCZOS)
            out_path = os.path.join(UI_DIR, f'{name}.png')
            final_img.save(out_path, 'PNG')
            print(f' Saved {out_path}')

# 2. PILLS (Image 2)
def process_pills(path):
    print("Processing Pills...")
    im = Image.open(path).convert('RGB')
    w, h = im.size
    cw, ch = w / 2, h / 2
    mapping = [
        ['pill_kimdan', 'pill_trucco'],
        ['pill_hoixuan', 'pill_dokiep']
    ]
    for r in range(2):
        for c in range(2):
            name = mapping[r][c]
            x1, y1 = int(c * cw), int(r * ch)
            x2, y2 = int((c + 1) * cw), int((r + 1) * ch)
            sub = im.crop((x1, y1, x2, y2))
            transparent = remove_outer_bg(sub, bg_thresh=22, bg_color=(0, 0, 0))
            padded = crop_tight_and_pad(transparent, pad=6)
            final_img = padded.resize((96, 96), Image.Resampling.LANCZOS)
            out_path = os.path.join(ITEMS_DIR, f'{name}.png')
            final_img.save(out_path, 'PNG')
            print(f' Saved {out_path}')

# 3. HERBS (Image 3)
def process_herbs(path):
    print("Processing Herbs...")
    im = Image.open(path).convert('RGB')
    w, h = im.size
    cw, ch = w / 2, h / 2
    mapping = [
        ['herb_linhchi', 'herb_longhuyet'],
        ['herb_cuuchuyen', 'herb_thienkiem']
    ]
    for r in range(2):
        for c in range(2):
            name = mapping[r][c]
            x1, y1 = int(c * cw), int(r * ch)
            x2, y2 = int((c + 1) * cw), int((r + 1) * ch)
            sub = im.crop((x1, y1, x2, y2))
            transparent = remove_outer_bg(sub, bg_thresh=22, bg_color=(0, 0, 0))
            padded = crop_tight_and_pad(transparent, pad=6)
            final_img = padded.resize((96, 96), Image.Resampling.LANCZOS)
            out_path = os.path.join(ITEMS_DIR, f'{name}.png')
            final_img.save(out_path, 'PNG')
            print(f' Saved {out_path}')

# 4. EQUIPMENT & ARTIFACTS (Image 4)
def process_equipment(path):
    print("Processing Equipment & Artifacts...")
    im = Image.open(path).convert('RGB')
    w, h = im.size
    cw, ch = w / 3, h / 2
    mapping = [
        ['wpn_thanhphong', 'wpn_xichtieu', 'wpn_tienkiem'],
        ['arm_longlan', 'art_guong', 'art_dinh']
    ]
    for r in range(2):
        for c in range(3):
            name = mapping[r][c]
            x1, y1 = int(c * cw), int(r * ch)
            x2, y2 = int((c + 1) * cw), int((r + 1) * ch)
            sub = im.crop((x1, y1, x2, y2))
            transparent = remove_outer_bg(sub, bg_thresh=25, bg_color=(0, 0, 0))
            padded = crop_tight_and_pad(transparent, pad=6)
            final_img = padded.resize((96, 96), Image.Resampling.LANCZOS)
            out_path = os.path.join(ITEMS_DIR, f'{name}.png')
            final_img.save(out_path, 'PNG')
            print(f' Saved {out_path}')

# 5. TALISMANS (Image 5)
def process_talismans(path):
    print("Processing Talismans...")
    im = Image.open(path).convert('RGB')
    w, h = im.size
    cw = w / 3
    mapping = ['talisman_dan_loi', 'talisman_liet_hoa', 'talisman_bang_phong']
    for c in range(3):
        name = mapping[c]
        x1, y1 = int(c * cw), 0
        x2, y2 = int((c + 1) * cw), h
        sub = im.crop((x1, y1, x2, y2))
        transparent = remove_outer_bg(sub, bg_thresh=25, bg_color=(0, 0, 0))
        padded = crop_tight_and_pad(transparent, pad=6)
        final_img = padded.resize((96, 96), Image.Resampling.LANCZOS)
        out_path = os.path.join(ITEMS_DIR, f'{name}.png')
        final_img.save(out_path, 'PNG')
        print(f' Saved {out_path}')

# 6. MONSTERS (Image 6)
def process_monsters(path):
    print("Processing Monsters...")
    im = Image.open(path).convert('RGB')
    
    # Coordinates determined by connected components:
    # 1: Dragon in center: x in (380, 730), y in (50, 600)
    # 2: Wolf top-left: x in (20, 380), y in (30, 320)
    # 3: Tiger bottom-left: x in (10, 440), y in (330, 660)
    # 4: Cultist top-right: x in (720, 980), y in (40, 480)
    # 5: Golem bottom-right: x in (700, 1010), y in (480, 660)
    coords = {
        'monster_dragon': (380, 50, 730, 600),
        'monster_wolf': (20, 30, 380, 320),
        'monster_tiger': (10, 330, 440, 660),
        'monster_cultist': (720, 40, 980, 480),
        'monster_golem': (700, 480, 1010, 660)
    }
    
    for name, box in coords.items():
        sub = im.crop(box)
        transparent = remove_outer_bg(sub, bg_thresh=25, bg_color=(0, 0, 0))
        bbox = transparent.getbbox()
        if bbox:
            cropped = transparent.crop(bbox)
        else:
            cropped = transparent
        out_path = os.path.join(MONSTERS_DIR, f'{name}.png')
        cropped.save(out_path, 'PNG')
        print(f' Saved {out_path} ({cropped.size})')

# 7. SCENE (Image 7)
def process_scene(path):
    print("Processing Scene Assets...")
    im = Image.open(path).convert('RGB')
    
    # Image 7 has navy blue background (17, 24, 47)
    # Left: Mountains (0, 0, 370, 572)
    # Center: Meditating Cultivator (280, 150, 580, 572)
    # Right: Cauldron (590, 40, 850, 572)
    # Far Right: Incense (850, 200, 1010, 572)
    
    bg_color = (17, 24, 47)
    
    # Cultivator
    sub_cultivator = im.crop((280, 150, 580, 572))
    tr_cultivator = remove_outer_bg(sub_cultivator, bg_thresh=28, bg_color=bg_color)
    bbox = tr_cultivator.getbbox()
    if bbox: tr_cultivator = tr_cultivator.crop(bbox)
    tr_cultivator.save(os.path.join(SCENE_DIR, 'player_meditate.png'), 'PNG')
    print(' Saved player_meditate.png')
    
    # Cauldron
    sub_cauldron = im.crop((590, 40, 850, 572))
    tr_cauldron = remove_outer_bg(sub_cauldron, bg_thresh=28, bg_color=bg_color)
    bbox = tr_cauldron.getbbox()
    if bbox: tr_cauldron = tr_cauldron.crop(bbox)
    tr_cauldron.save(os.path.join(SCENE_DIR, 'scene_furnace.png'), 'PNG')
    print(' Saved scene_furnace.png')
    
    # Mountains
    sub_mountain = im.crop((10, 10, 370, 560))
    tr_mountain = remove_outer_bg(sub_mountain, bg_thresh=28, bg_color=bg_color)
    bbox = tr_mountain.getbbox()
    if bbox: tr_mountain = tr_mountain.crop(bbox)
    tr_mountain.save(os.path.join(SCENE_DIR, 'scene_mountains.png'), 'PNG')
    print(' Saved scene_mountains.png')

if __name__ == '__main__':
    img_list = [
        '/home/thanh/.gemini/antigravity/brain/d4449a04-4220-40fd-b537-8bb19bb08856/.user_uploaded/media_1795480879230_bcd27633.jpg',
        '/home/thanh/.gemini/antigravity/brain/d4449a04-4220-40fd-b537-8bb19bb08856/.user_uploaded/media_1795480946918_5083a493.jpg',
        '/home/thanh/.gemini/antigravity/brain/d4449a04-4220-40fd-b537-8bb19bb08856/.user_uploaded/media_1795481027286_38110a6d.jpg',
        '/home/thanh/.gemini/antigravity/brain/d4449a04-4220-40fd-b537-8bb19bb08856/.user_uploaded/media_1795481156821_a21573f8.jpg',
        '/home/thanh/.gemini/antigravity/brain/d4449a04-4220-40fd-b537-8bb19bb08856/.user_uploaded/media_1795481193070_804012e9.jpg',
        '/home/thanh/.gemini/antigravity/brain/d4449a04-4220-40fd-b537-8bb19bb08856/.user_uploaded/media_1795481225442_171197c1.jpg',
        '/home/thanh/.gemini/antigravity/brain/d4449a04-4220-40fd-b537-8bb19bb08856/.user_uploaded/media_1795481263510_8586f5b2.jpg'
    ]
    process_ui_icons(img_list[0])
    process_pills(img_list[1])
    process_herbs(img_list[2])
    process_equipment(img_list[3])
    process_talismans(img_list[4])
    process_monsters(img_list[5])
    process_scene(img_list[6])
    print("ALL ASSETS PROCESSED SUCCESSFULLY!")
