const QUIET = 4, WIDTH = 640

/** A QR code from rows of 0 and 1: its size in modules with the quiet zone, whole pixels for each, and the dark ones as one path. */
export function drawCode(rows) {
  const size = rows.length + 2 * QUIET, module = Math.max(8, Math.floor(WIDTH / size))
  const dark = rows.flatMap((row, y) => [...row.matchAll(/1+/g)].map(({ 0: run, index }) => `M${index} ${y}h${run.length}v1h-${run.length}z`)).join('')
  return { size, pixels: module * size, quiet: QUIET, dark }
}
