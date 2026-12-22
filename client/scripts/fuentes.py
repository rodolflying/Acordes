"""Deja la letra (Outfit) y los íconos (Font Awesome 6.4.0) dentro del sitio: src/fuentes.css y src/fuentes/*.woff2.

Antes venían de Google y de cdnjs: dos sitios más que contactar antes de pintar nada, y tres tipografías completas de íconos
(278 KB) para unos 50 dibujos. Son los mismos archivos, con los íconos recortados a los que nombra src/*.jsx.

Correr de nuevo al usar un ícono que no estaba (tests/test_fuentes.py avisa si falta alguno):
    python client/scripts/fuentes.py
Licencias: Outfit y las tipografías de Font Awesome Free, SIL OFL 1.1; el CSS de Font Awesome, MIT.
"""
import io
import re
import urllib.request
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

SRC = Path(__file__).resolve().parents[1] / 'src'
OUT = SRC / 'fuentes'
FA = 'https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/'
OUTFIT = 'https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;700&display=swap'
CHROME = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36'  # Google da woff2
STYLES = {'fas', 'far', 'fab', 'fa'}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': CHROME}), timeout=60) as r:
        return r.read()


def used_icons():
    """Las clases fa-… que aparecen en src/*.jsx, también las que se arman por partes (`fa-chevron-${…}`)."""
    text = '\n'.join(p.read_text(encoding='utf-8') for p in sorted(SRC.glob('*.jsx')))
    names = set(re.findall(r'\bfa-[a-z0-9]+(?:-[a-z0-9]+)*', text))
    if 'fa-chevron-${' in text:  # el nombre a medias no es un ícono
        names.discard('fa-chevron')
        names |= {'fa-chevron-up', 'fa-chevron-down', 'fa-chevron-left', 'fa-chevron-right'}
    return names


def rules(css):
    """Reglas de primer nivel: [(selector o @regla, cuerpo)]."""
    out, depth, start, head = [], 0, 0, ''
    for i, ch in enumerate(css):
        if ch == '{':
            if depth == 0:
                head, start = css[start:i].strip(), i + 1
            depth += 1
        elif ch == '}':
            depth -= 1
            if depth == 0:
                out.append((head, css[start:i]))
                start = i + 1
    return out


def fontawesome(names):
    css = re.sub(r'/\*.*?\*/', '', get(FA + 'css/all.min.css').decode('utf-8'), flags=re.S)
    keep, codes = [], set()
    wanted = names | STYLES

    def selectors(head):
        return [s for s in head.split(',') if set(re.findall(r'\.([\w-]+)', s)) and set(re.findall(r'\.([\w-]+)', s)) <= wanted]

    for head, body in rules(css):
        if head.startswith('@keyframes') or head.startswith('@-webkit-keyframes'):
            if head.split()[1] == 'fa-spin' and '-webkit-' not in head:
                keep.append(f'{head}{{{body}}}')
        elif head.startswith('@media'):
            inner = [f"{','.join(selectors(h))}{{{b}}}" for h, b in rules(body) if selectors(h)]
            if inner:
                keep.append(f"{head}{{{''.join(inner)}}}")
        elif not head.startswith('@') and selectors(head):
            keep.append(f"{','.join(selectors(head))}{{{body}}}")
            codes |= {int(x, 16) for x in re.findall(r'content:"\\([0-9a-f]+)"', body)}
    found = set(re.findall(r'\.(fa-[\w-]+)', ''.join(keep)))
    if names - found:
        print('No son íconos de Font Awesome:', ' '.join(sorted(names - found)))
    # La letra de los íconos llega con el CSS y se pide de inmediato: hasta entonces no se ve un cuadrado (block), como antes
    faces = []
    for family, weight, file in (('Font Awesome 6 Free', 900, 'fa-solid-900'), ('Font Awesome 6 Free', 400, 'fa-regular-400'),
                                 ('Font Awesome 6 Brands', 400, 'fa-brands-400')):
        font = TTFont(io.BytesIO(get(f'{FA}webfonts/{file}.ttf')))
        options = subset.Options(flavor='woff2', layout_features=[], notdef_outline=True)
        cut = subset.Subsetter(options)
        cut.populate(unicodes=codes)
        cut.subset(font)
        font.flavor = 'woff2'
        font.save(OUT / f'{file}.woff2')
        faces.append(f'@font-face{{font-family:"{family}";font-style:normal;font-weight:{weight};font-display:block;'
                     f'src:url(./fuentes/{file}.woff2) format("woff2")}}')
    return faces + keep


def outfit():
    """Un @font-face por peso, como los de Google: con el archivo variable suelto, un 500 se vería distinto."""
    out, files = [], {}
    for block in re.findall(r'/\* ([\w-]+) \*/\s*(@font-face \{.*?\})', get(OUTFIT).decode('utf-8'), flags=re.S):
        name, face = block
        url = re.search(r'url\((https:[^)]+)\)', face)[1]
        if url not in files:
            files[url] = f'outfit-{name}-{len(files)}.woff2' if f'outfit-{name}.woff2' in files.values() else f'outfit-{name}.woff2'
            (OUT / files[url]).write_bytes(get(url))
        out.append(re.sub(r'\s+', ' ', face.replace(url, f'./fuentes/{files[url]}')))
    return out


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    text = '\n'.join(['/* Escrito por scripts/fuentes.py: no editar a mano. Outfit y Font Awesome Free 6.4.0 (SIL OFL 1.1 / MIT) */',
                      *outfit(), *fontawesome(used_icons()), ''])
    (SRC / 'fuentes.css').write_text(text, encoding='utf-8', newline='\n')
    for f in sorted(OUT.iterdir()):
        print(f'{f.name}: {f.stat().st_size / 1024:.1f} KB')
    print(f'fuentes.css: {len(text) / 1024:.1f} KB')
