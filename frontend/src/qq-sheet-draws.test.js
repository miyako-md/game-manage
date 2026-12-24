import assert from 'node:assert/strict'
import test from 'node:test'
import { drawCells, drawHero, drawPicture, noteLines } from './qq-sheet/draw-sheet.js'
import { createPictures } from './qq-sheet/pictures.js'

test('every pull has a mark: solid for what was wanted, hollow for another best one, an outline for what is certain', () => {
  const cells = drawCells({ cells: 5, left: 2, marks: [{ pull: 2, hit: false }, { pull: 5, hit: true }] })
  assert.deepEqual(cells.map(cell => cell.look), ['', 'x', '', '', 'u', 'l', 'l'])
  assert.deepEqual(cells.map(cell => cell.number), ['', 2, '', '', 5, '', ''])
  assert.equal(drawCells({ cells: 500, left: 0, marks: [] }).length, 500)
})

test('a sentence with a command starts a line, the others follow each other', () => {
  const words = noteLines(['一。', '二。', '看规划，发 `鸣潮 抽卡规划`']).map(line => line.map(part => [part.text, part.command]))
  assert.deepEqual(words, [[['一。', false], ['二。', false]], [['看规划，发 ', false], ['鸣潮 抽卡规划', true], ['', false]]])
})

test('the top shows the character, else a scene of the game', () => {
  const pictures = createPictures({ art: ['wuwa-scene-changli', 'scene-wuwa', 'nte-poster-zhenhong', 'scene-nte', 'scene-nte-city-3', 'endfield-full-yvonne', 'endfield-full-gilberta', 'scene-endfield-steel', 'scene-endfield-dam', 'scene-endfield'] })
  assert.deepEqual(drawHero(pictures, 'plan', 'wuthering_waves', '长离'), { src: '/art/wuwa-scene-changli.webp', at: '50% 34%' })
  assert.equal(drawHero(pictures, 'pulls', 'wuthering_waves', '散华').src, '/art/scene-wuwa.webp')
  assert.deepEqual(drawHero(pictures, 'pulls', 'nte', '真红'), { src: '/art/nte-poster-zhenhong.webp', at: '50% 4%' })
  const pulls = drawHero(pictures, 'pulls', 'endfield', '伊冯'), plan = drawHero(pictures, 'plan', 'endfield', '洁尔佩塔')
  assert.deepEqual([pulls.src, pulls.light, plan.src, plan.light], ['/art/scene-endfield-steel.webp', .42, '/art/scene-endfield-dam.webp', .5])
  // As approved: the plan's figure is 980 wide and starts 60 pixels above the edge.
  assert.deepEqual([plan.style.width, plan.style.top], ['980px', '-60px'])
  assert.equal(drawHero(pictures, 'pulls', 'endfield', '').figure, undefined)
  assert.equal(drawHero(pictures, 'trial', 'nte').src, '/art/scene-nte-city-3.webp')
})

test('a character has its card, a weapon its icon, and neither an empty frame', () => {
  const icon = 'https://web-static.kurobbs.com/a.png', face = 'https://web-static.kurobbs.com/b.png'
  const pictures = createPictures({ art: ['wuwa-card-changli', 'nte-card-zhenhong'], images: [icon, face] })
  const role = { name: '长离', art: '长离', icon: face, big: null }
  assert.equal(drawPicture(pictures, 'wuthering_waves', role), '/art/wuwa-card-changli.webp')
  assert.equal(drawPicture(pictures, 'wuthering_waves', role, true), face)
  assert.equal(drawPicture(pictures, 'nte', { name: '真红', art: '真红', icon: face }, true), '/art/nte-card-zhenhong.webp')
  assert.equal(drawPicture(pictures, 'wuthering_waves', { name: '示例', art: '', icon, big: icon, item: true }), icon)
  assert.equal(drawPicture(pictures, 'endfield', { name: '示例', art: '', icon: null, big: null }), '')
})
