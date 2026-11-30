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
# The bundled theme preserves upstream palette roles and is reproducible.
import json, re, subprocess, sys, tempfile, zipfile
base = root / 'Telegram/Resources/night.tdesktop-theme'
theme = root / 'Telegram/Resources/miugram.tdesktop-theme'
with zipfile.ZipFile(base) as original, zipfile.ZipFile(theme) as candidate:
    assert candidate.testzip() is None
    assert set(candidate.namelist()) == {'colors.tdesktop-theme', 'background.png'}
    baseline = original.read('colors.tdesktop-theme').decode('utf-8')
    body = candidate.read('colors.tdesktop-theme').decode('utf-8')
    background = candidate.read('background.png')
    assert background.startswith(b'\x89PNG\r\n\x1a\n')
entries = re.findall(r'(?m)^(\w+):\s*(\S+);', body)
original_entries = re.findall(r'(?m)^(\w+):\s*(\S+);', baseline)
assert [k for k, _ in entries] == [k for k, _ in original_entries]
values = dict(entries)
assert len(values) == len(entries) >= 400
for name, value in entries:
    assert re.fullmatch(r'#[0-9a-fA-F]{6}(?:[0-9a-fA-F]{2})?|\w+', value), (name, value)
def resolve(name, seen=()):
    assert name not in seen, ('palette reference cycle', name)
    value = values[name]
    if value.startswith('#'):
        return value
    assert value in values, (name, value)
    return resolve(value, seen + (name,))
def lum(value):
    rgb = [int(value[i:i+2], 16) / 255 for i in (1,3,5)]
    linear = [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in rgb]
    return .2126 * linear[0] + .7152 * linear[1] + .0722 * linear[2]
for fg, bg in (
    ('windowFg','windowBg'), ('windowSubTextFg','windowBg'),
    ('activeButtonFg','activeButtonBg'), ('dialogsNameFg','dialogsBg'),
    ('dialogsTextFg','dialogsBg'), ('dialogsUnreadFg','dialogsUnreadBg'),
    ('historyTextInFg','msgInBg'), ('historyTextOutFg','msgOutBg'),
    ('msgInDateFg','msgInBg'), ('msgOutDateFg','msgOutBg'),
    ('historyLinkInFg','msgInBg'), ('historyLinkOutFg','msgOutBg'),
    *(( 'historyPeerUserpicFg', f'historyPeer{i}UserpicBg') for i in range(1,9)),
):
    a, b = resolve(fg), resolve(bg)
    assert len(a) == len(b) == 7, (fg, bg, 'test requires opaque colors')
    a, b = lum(a), lum(b)
    contrast = (max(a,b) + .05) / (min(a,b) + .05)
    assert contrast >= 4.5, (fg, bg, contrast)
# Check that the executable icon has all normal Windows icon sizes and the
# welcome logo is bundled, without requiring Pillow in the source-only CI job.
for path in sorted((root / 'Telegram/Resources/art/miugram').glob('0*.ico')):
    with path.open('rb') as stream:
        header = stream.read(6)
        reserved, kind, count = struct.unpack('<HHH', header)
        assert reserved == 0 and kind == 1 and count == 7, path
        sizes = set()
        for _ in range(count):
            entry = stream.read(16)
            assert len(entry) == 16, path
            sizes.add((entry[0] or 256, entry[1] or 256))
        assert sizes == {(s,s) for s in (16,24,32,48,64,128,256)}, path
assert len(list((root / 'Telegram/Resources/art/miugram').glob('0*.ico'))) == 4
icon_map = json.loads((root / 'miugram/tools/desktop_icon_map.json').read_text())
assert len(icon_map) >= 30
for name, vector in icon_map.items():
    assert (root / 'miugram/design-reference/icon-vectors' / (vector + '.svg')).is_file()
    for scale in (1, 2, 3):
        suffix = '' if scale == 1 else f'@{scale}x'
        path = root / 'Telegram/Resources/icons/menu' / (name + suffix + '.png')
        with path.open('rb') as stream:
            data = stream.read(26)
        assert data[:8] == b'\x89PNG\r\n\x1a\n', path
        assert struct.unpack('>II', data[16:24]) == (24 * scale, 24 * scale), path
        assert data[25] == 2, (path, 'expected RGB mask')
panel_icons = json.loads((root / 'miugram/tools/desktop_panel_icons.json').read_text())
assert len(panel_icons) >= 19
for name, definition in panel_icons.items():
    vector, size = definition[:2]
    assert len(definition) in (2, 3) and (len(definition) == 2 or 0 < definition[2] <= size)
    assert (root / 'miugram/design-reference/icon-vectors' / (vector + '.svg')).is_file()
    for scale in (1, 2, 3):
        suffix = '' if scale == 1 else f'@{scale}x'
        path = root / 'Telegram/Resources/icons' / (name + suffix + '.png')
        with path.open('rb') as stream:
            data = stream.read(26)
        assert data[:8] == b'\x89PNG\r\n\x1a\n', path
        assert struct.unpack('>II', data[16:24]) == (size * scale, size * scale), path
        assert data[25] == 2, (path, 'expected RGB mask')
qrc = ET.parse(root / 'Telegram/Resources/qrc/telegram/telegram.qrc')
assert any(n.get('alias') == 'miugram.tdesktop-theme' for n in qrc.iter('file'))
assert any(n.get('alias') == 'art/miugram/welcome.png' for n in qrc.iter('file'))
with tempfile.TemporaryDirectory() as tmp:
    result = Path(tmp) / 'theme.zip'
    subprocess.run([sys.executable, str(root / 'miugram/tools/generate_desktop_theme.py'), str(result)], check=True, stdout=subprocess.DEVNULL)
    assert result.read_bytes() == theme.read_bytes(), 'Generate and commit the latest theme asset'
# Fresh installs choose Miugram before following the host system theme; existing
# profiles return at the guard and are never forced to change their preference.
localstorage = (root / 'Telegram/SourceFiles/storage/localstorage.cpp').read_text()
start = localstorage.index('bool ApplyDefaultNightMode() {')
end = localstorage.index('Window::Theme::Saved readThemeAfterSwitch()', start)
initial_theme = localstorage[start:end]
assert initial_theme.index('|| _themeKeyLegacy') < initial_theme.index('setSystemDarkModeEnabled(false)')
assert initial_theme.index('setSystemDarkModeEnabled(false)') < initial_theme.index('ToggleNightMode(u":/gui/miugram.tdesktop-theme"_q)')
# Guard against accidentally restoring upstream paths/handlers in the fork.
version = (root / 'Telegram/SourceFiles/core/version.h').read_text()
assert 'AppName = "Miugram"' in version and 'AppFile = "Miugram"' in version
assert 'AppNameOld = "Miugram Legacy"' in version
launcher = (root / 'Telegram/SourceFiles/core/launcher.cpp').read_text()
assert 'setApplicationName(u"Miugram"_q)' in launcher
assert 'u"TelegramForcePortable"_q' not in launcher
windows_id = (root / 'Telegram/SourceFiles/platform/win/windows_app_user_model_id.cpp').read_text()
assert 'Miugram.MiugramDesktop' in windows_id
assert 'Telegram Desktop/Telegram.lnk' not in windows_id
app = (root / 'Telegram/SourceFiles/core/application.cpp').read_text()
auto = app.split('void Application::autoRegisterUrlScheme()', 1)[1].split('void Application::showAccount', 1)[0]
assert 'Platform::IsWindows()' in auto and 'return;' in auto
assert '.shortAppName = u"tdesktop"_q' not in app
print('Reference images, icon masks, theme contrast and identity guards: OK (this is not a build).')
