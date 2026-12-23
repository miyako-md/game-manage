import { operatorArtwork } from '../../../endfield-reports.js'

/**
 * The pictures of one operator: `figure` is the official upright one, `faces` the small square portrait. A new operator
 * has only the square one, which must not be stretched over a whole card.
 */
export function artOf(operator) {
  const face = operatorArtwork(operator), figure = operatorArtwork(operator, { portrait: true })
  return { figure: [figure].filter(url => url && url !== face), faces: [face].filter(Boolean) }
}
