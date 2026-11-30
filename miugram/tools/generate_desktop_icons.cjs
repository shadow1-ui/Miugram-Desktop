// Recreate desktop monochrome style masks from Miugram's shared line icons.
// Run from /data with Node and sharp installed; resources are checked in.
const fs = require('fs');
const path = require('path');
const sharp = require('sharp');
const root = path.resolve(__dirname, '../..');
const mapping = require('./desktop_icon_map.json');
(async () => {
  for (const [name, source] of Object.entries(mapping)) {
    const svg = fs.readFileSync(path.join(root, 'miugram/design-reference/icon-vectors', `${source}.svg`));
    for (const scale of [1, 2, 3]) {
      const suffix = scale === 1 ? '' : `@${scale}x`;
      const output = path.join(root, 'Telegram/Resources/icons/menu', `${name}${suffix}.png`);
      await sharp(svg, { density: 72 * scale }).resize(24 * scale, 24 * scale)
        .flatten({ background: '#000000' }).removeAlpha().png().toFile(output);
    }
  }
  const panels = require('./desktop_panel_icons.json');
  for (const [name, [source, size, glyphSize = 24]] of Object.entries(panels)) {
    const svg = fs.readFileSync(path.join(root, 'miugram/design-reference/icon-vectors', `${source}.svg`));
    for (const scale of [1, 2, 3]) {
      const suffix = scale === 1 ? '' : `@${scale}x`;
      const output = path.join(root, 'Telegram/Resources/icons', `${name}${suffix}.png`);
      const glyph = await sharp(svg, { density: 72 * scale }).resize(glyphSize * scale, glyphSize * scale).png().toBuffer();
      await sharp({ create: { width: size * scale, height: size * scale, channels: 3, background: '#000' } })
        .composite([{ input: glyph, gravity: 'centre' }]).removeAlpha().png().toFile(output);
    }
  }
  console.log(`Generated ${Object.keys(mapping).length} menu and ${Object.keys(panels).length} panel icons at three scales.`);
})().catch(error => { console.error(error); process.exit(1); });
