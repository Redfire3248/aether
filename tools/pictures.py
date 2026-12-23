"""Changes the pictures of the apps on the website.

    python tools/pictures.py list
        every picture, its size, and the pages that show it
    python tools/pictures.py put code-window new.png
        this picture, as it is, becomes code-window everywhere on the site
    python tools/pictures.py shots <folder> [name ...]
        cuts the pictures out of screenshots of whole app windows: tools/pictures.json says which screenshot
        (c-run.png, g-scene.png, ...) and which part of it. Without names: every screenshot the folder has
    python tools/pictures.py fix
        only puts the right sizes in the pages (after a picture in img/ was changed by hand)

Each picture is saved as img/<name>.webp and a small img/<name>-s.webp for phones, and the pages get its new width
and height, so nothing jumps while a page loads. A blank screenshot (the PC was locked) is refused.
A page can wait for a picture that is not made yet: <!-- picture code-app: what it shows -->. The picture is put there
as soon as it exists.
A crop is x and y of the top left, then of the bottom right, in a window as big as "window" in pictures.json; a
screenshot of another size is measured to match. Needs Pillow (pip install pillow).
"""
import json
import re
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
IMG, SMALL = ROOT / 'img', 760
PLAN = json.loads((ROOT / 'tools' / 'pictures.json').read_text('utf-8'))
SLOT = re.compile(r'<!-- picture ([\w-]+): (.+?) -->')
TAG = re.compile(r'<img\b[^>]*\bsrc="img/([\w-]+)\.webp"[^>]*>')


def pages():
    return sorted(ROOT.glob('*.html'))


def blank(im):
    """A window nobody could see comes out as one or two flat colours."""
    counts = sorted((n for n, _ in im.convert('RGB').resize((160, 100), Image.NEAREST).getcolors(16000)), reverse=True)
    return sum(counts[:2]) > 160 * 100 * .985


def save(name, im):
    im = im.convert('RGB')
    if blank(im):
        print(f'{name}: skipped, the picture is blank')
        return False
    if im.width > 2400:
        im = im.resize((2400, round(im.height * 2400 / im.width)), Image.LANCZOS)
    im.save(IMG / f'{name}.webp', quality=88, method=6)
    k = min(1, SMALL / im.width)
    im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS).save(IMG / f'{name}-s.webp', quality=84, method=6)
    print(f'{name}: {im.width} x {im.height}, {(IMG / f"{name}.webp").stat().st_size // 1024} KB')
    return True


def attr(tag, key, value):
    new = f'{key}="{value}"'
    return re.sub(rf'\b{key}="[^"]*"', new, tag) if re.search(rf'\s{key}="', tag) else tag.replace('.webp"', '.webp" ' + new, 1)


def slot(m):
    """A place in a page that waits for its picture: <!-- picture name: what it shows -->"""
    if not (IMG / f'{m[1]}.webp').exists():
        return m[0]
    return (f'<figure class="shot" data-r><img src="img/{m[1]}.webp" srcset="img/{m[1]}-s.webp 760w" sizes="(max-width: 900px) 100vw, 640px" '
            f'width="1" height="1" alt="{m[2]}" loading="lazy" decoding="async"></figure>')


def fix():
    """The width, height and sizes of every picture, as they are in img/."""
    for page in pages():
        text = old = page.read_bytes().decode('utf-8')

        def tag(m):
            name, out = m[1], m[0]
            big = IMG / f'{name}.webp'
            if not big.exists():
                print(f'{page.name}: img/{name}.webp is missing')
                return out
            w, h = Image.open(big).size
            out = attr(attr(out, 'width', w), 'height', h)
            if 'srcset="' in out:
                s = Image.open(IMG / f'{name}-s.webp').width
                out = attr(out, 'srcset', f'img/{name}-s.webp {s}w, img/{name}.webp {w}w')
            return out
        text = TAG.sub(tag, SLOT.sub(slot, text))
        # the strip on the home page knows how wide each picture is for its height
        text = re.sub(r'--r:[\d.]+("><img\b[^>]*?\bwidth="(\d+)" height="(\d+)")', lambda m: f'--r:{int(m[2]) / int(m[3]):.3f}{m[1]}', text)
        if text != old:
            page.write_bytes(text.encode('utf-8'))
            print(f'{page.name}: sizes changed')


def listing():
    shown = {}
    for page in pages():
        for name in TAG.findall(page.read_text('utf-8')):
            shown.setdefault(name, []).append(page.stem)
    for name in sorted(set(PLAN['pictures']) | set(shown)):
        p = IMG / f'{name}.webp'
        size = '{} x {}'.format(*Image.open(p).size) if p.exists() else 'not made yet'
        shot = PLAN['pictures'].get(name, {}).get('shot', '-')
        print(f'{name:22}{size:14}{shot + ".png":16}{", ".join(dict.fromkeys(shown.get(name, []))) or "on no page"}')


def shots(folder, names):
    for name in names or PLAN['pictures']:
        p = PLAN['pictures'].get(name) or sys.exit(f'{name} is not in tools/pictures.json')
        f = Path(folder) / f'{p["shot"]}.png'
        if not f.exists():
            if names:
                print(f'{name}: {f} is not there')
            continue
        im = Image.open(f)
        kx, ky = im.width / PLAN['window'][0], im.height / PLAN['window'][1]
        x0, y0, x1, y1 = p['crop']
        save(name, im.crop((round(x0 * kx), round(y0 * ky), round(x1 * kx), round(y1 * ky))))


def main(a):
    if a[:1] == ['list']:
        return listing()
    if a[:1] == ['put'] and len(a) == 3:
        if not (IMG / f'{a[1]}.webp').exists() and a[1] not in PLAN['pictures']:
            sys.exit(f'There is no picture called {a[1]}. See: python tools/pictures.py list')
        save(a[1], Image.open(a[2]))
    elif a[:1] == ['shots'] and len(a) > 1:
        shots(a[1], a[2:])
    elif a != ['fix']:
        sys.exit(__doc__)
    fix()


if __name__ == '__main__':
    main(sys.argv[1:])
