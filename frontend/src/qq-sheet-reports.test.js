import assert from 'node:assert/strict'
import test from 'node:test'
import { createPictures } from './qq-sheet/pictures.js'
import { columnName, isReport, landPicture, percentParts, reportTop } from './qq-sheet/report-sheet.js'

test('the top shows the approved scene, else the wide one of the game', () => {
  const pictures = createPictures({ art: ['scene-wuwa-place-10', 'scene-wuwa', 'scene-nte', 'scene-endfield', 'scene-endfield-steel', 'endfield-full-chen', 'scene-endfield-dam'] })
  assert.deepEqual(reportTop(pictures, 'lands', 'wuthering_waves'), { src: '/art/scene-wuwa-place-10.webp', at: '62% 50%' })
  assert.equal(reportTop(pictures, 'income', 'wuthering_waves').src, '/art/scene-wuwa.webp')
  assert.equal(reportTop(pictures, 'cars', 'nte').src, '/art/scene-nte.webp')
  const top = reportTop(pictures, 'challenges', 'endfield')
  assert.deepEqual([top.src, top.figure, top.light, top.style.width], ['/art/scene-endfield-steel.webp', '/art/endfield-full-chen.webp', .4, '1380px'])
  // The dark ground belongs to its figure: without her the picture is the scene of the game.
  assert.deepEqual(reportTop(pictures, 'medals', 'endfield'), { src: '/art/scene-endfield.webp', at: '50% 40%' })
})

test('only the twelve kinds of these pictures have such a top', () => {
  assert.equal(['lands', 'combat', 'income', 'areas', 'achievements', 'houses', 'cars', 'teams', 'regions', 'challenges', 'ship', 'medals'].every(isReport), true)
  assert.equal(['pulls', 'role', 'tip', 'toString'].some(isReport), false)
})

test('a region shows its own land, an unknown one the game', () => {
  const pictures = createPictures({ art: ['scene-wuwa-land-shores', 'scene-wuwa'] })
  assert.equal(landPicture(pictures, '黑海岸'), '/art/scene-wuwa-land-shores.webp')
  assert.equal(landPicture(pictures, '没有这个地区'), '/art/scene-wuwa.webp')
})

test('a percentage has large whole numbers, a word stays as it is', () => {
  assert.deepEqual(['66.56%', '100%', '未知', ''].map(percentParts), [['66', '.56%'], ['100', '%'], null, null])
})

test('the long names of the columns break between words', () => {
  assert.deepEqual([columnName('装备制造模板'), columnName('宝箱')], [['装备制造', '模板'], ['宝箱']])
})
