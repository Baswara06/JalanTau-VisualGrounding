// GPS position from the EXIF block of a JPEG, or null. Other formats count as untagged.
async function gpsOf(file) {
  try {
    const view = new DataView(await file.slice(0, 256 * 1024).arrayBuffer());
    if (view.getUint16(0) !== 0xffd8) return null;
    let at = 2;
    while (view.getUint16(at) !== 0xffe1 || view.getUint32(at + 4) !== 0x45786966) {
      if (view.getUint8(at) !== 0xff || view.getUint16(at) === 0xffda) return null;
      at += 2 + view.getUint16(at + 2);
    }
    const tiff = at + 10;
    const little = view.getUint16(tiff) === 0x4949;
    const u16 = (o) => view.getUint16(tiff + o, little);
    const u32 = (o) => view.getUint32(tiff + o, little);
    const tags = (ifd) => new Map(Array.from({ length: u16(ifd) }, (_, i) => [u16(ifd + 2 + i * 12), ifd + 10 + i * 12]));
    const gps = tags(u32(tags(u32(4)).get(0x8825)));
    const degrees = (ref, value, negative) => {
      const start = u32(gps.get(value));
      const [d, m, s] = [0, 8, 16].map((o) => u32(start + o) / u32(start + o + 4));
      const sign = String.fromCharCode(view.getUint8(tiff + gps.get(ref))) === negative ? -1 : 1;
      return sign * (d + m / 60 + s / 3600);
    };
    const lat = degrees(1, 2, "S");
    const lon = degrees(3, 4, "W");
    return Number.isFinite(lat) && Number.isFinite(lon) && (lat || lon) ? { lat, lon } : null;
  } catch {
    return null; // no GPS block, or a damaged one
  }
}
