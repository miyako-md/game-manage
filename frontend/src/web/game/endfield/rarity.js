/** The line under an operator's picture: the game's yellow for six stars, violet for five, a quiet one for the rest and for an unknown one. */
export const rarityTint = rarity => rarity >= 6 ? 'var(--line)' : rarity === 5 ? '#a77cf0' : 'var(--muted-foreground)'
