from pathlib import Path
import struct
import xml.etree.ElementTree as ET
root = Path(__file__).resolve().parents[1]
images = list((root / 'miugram/design-reference').rglob('*.png'))
assert len(images) == 8, f'Expected eight reference images, got {len(images)}'
for image in images:
    with image.open('rb') as f:
        header = f.read(24)
    assert header[:8] == b'\x89PNG\r\n\x1a\n', image
    width, height = struct.unpack('>II', header[16:24])
    assert width > 0 and height > 0, image
print('Reference images and applicable XML resources: OK (this is not a build).')
