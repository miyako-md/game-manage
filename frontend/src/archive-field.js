// Validate selected display fields before requesting a preview, including on
// cloud installations. Match _text() in draw_archive.py after normalisation.
export function isArchiveText(value, max=128) {
  return typeof value === 'string' && value.length <= max && !!value.trim() &&
    !/[\p{C}\p{Zl}\p{Zp}]/u.test(value) &&
    !/:\/\/|\bwww\.|(?:authkey|token|cookie|session[_-]?id|authorization|password|api[_-]?key)\s*[:=]/i.test(value.normalize('NFKC'))
}
