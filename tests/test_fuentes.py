"""Los íconos viajan recortados a los que usa la página (client/scripts/fuentes.py): uno nuevo que falte se vería como un hueco."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'client' / 'src'


def icons_in_code():
    text = '\n'.join(p.read_text(encoding='utf-8') for p in SRC.glob('*.jsx'))
    # Un nombre que se arma por partes (`fa-chevron-${…}`) queda cortado en el guion: se revisa como prefijo
    return set(re.findall(r'\bfa-[a-z0-9]+(?:-[a-z0-9]+)*-?', text))


def test_every_icon_used_is_in_the_font():
    css = (SRC / 'fuentes.css').read_text(encoding='utf-8')
    have = set(re.findall(r'\.(fa-[a-z0-9-]+)', css))
    missing = {i for i in icons_in_code() if not (any(h.startswith(i) for h in have) if i.endswith('-') else i in have)}
    assert not missing, f'faltan en src/fuentes.css: {sorted(missing)}; corre python client/scripts/fuentes.py'


def test_the_page_asks_no_other_site_for_fonts():
    for file in (SRC / 'index.css', SRC / 'fuentes.css', ROOT / 'client' / 'index.html'):
        assert not re.search(r'fonts\.googleapis|fonts\.gstatic|cdnjs', file.read_text(encoding='utf-8')), file.name
