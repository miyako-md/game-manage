import { nteArt, sceneArt } from '../../app/art.js'
import { rolePictures } from './model.js'

/** A street of the city, the same one for the same name. It stands behind a character without an official picture. */
export const cityOf = name => sceneArt(`nte-city-${[...name || ''].reduce((sum, letter) => (sum * 31 + letter.codePointAt(0)) >>> 0, 7) % 10 + 1}`)
/** What the panel of a character shows (RoleArt.vue). */
export const panelArt = role => ({ look: 'poster', scene: [nteArt(role.name, 'poster')], figure: [nteArt(role.name)], faces: rolePictures(role), backdrop: cityOf(role.name) })
