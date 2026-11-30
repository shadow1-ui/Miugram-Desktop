#!/usr/bin/env python3
"""Generate a Miugram palette from Telegram Desktop's bundled night theme.

The base preserves Telegram's complete set of palette roles. Explicit roles match
Miugram Android; remaining cool-blue colors are softened, while semantic reds,
greens and alpha channels are preserved. Review in the real UI before release.
"""
from pathlib import Path
import colorsys, re, zipfile, zlib, struct, sys

root = Path(__file__).resolve().parents[2]
base = root / 'Telegram/Resources/night.tdesktop-theme'
out = Path(sys.argv[1]) if len(sys.argv) > 1 else root / 'Telegram/Resources/miugram.tdesktop-theme'

# The core colors are shared visually with Miugram Android.
overrides = {
'windowBg':'212027','windowFg':'f3ecee','windowBgOver':'302d35',
'windowBgRipple':'39343c','windowFgOver':'f6f0f2','windowSubTextFg':'c3b9be',
'windowSubTextFgOver':'d2c6cb','windowBoldFg':'f3ecee','windowBoldFgOver':'f8f3f5',
'windowBgActive':'755361','windowFgActive':'ffffff','windowActiveTextFg':'d8abb7',
'windowShadowFgFallback':'17171c',
'activeButtonBg':'d8abb7','activeButtonBgOver':'e0b8c2','activeButtonBgRipple':'c993a3',
'activeButtonFg':'201a20','activeButtonFgOver':'201a20','activeButtonSecondaryFg':'403039',
'activeLineFg':'d8abb7','lightButtonBg':'212027','lightButtonBgOver':'302a31',
'lightButtonBgRipple':'40333b','lightButtonFg':'dfb4c1',
'menuBg':'25222a','menuBgOver':'353039','menuBgRipple':'443942',
'menuIconFg':'c5b6be','menuIconFgOver':'f3ecee','menuSubmenuArrowFg':'bcb0b7',
'menuFgDisabled':'766d74','menuSeparatorFg':'3a343d',
'placeholderFg':'b6abb1','placeholderFgActive':'cbbbc2','inputBorderFg':'54464f',
'filterInputBorderFg':'51434c','filterInputInactiveBg':'302d35',
'titleBg':'1d1c22','titleBgActive':'242229','titleButtonBgOver':'332d35',
'titleButtonBgActive':'242229','titleButtonBgActiveOver':'383039',
'titleButtonFg':'b6abb1','titleButtonFgOver':'f3ecee','titleFg':'b6abb1','titleFgActive':'dfd5da',
'introTitleFg':'f3ecee','introDescriptionFg':'c3b9be',
'introCoverTopBg':'7b5969','introCoverBottomBg':'4f3c49',
'introCoverIconsFg':'c99aa9','introCoverPlaneTrace':'a67c8c',
'dialogsNameFg':'f3ecee','dialogsDateFg':'c3b9be','dialogsTextFg':'c3b9be',
'dialogsTextFgService':'deb1bf','dialogsVerifiedIconBg':'d8abb7','dialogsVerifiedIconFg':'201a20',
'dialogsSendingIconFg':'c3b9be','dialogsSentIconFg':'d8abb7',
'dialogsUnreadBg':'926273','dialogsUnreadBgMuted':'67535d','dialogsUnreadFg':'ffffff',
'dialogsBgOver':'302b33','dialogsOnlineBadgeFg':'d8abb7','dialogsDateFgOver':'d3c5cc',
'dialogsTextFgOver':'d3c5cc','dialogsTextFgServiceOver':'e7c1cd',
'dialogsVerifiedIconBgOver':'d8abb7','dialogsSentIconFgOver':'d8abb7',
'dialogsUnreadBgOver':'926273','dialogsUnreadBgMutedOver':'74606b',
'dialogsBgActive':'57404d','dialogsDraftFgActive':'f0bdcc',
'dialogsUnreadBgMutedActive':'9b7b8b','dialogsUnreadFgActive':'3a2a32',
'dialogsRippleBg':'39323a','dialogsRippleBgActive':'725360',
'historyTextOutFg':'f3ecee','historyLinkInFg':'e0afbe','historyLinkOutFg':'e8c0cb',
'historyOutIconFg':'dec0cb','historySendingOutIconFg':'cfb4c0',
'historyUnreadBarBg':'302b33','msgInBg':'302e35','msgOutBg':'57404d',
'msgInBgSelected':'755361','msgOutBgSelected':'80606f',
'msgInServiceFg':'dfadbd','msgOutServiceFg':'ebc1ce',
'msgInDateFg':'c3b9be','msgOutDateFg':'d3bec7',
'msgInReplyBarColor':'d8abb7','msgOutReplyBarColor':'e4bcc9',
}
avatars = ['795549','536c60','74653f','4b6368','66536f','7a5768','4c6864','805a4c']
for n, color in enumerate(avatars, 1):
    overrides[f'historyPeer{n}UserpicBg'] = color
    overrides[f'historyPeer{n}UserpicBg2'] = color

def transform(value):
    rgb = tuple(int(value[i:i+2], 16) / 255 for i in (0, 2, 4))
    h, sat, v = colorsys.rgb_to_hsv(*rgb)
    # Transform only blue/cyan. Preserve notification reds, success greens,
    # and other semantic or user identity colors.
    if 0.48 <= h <= 0.72 and sat >= 0.08:
        if v < 0.40:
            h, sat = 0.91, min(sat * .27, .18)
        elif sat < .24:
            h, sat = 0.91, sat * .30
        else:
            h, sat = 0.92, min(sat * .50, .38)
        rgb = colorsys.hsv_to_rgb(h, sat, v)
    return ''.join(f'{round(x*255):02x}' for x in rgb) + value[6:]

with zipfile.ZipFile(base) as archive:
    text = archive.read('colors.tdesktop-theme').decode('utf-8')
keys = set()
def replace(m):
    name, value = m.group(1), m.group(2)
    keys.add(name)
    if name in overrides:
        return name + ': #' + overrides[name] + (value[6:] if len(value) == 8 else '') + ';'
    return name + ': #' + transform(value) + ';'
text = re.sub(r'(?m)^(\w+):\s*#([0-9a-fA-F]{6}(?:[0-9a-fA-F]{2})?);', replace, text)
missing = set(overrides) - keys
if missing: raise SystemExit(f'Palette roles not found: {sorted(missing)}')
# PNG RGB(24,23,29), i.e. the Android chat background, without extra dependencies.
def chunk(kind, data):
    return struct.pack('>I',len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind+data)&0xffffffff)
png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR',struct.pack('>IIBBBBB',1,1,8,6,0,0,0)) + chunk(b'IDAT',zlib.compress(b'\x00\x18\x17\x1d\xff')) + chunk(b'IEND',b'')
with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
    for name, data in [('colors.tdesktop-theme', text.encode('utf-8')), ('background.png', png)]:
        info = zipfile.ZipInfo(name, (2024,1,1,0,0,0)); info.compress_type = zipfile.ZIP_DEFLATED
        archive.writestr(info, data)
print(f'Generated {out.name} with {len(keys)} explicit palette roles.')
