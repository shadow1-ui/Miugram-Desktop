#!/usr/bin/env python3
"""Generate Windows icon resources from the supplied Miugram concept images."""
from pathlib import Path
from PIL import Image

root = Path(__file__).resolve().parents[2]
source = root / 'miugram/design-reference/logos'
target = root / 'Telegram/Resources/art/miugram'
target.mkdir(parents=True, exist_ok=True)
for image in sorted(source.glob('0[1-4]-*.png')):
    with Image.open(image) as im:
        im.convert('RGBA').save(target / (image.stem + '.ico'),
            format='ICO', sizes=[(s,s) for s in (16,24,32,48,64,128,256)])
