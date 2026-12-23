/**
 * Puts the focus on `element` when what had it is gone, as after revoking the only grant of a game.
 * The closing question returns the focus to its button first, so this waits for that.
 */
export const refocus = element => setTimeout(() => { if ([null, document.body].includes(document.activeElement)) element()?.focus({ preventScroll: true }) }, 350)
