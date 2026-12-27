import { archiveCovers, archiveIcons } from './archive-games.js'

// Publisher artwork is loaded from official sites or their official app-store listings.
// These external images retain their owners' rights; see public/game-icons/sources.json.
export const officialGameIcons = Object.freeze({
  ...archiveIcons,
  "wuthering_waves": "https://is1-ssl.mzstatic.com/image/thumb/Purple211/v4/2d/ec/31/2dec3156-fd95-b0cb-f686-4d413151bbc9/AppIcon-0-0-1x_U007emarketing-0-8-0-85-220.png/512x512bb.jpg",
  "nte": "https://is1-ssl.mzstatic.com/image/thumb/Purple221/v4/89/67/dc/8967dc31-ed86-3907-2306-8a2d09c51e60/AppIcon-0-0-1x_U007emarketing-0-8-0-85-220.png/512x512bb.jpg",
  "endfield": "https://is1-ssl.mzstatic.com/image/thumb/Purple221/v4/7f/73/70/7f7370d4-6f46-19fe-0941-b24e9713f5e2/AppIcon-0-0-1x_U007emarketing-0-8-0-85-220.png/512x512bb.jpg"
})

export const officialGameIconFallbacks = Object.freeze({
  "wuthering_waves": [
    "https://wutheringwaves.kurogames.com/static4.0/favicon.ico"
  ],
  "endfield": [
    "https://web.hycdn.cn/endfield/official-v4/_next/static/media/share.dc935341.jpg"
  ]
})

// General game illustrations only; these do not identify a current version or event.
export const officialGameBanners = Object.freeze({
  "arknights": [archiveCovers.arknights],
  "star_rail": [archiveCovers.star_rail],
  "wuthering_waves": [
    "https://wutheringwaves.kurogames.com/static4.0/assets/main-bg-7d3fbb99.jpg"
  ],
  "nte": [
    "https://nte.perfectworld.com/public/images/share.jpg"
  ],
  "endfield": []
})
