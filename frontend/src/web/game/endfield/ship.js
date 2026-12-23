import { rows } from './profile.js'
/** Where this site starts to suggest a rest. The game publishes no such line. */
export const LOW_MOOD = 20
export const isTired = operator => operator.mood_percent != null && operator.mood_percent < LOW_MOOD
/** How many operators a room has. A source that says nothing about them does not make it an empty room. */
export const staffNote = room => rows(room.operators).length ? `进驻 ${rows(room.operators).length} 名干员` : room.operators_available === true ? '空闲舱室' : '进驻情况未知'
