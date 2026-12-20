import { CustomBuildingDef } from '../../mapData';

/**
 * High-detail OSM polygonal buildings with Google Street View verified facade colors,
 * roof colors, roof shapes, and heights along ul. Pszczyńska in Mikołów, Poland
 * (spatial zone x: -125..200, z: 255..880, from ul. Krakowska south to ul. Pszczyńska 44 / Słoneczna).
 *
 * Surveyed via 12 multi-angle Google Street View stops (north -> south):
 * - Historic downtown entry (Pszczyńska 1–8, Krakowska 12/14): Silesian red-brick and
 *   weathered taupe/olive-gray kamienice with dark slate gable roofs, plus dark-slate retail #6.
 * - Modern & commercial middle (Skotnica 2, Pszczyńska 5–12D, 24): cool light/slate gray
 *   commercial blocks, blue-glass Skotnica 2, coral-roofed #9, pale Lewiatan #11, and Shell #24.
 * - Interwar brick & renovated kamienice (Pszczyńska 15–25): classic red-brown Silesian brick
 *   (Żabka #17, corner #21, corner #23), warm beige #19 and sandy-beige Medica clinic #25.
 * - 1970s 5-story apartment blocks (Pszczyńska 26–34, 40 & Słoneczna 1): mustard-yellow #26,
 *   pale sage #28/#30, olive-beige/butter-yellow with terracotta balconies #32/#34, giant
 *   125m yellow-ochre/olive #40, and pale gray/yellow-bay MSM Słoneczna 1.
 * - Detached houses & retail (Strzechy 2a, 25b, 27, Długa 1–2, 36–44, Słoneczna 2):
 *   lime-green Ognisko corner, cream #25b, white-gray #27, terracotta-roofed Długa 1,
 *   burnt-rust #36, dark-brick #38, cool-gray Siłownia K8 #40A, and warm villas #42/#44.
 */
export const MIKOLOW_PSZCZYNSKA_BUILDINGS: readonly CustomBuildingDef[] = [
  // ul. Krakowska 12 (corner at ul. Pszczyńska West)
  // Street View s01: 3-story historic Silesian red-brown brick kamienica at NW corner, dark slate gable roof
  {
    x: 96.5,
    z: 265.5,
    w: 21,
    d: 19.8,
    h: 11.2,
    color: 0x8e4c3b,
    roofColor: 0x3e4248,
    style: 'brick',
    roofStyle: 'gable',
    polygon: [[88.9, 251.5], [104, 258], [105.7, 260.2], [106, 270.5], [99.7, 271.2], [99.2, 271.3], [99.2, 270.5], [94.2, 270.5], [94.4, 267.7], [93.3, 267.5], [88.4, 265.4], [85, 261.4]],
  },
  // Courtyard wing behind ul. Krakowska 12 / Pszczyńska 2
  // Attached 2.5-story historic courtyard wing west of Pszczyńska 2, muted beige-gray stucco
  {
    x: 93.7,
    z: 270,
    w: 15,
    d: 13.8,
    h: 8.6,
    color: 0xb6b0a2,
    roofColor: 0x4b4844,
    style: 'kamienica',
    roofStyle: 'gable',
    polygon: [[99.7, 271.2], [100, 274.5], [91.9, 274.9], [85.2, 275.2], [85, 261.4], [88.4, 265.4], [93.3, 267.5], [94.4, 267.7], [94.2, 270.5], [99.2, 270.5], [99.2, 271.3]],
  },
  // ul. Pszczyńska 1 (East)
  // Street View s01: historic 2.5-story red-brick upper / rusticated light stucco lower kamienica, dark gable roof
  {
    x: 126.5,
    z: 277.9,
    w: 13.3,
    d: 17.5,
    h: 9.8,
    color: 0x9e5842,
    roofColor: 0x453d38,
    style: 'brick',
    roofStyle: 'gable',
    polygon: [[122.7, 271.6], [125.3, 270.3], [134, 275.5], [129.6, 287.8], [120.7, 284.3]],
  },
  // ul. Pszczyńska 2 (West — Piekarnia Tradycja)
  // Street View s01: 3-story warm light gray-beige kamienica ("Tradycja Piekarnia 24h"), dark gable roof
  {
    x: 97.8,
    z: 279.6,
    w: 15.5,
    d: 16.7,
    h: 11.4,
    color: 0xbdb8ab,
    roofColor: 0x46484c,
    style: 'kamienica',
    roofStyle: 'gable',
    polygon: [[106, 270.5], [107.4, 287.2], [95.7, 287.2], [93.7, 287.2], [93.3, 284.6], [92.6, 279.5], [91.9, 274.9], [100, 274.5], [99.7, 271.2]],
  },
  // Courtyard annex behind ul. Pszczyńska 2/4 (West)
  // 2-story warm gray-taupe rear annex behind Pszczyńska 2–4
  {
    x: 85.6,
    z: 286.9,
    w: 16.1,
    d: 19.9,
    h: 7.4,
    color: 0xa8a294,
    roofColor: 0x4a4743,
    style: 'kamienica',
    roofStyle: 'gable',
    polygon: [[84.3, 294.7], [80.4, 293.8], [80.6, 288.9], [78.4, 288.7], [79, 281.1], [81.3, 281.4], [81.5, 276.7], [83.7, 277], [85.3, 278.6], [85.3, 279.7], [88.2, 279.7], [87.7, 284.7], [87.1, 290.1], [89.8, 290.4], [89.4, 292.8], [94.5, 293.7], [94, 296.6], [90.7, 296.1]],
  },
  // ul. Krakowska 14 (East corner behind Pszczyńska 1/3)
  // Street View s01: 3-story light warm beige-gray townhouse behind Pszczyńska 1, dark gable roof
  {
    x: 138.9,
    z: 290.2,
    w: 20.4,
    d: 24.3,
    h: 10.6,
    color: 0xc2b8a8,
    roofColor: 0x4c4540,
    style: 'kamienica',
    roofStyle: 'gable',
    polygon: [[134, 275.5], [146.7, 282.1], [148.4, 284.3], [148.7, 288.2], [145.5, 290.7], [143.4, 291.8], [136.5, 287.9], [135.4, 289.9], [137.1, 291.1], [138.7, 291.1], [143.7, 295.3], [139.6, 299.8], [136, 296.2], [135.6, 295.9], [133.4, 294.3], [128.3, 291.4], [129.6, 287.8]],
  },
  // ul. Pszczyńska 4 (West — AS Prasa)
  // Street View s01: 3-story weathered olive-taupe kamienica with clinker-brick ground floor, dark gable roof
  {
    x: 99.6,
    z: 294.5,
    w: 13.6,
    d: 12.6,
    h: 11.8,
    color: 0x9a9586,
    roofColor: 0x44474c,
    style: 'kamienica',
    roofStyle: 'gable',
    polygon: [[107.4, 287.2], [105.8, 299.1], [105.7, 299.8], [93.8, 297.9], [94, 296.6], [94.5, 293.7], [95.7, 287.2]],
  },
  // ul. Pszczyńska 3 (East)
  // Street View s01: 2-story weathered warm gray-taupe kamienica, dark charcoal-brown gable roof
  {
    x: 122.6,
    z: 295.8,
    w: 10,
    d: 15.7,
    h: 8.4,
    color: 0x9d9689,
    roofColor: 0x423d3a,
    style: 'kamienica',
    roofStyle: 'gable',
    polygon: [[120.1, 287.9], [127.6, 289.5], [125.1, 303.6], [117.6, 302]],
  },
  // Rear annex behind ul. Pszczyńska 3 (East)
  // 2-story taupe-gray rear courtyard building behind Pszczyńska 3
  {
    x: 134.3,
    z: 299.3,
    w: 10.4,
    d: 9.7,
    h: 6.2,
    color: 0xa49d90,
    roofColor: 0x484440,
    style: 'kamienica',
    roofStyle: 'flat',
    polygon: [[139.6, 299.8], [134.6, 305.6], [129.2, 300.8], [131.9, 297.8], [133.1, 298.8], [135.6, 295.9], [136, 296.2]],
  },
  // ul. Pszczyńska 6 (West)
  // Street View s01: 1-story dark charcoal-slate commercial building, dark reddish-brown pitched roof
  {
    x: 100.5,
    z: 301.3,
    w: 14.3,
    d: 10.6,
    h: 4.8,
    color: 0x575d66,
    roofColor: 0x5a3e38,
    style: 'retail',
    roofStyle: 'gable',
    polygon: [[105.8, 299.1], [106.8, 299.2], [105.6, 308.4], [92.5, 306.6], [93.4, 297.8], [93.8, 297.9], [105.7, 299.8]],
  },
  // ul. Pszczyńska 8 (West)
  // Street View s02: tall 4-story cool pale light-gray stucco townhouse, flat roof
  {
    x: 92.5,
    z: 316.7,
    w: 18.1,
    d: 19.6,
    h: 13.6,
    color: 0xd2d5d4,
    roofColor: 0x52575e,
    style: 'kamienica',
    roofStyle: 'flat',
    polygon: [[94.6, 309.3], [104.5, 311.8], [100.1, 328.9], [86.4, 325.4], [87.5, 321], [90.5, 321.8], [91.4, 318.6], [89.9, 318.2], [90.5, 316], [89, 315.6], [89.9, 312.2], [92.8, 312.9], [93.3, 310.8], [94.2, 311]],
  },
  // Residential block behind ul. Pszczyńska 8/12D (West)
  // 4-story light cool gray residential building behind Pszczyńska 10/12D, flat roof
  {
    x: 54.7,
    z: 328.7,
    w: 23,
    d: 22.2,
    h: 12.8,
    color: 0xc2c6c8,
    roofColor: 0x4e545b,
    style: 'blok',
    roofStyle: 'flat',
    polygon: [[44.5, 338], [46, 334], [46.9, 325.1], [48.3, 320.6], [50.2, 320.7], [52.1, 321.5], [54.2, 322.8], [54.9, 324.1], [55.1, 326.2], [57.3, 326.8], [56, 330.1], [58.4, 330.8], [61, 324], [67.5, 325.8], [62.8, 338.1], [59.1, 336.7], [56.3, 342.8]],
  },
  // ul. Pszczyńska 12D (West)
  // Street View s02: modern 4-story dark anthracite-charcoal & light gray apartment building, flat roof
  {
    x: 71.2,
    z: 333,
    w: 18.9,
    d: 16.9,
    h: 13.2,
    color: 0x525659,
    roofColor: 0x3e4246,
    style: 'blok',
    roofStyle: 'flat',
    polygon: [[67.5, 325.8], [67.9, 324.9], [71.8, 326.6], [71.2, 328.5], [73.4, 329.5], [74, 327.8], [81.1, 330.2], [78.7, 336], [76.4, 341.8], [70, 339.2], [68.8, 341.6], [62.2, 339], [62.8, 338.1]],
  },
  // ul. Skotnica 2 (East corner at ul. Pszczyńska)
  // Street View s02: 4-story modern blue-tinted glass & silver commercial office building, flat roof
  {
    x: 157.1,
    z: 338.1,
    w: 22.1,
    d: 30.9,
    h: 14,
    color: 0x4e7396,
    roofColor: 0x454d56,
    style: 'retail',
    roofStyle: 'flat',
    polygon: [[160.5, 333.2], [160, 331.6], [159.5, 330.7], [158.2, 330.1], [156.6, 330.1], [155.1, 330.8], [154.6, 332.1], [154.6, 332.8], [154.9, 334.3], [146, 358.7], [153.6, 361], [160.4, 349], [168.1, 341.1]],
  },
  // ul. Pszczyńska 5 (East)
  // Street View s02: 3-story light cool silver-gray commercial building with brown vertical ribs & glazed bay, flat roof
  {
    x: 132,
    z: 344.8,
    w: 34.2,
    d: 25.8,
    h: 11.2,
    color: 0xb7bcc2,
    roofColor: 0x4c4846,
    style: 'retail',
    roofStyle: 'flat',
    polygon: [[136.6, 332.4], [138.7, 335], [136.5, 337.1], [138.4, 339.8], [147.3, 342.6], [142, 358.2], [121.1, 354.2], [113.1, 353.3], [114.7, 350.6]],
  },
  // ul. Skotnica 4 (East behind Pszczyńska 5)
  // 3-story warm beige-gray residential building just behind Pszczyńska 5 on ul. Skotnica
  {
    x: 167.5,
    z: 348.6,
    w: 14.3,
    d: 15.4,
    h: 9.2,
    color: 0xc9c2b4,
    roofColor: 0x5a463d,
    style: 'kamienica',
    roofStyle: 'gable',
    polygon: [[168.1, 341.1], [174.7, 347.6], [167, 356.5], [160.4, 349]],
  },
  // ul. Pszczyńska 10 (West — Stomatologia / Gabinety Lekarskie)
  // Street View s02/s03: 4-story medium-light cool gray stucco building over brown brick base, flat roof
  {
    x: 77.4,
    z: 349.7,
    w: 21.4,
    d: 31.2,
    h: 13.5,
    color: 0xaab0b5,
    roofColor: 0x4c5258,
    style: 'blok',
    roofStyle: 'flat',
    polygon: [[78.7, 336], [88.4, 340.3], [76.6, 367.2], [67, 363], [76.4, 341.8]],
  },
  // Residential block behind ul. Pszczyńska 10 (West)
  // 4-story light cool gray multi-family block behind Pszczyńska 10, flat roof
  {
    x: 48.7,
    z: 355.8,
    w: 25.1,
    d: 34.4,
    h: 13,
    color: 0xc6cacd,
    roofColor: 0x4f555c,
    style: 'blok',
    roofStyle: 'flat',
    polygon: [[56.3, 342.8], [57.4, 343.3], [55, 348.4], [53.3, 347.9], [52.1, 350.5], [53.9, 351.1], [52, 356.1], [50.7, 356.2], [49.7, 358.9], [55, 361.3], [53.9, 364.4], [54.7, 364.6], [53.6, 372.4], [45.6, 371.4], [45.6, 369.8], [42.3, 368.5], [40.8, 370.4], [32.3, 367.1], [40.9, 347.2], [42.3, 347.5], [44.1, 343.3], [43, 342.8], [44.5, 338]],
  },
  // ul. Pszczyńska 7 (East — Kantor / Kebab Inn / Maxpol)
  // Street View s02/s03: 3-story cool slate-gray upper facade over dark clinker brick shops, stepped flat parapet
  {
    x: 121.4,
    z: 365.1,
    w: 38.1,
    d: 26.6,
    h: 11.2,
    color: 0x767f88,
    roofColor: 0x4d535a,
    style: 'kamienica',
    roofStyle: 'flat',
    polygon: [[142, 358.2], [137.7, 372.3], [126.8, 369.4], [120.8, 367.8], [115.3, 379.9], [103.9, 375.6], [112.3, 355.3], [113.1, 353.3], [121.1, 354.2]],
  },
  // ul. Pszczyńska 9 (East — Bar Tuan-Hang)
  // Street View s03: 2-story light cool gray commercial building with bright coral-terracotta pitched roof
  {
    x: 126.3,
    z: 386.8,
    w: 24.9,
    d: 34,
    h: 7.2,
    color: 0xb7bcc0,
    roofColor: 0xc45c4c,
    style: 'retail',
    roofStyle: 'gable',
    polygon: [[137.7, 372.3], [133.6, 383.7], [132.9, 387.2], [130.4, 400.8], [126.3, 399.2], [124.7, 403.4], [112.8, 398.7], [119.8, 381.7], [120.6, 379.8], [123.5, 378.3], [126.8, 369.4]],
  },
  // ul. Pszczyńska 11 (East — Lewiatan)
  // Street View s04: 1-story pale off-white/warm-gray Lewiatan supermarket pavilion, flat roof
  {
    x: 101.3,
    z: 400.9,
    w: 19.4,
    d: 14.7,
    h: 4.4,
    color: 0xd4d2cc,
    roofColor: 0x52575e,
    style: 'retail',
    roofStyle: 'flat',
    polygon: [[107.5, 407.2], [111.1, 398.7], [95, 392.5], [91.7, 401.2], [101.4, 404.9]],
  },
  // Commercial hall behind ul. Pszczyńska 11 (East — Chiński Market)
  // Street View s03/s04: 2-story medium-light cool gray retail hall ("Chiński Market"), flat roof
  {
    x: 114.7,
    z: 403.4,
    w: 17.2,
    d: 16.5,
    h: 7.4,
    color: 0xb4b8bc,
    roofColor: 0x464a50,
    style: 'retail',
    roofStyle: 'flat',
    polygon: [[124.7, 403.4], [120.8, 414.5], [107.5, 407.2], [111.1, 398.7], [111.4, 398], [112.8, 398.7]],
  },
  // ul. Pszczyńska 11a (East — produce pavilion)
  // Street View s04: 1-story dark brown-charcoal produce market kiosk in front of Lewiatan
  {
    x: 95.7,
    z: 405.5,
    w: 11.3,
    d: 8.5,
    h: 3.6,
    color: 0x5c534a,
    roofColor: 0x3e3b38,
    style: 'retail',
    roofStyle: 'gable',
    polygon: [[101.4, 404.9], [99.6, 409.7], [90.1, 406.1], [91.7, 401.2]],
  },
  // ul. Pszczyńska 15 (East)
  // Street View s05: 3-story warm beige-taupe upper stucco & red-brown brick ground floor kamienica, dark gable roof
  {
    x: 66.7,
    z: 463.6,
    w: 15.3,
    d: 15.9,
    h: 10.8,
    color: 0xb3a594,
    roofColor: 0x423e3b,
    style: 'brick',
    roofStyle: 'gable',
    polygon: [[63.8, 455.2], [74.2, 461], [70, 471.1], [58.9, 466.9]],
  },
  // ul. Pszczyńska 24 (West — Shell & Myjnia)
  // Street View s05: 1-story Shell gas station & car wash pavilion, silver-gray panels with yellow fascia/roof
  {
    x: 9.5,
    z: 478.1,
    w: 30.9,
    d: 20.7,
    h: 4.8,
    color: 0xc5c9cd,
    roofColor: 0xd9a621,
    style: 'retail',
    roofStyle: 'flat',
    polygon: [[25.3, 475.1], [0.2, 464.8], [-5.6, 478.8], [7.3, 484.1], [8.7, 480.2], [21.2, 485.5]],
  },
  // ul. Pszczyńska 17 (East — Żabka)
  // Street View s05: 3-story classic Silesian weathered red-brown brick & roughcast kamienica (Żabka), dark gable roof
  {
    x: 61.8,
    z: 482.7,
    w: 18.5,
    d: 24.9,
    h: 11.2,
    color: 0x8d523f,
    roofColor: 0x453b36,
    style: 'brick',
    roofStyle: 'gable',
    polygon: [[70, 471.1], [58.9, 466.9], [51.5, 488.1], [60.8, 491.7], [61.5, 491.8], [64.7, 484.5], [65.3, 484.7]],
  },
  // ul. Pszczyńska 13 (East rear)
  // 2-story 1920 Silesian brick residential building behind Pszczyńska 17
  {
    x: 89,
    z: 492.6,
    w: 14.2,
    d: 16.4,
    h: 7.4,
    color: 0xaa6448,
    roofColor: 0x483f3a,
    style: 'brick',
    roofStyle: 'gable',
    polygon: [[89.5, 490.1], [91.2, 486.3], [86.7, 484.2], [81.3, 495.7], [87, 498.3], [91.8, 500.6], [95.5, 493.1]],
  },
  // ul. Pszczyńska 19 (East)
  // Street View s05/s06: renovated 4-story warm light beige-gray stucco kamienica with striped maroon base, flat roof
  {
    x: 57,
    z: 498.2,
    w: 16.2,
    d: 21.6,
    h: 13.2,
    color: 0xc9c3b6,
    roofColor: 0x52575d,
    style: 'kamienica',
    roofStyle: 'flat',
    polygon: [[60.8, 491.7], [51.5, 488.1], [44.6, 505.8], [54.8, 509.7], [58.2, 500.9], [59.6, 501.5], [60.6, 499], [59, 498.4], [60.8, 493.8], [60.1, 493.5]],
  },
  // ul. Pszczyńska 13A (East rear)
  // Street View s04 bg: 4-story light gray/pale green residential block behind Pszczyńska 13/19, flat roof
  {
    x: 110,
    z: 500.8,
    w: 25.7,
    d: 29.2,
    h: 12.6,
    color: 0xc4cbc0,
    roofColor: 0x545a60,
    style: 'blok',
    roofStyle: 'flat',
    polygon: [[107.3, 486.9], [115.6, 490.8], [115, 492.1], [122.7, 495.7], [120.3, 500.8], [119.2, 500.3], [116.4, 506.2], [117.6, 506.8], [113.1, 516.1], [98, 509], [97, 508.5], [98.8, 504.7], [100.1, 505.3], [105.2, 494.5], [103.9, 493.9]],
  },
  // ul. Pszczyńska 21 (East — corner at ul. Jana Bluszcza)
  // Street View s06: iconic 4-story 1933 red-orange Silesian brick corner kamienica with stepped flat parapet
  {
    x: 49.6,
    z: 515.7,
    w: 15.7,
    d: 20.6,
    h: 13.6,
    color: 0xa45435,
    roofColor: 0x4a4543,
    style: 'brick',
    roofStyle: 'flat',
    polygon: [[52.9, 517.4], [55.8, 509.8], [54.8, 509.7], [44.6, 505.8], [40.1, 518], [40.4, 520.1], [52.5, 526.4], [55.6, 518.6]],
  },
  // ul. Młyńska 11 (West corner at ul. Pszczyńska)
  // Street View s06: large 2-story light cool gray concrete/plaster office & service hall, flat roof
  {
    x: -22.7,
    z: 526.4,
    w: 51.8,
    d: 37.8,
    h: 8.2,
    color: 0xbdbfbc,
    roofColor: 0x52585e,
    style: 'industrial',
    roofStyle: 'flat',
    polygon: [[-0.7, 517.7], [-43.8, 503.1], [-52.5, 529.4], [-17.8, 540.9], [-15, 532.3], [-6.5, 535.1]],
  },
  // ul. Pszczyńska 23 (East — corner at ul. Jana Bluszcza)
  // Street View s06/s07: 2-3 story modern orange-red terracotta brick corner building, flat roof
  {
    x: 43.8,
    z: 546.6,
    w: 11.4,
    d: 11.9,
    h: 8.8,
    color: 0xb85838,
    roofColor: 0x524c48,
    style: 'brick',
    roofStyle: 'flat',
    polygon: [[48.9, 545.1], [46.4, 543.8], [41.6, 541.3], [37.5, 549.5], [44.8, 553.2]],
  },
  // ul. Jana Bluszcza 4 (East behind Pszczyńska 23)
  // Street View s06 bg: 2-story 1920 red-brown Silesian brick house behind Pszczyńska 23, dark gable roof
  {
    x: 59,
    z: 555.1,
    w: 17.3,
    d: 15.5,
    h: 7.4,
    color: 0x8e4c38,
    roofColor: 0x463d38,
    style: 'brick',
    roofStyle: 'gable',
    polygon: [[57.1, 545.6], [53.4, 552.3], [52.6, 554.2], [55.8, 555.8], [55.7, 556.6], [60.6, 559.2], [60.8, 558.7], [65.5, 561.1], [69.9, 552.7]],
  },
  // ul. Pszczyńska 28 (West — 5-story apartment block)
  // Street View s07: 5-story 1978 apartment block, pale sage-green & off-white horizontal bands, flat roof
  {
    x: -64.8,
    z: 562.8,
    w: 20.4,
    d: 33.8,
    h: 16.2,
    color: 0xc8cdb8,
    roofColor: 0x585e64,
    style: 'blok',
    roofStyle: 'flat',
    polygon: [[-77.1, 574.3], [-67, 577.6], [-65.7, 573.3], [-65, 571.3], [-60.5, 558.3], [-59.9, 556.3], [-56.7, 547.3], [-66.6, 543.8]],
  },
  // ul. Pszczyńska 26 (West — 5-story apartment block)
  // Street View s07: 5-story 1978 apartment block, warm mustard-yellow / cream-yellow facade, flat roof
  {
    x: -23.7,
    z: 564,
    w: 33.9,
    d: 20.1,
    h: 16.2,
    color: 0xdcc984,
    roofColor: 0x585e64,
    style: 'blok',
    roofStyle: 'flat',
    polygon: [[-15.7, 564.7], [-24.5, 561.8], [-28.7, 560.4], [-28.2, 558.9], [-30.1, 558.2], [-30.7, 559.8], [-39.8, 556.7], [-43.1, 566.8], [-27.8, 571.8], [-12.5, 576.8], [-9.2, 566.9], [-13.6, 565.4], [-13.1, 563.9], [-15.2, 563.3]],
  },
  // ul. Pszczyńska 25 (East — Medica Clinic)
  // Street View s06/s07: 3-story 1915 sandy-beige & warm tan stucco clinic ("MEDICA"), gentle dark gable roof
  {
    x: 30.4,
    z: 567.4,
    w: 16.8,
    d: 23.2,
    h: 10.8,
    color: 0xcbb79f,
    roofColor: 0x4e5258,
    style: 'kamienica',
    roofStyle: 'gable',
    polygon: [[37.1, 563.2], [32.1, 559.5], [27.1, 557.7], [26.4, 560.3], [20.3, 577], [30.9, 580.9], [34.2, 571.3], [34.9, 569.3]],
  },
  // ul. Pszczyńska 30 (West — 5-story apartment block)
  // Street View s09 bg: 5-story 1978 apartment block matching estate palette (pale sage/off-white), flat roof
  {
    x: -76.1,
    z: 599.6,
    w: 20.3,
    d: 33.8,
    h: 16.2,
    color: 0xd4d6c4,
    roofColor: 0x585e64,
    style: 'blok',
    roofStyle: 'flat',
    polygon: [[-77.4, 607.3], [-72.9, 594.1], [-71.6, 594.5], [-70.9, 592.5], [-72.2, 592.1], [-69.2, 583.4], [-79.2, 580], [-89.5, 610.4], [-79.6, 613.8], [-78.1, 609.4], [-76.7, 609.9], [-76, 607.8]],
  },
  // Commercial corner at ul. Strzechy / Pszczyńska (East — Ognisko)
  // Street View s08: vibrant lime-chartreuse green commercial building ("Ognisko") with red top fascia, flat roof
  {
    x: 22.8,
    z: 603.8,
    w: 10.8,
    d: 11.6,
    h: 5.4,
    color: 0x829f2c,
    roofColor: 0x9c3c34,
    style: 'retail',
    roofStyle: 'flat',
    polygon: [[24.1, 609.6], [28.2, 601.5], [21.5, 598], [17.4, 606]],
  },
  // ul. Pszczyńska 32 North Wing (West — 5-story apartment block)
  // Street View s08: 5-story 1978 apartment block, warm olive-beige/tan stucco with terracotta balconies, flat roof
  {
    x: -27.2,
    z: 604.6,
    w: 15.1,
    d: 18.6,
    h: 16.5,
    color: 0xc8c49e,
    roofColor: 0x565c62,
    style: 'blok',
    roofStyle: 'flat',
    polygon: [[-23, 615.2], [-18.2, 599.9], [-28.4, 596.6], [-29.8, 600.9], [-30.5, 603.2], [-33.3, 612]],
  },
  // ul. Strzechy 2a (East behind Ognisko)
  // Street View s08: 2-story attached bright olive-lime commercial wing at Strzechy 2a, flat roof
  {
    x: 32.2,
    z: 608.2,
    w: 16.5,
    d: 14.7,
    h: 6.8,
    color: 0x8ca638,
    roofColor: 0x54595e,
    style: 'retail',
    roofStyle: 'flat',
    polygon: [[30, 603.4], [30.4, 602.6], [28.2, 601.5], [24.1, 609.6], [35.1, 615.4], [36.8, 616.2], [40.6, 608.8]],
  },
  // ul. Pszczyńska 25b (East — Canal+)
  // Street View s08: 2.5-story 2007 warm pale cream-beige house with dark charcoal gable roof
  {
    x: 27.1,
    z: 617.6,
    w: 16.1,
    d: 15.9,
    h: 8.8,
    color: 0xd8d3c3,
    roofColor: 0x44474a,
    style: 'domek',
    roofStyle: 'gable',
    polygon: [[30.1, 625.5], [35.1, 615.4], [24.1, 609.6], [19, 619.8]],
  },
  // ul. Pszczyńska 32 South Wing (West — 5-story apartment block)
  // Street View s08: southern 5-story wing of Pszczyńska 32, warm olive-beige with terracotta balconies, flat roof
  {
    x: -32.1,
    z: 620,
    w: 15.2,
    d: 18.5,
    h: 16.5,
    color: 0xc8c49e,
    roofColor: 0x565c62,
    style: 'blok',
    roofStyle: 'flat',
    polygon: [[-23, 615.2], [-33.3, 612], [-34.6, 616.2], [-35.4, 618.6], [-38.2, 627.3], [-28, 630.5]],
  },
  // ul. Pszczyńska 27 (East)
  // Street View s08: modernized 3-story crisp white & medium slate-gray house ("27"), flat roof
  {
    x: 21.6,
    z: 638.5,
    w: 14.9,
    d: 15.8,
    h: 10.2,
    color: 0xdadfe2,
    roofColor: 0x4b5158,
    style: 'kamienica',
    roofStyle: 'flat',
    polygon: [[19.1, 635], [17.9, 634.7], [15.4, 645.5], [27.2, 648.2], [30.3, 634.9], [19.8, 632.4]],
  },
  // ul. Pszczyńska 34 North Wing (West — 5-story apartment block)
  // Street View s08/s09: 5-story 1977 apartment block, pale butter-yellow with terracotta balcony bands, flat roof
  {
    x: -36.1,
    z: 648.3,
    w: 15.1,
    d: 19,
    h: 16.5,
    color: 0xd9cf96,
    roofColor: 0x565c62,
    style: 'blok',
    roofStyle: 'flat',
    polygon: [[-32.2, 659], [-27.1, 643.3], [-37.2, 640], [-38.5, 644.6], [-39.2, 646.8], [-42.2, 655.8]],
  },
  // ul. Pszczyńska 34 South Wing (West — 5-story apartment block)
  // Street View s09: southern 5-story wing of Pszczyńska 34, pale butter-yellow with terracotta balconies, flat roof
  {
    x: -41,
    z: 663.5,
    w: 14.8,
    d: 18.2,
    h: 16.5,
    color: 0xd9cf96,
    roofColor: 0x565c62,
    style: 'blok',
    roofStyle: 'flat',
    polygon: [[-37, 674], [-32.2, 659], [-42.2, 655.8], [-43.4, 659.7], [-44, 661.8], [-47, 670.8]],
  },
  // ul. Długa 1 (East corner — Stomatologia)
  // Street View s09: 1.5-story pale cream-sage stucco corner house with bright orange-terracotta tile gable roof
  {
    x: 19,
    z: 670.3,
    w: 13.9,
    d: 21.3,
    h: 6.8,
    color: 0xdadcc9,
    roofColor: 0xb65434,
    style: 'domek',
    roofStyle: 'gable',
    polygon: [[14.2, 674.9], [14.2, 678.9], [22.7, 678.9], [22.7, 674.9], [25.5, 674.9], [25.5, 673.1], [25.4, 665.9], [22.5, 665.9], [22.4, 657.6], [14.2, 657.6], [14.2, 668], [11.6, 668], [11.7, 675]],
  },
  // ul. Długa 2 (East corner)
  // Street View s10: 2-story light cool off-white/gray stucco corner house behind brown concrete fence, low dark roof
  {
    x: 21,
    z: 705.5,
    w: 10.6,
    d: 15.1,
    h: 7.4,
    color: 0xd4d7d8,
    roofColor: 0x4d5258,
    style: 'domek',
    roofStyle: 'flat',
    polygon: [[15.7, 712.9], [26.1, 713], [26.3, 698], [15.9, 697.9]],
  },
  // ul. Bandurskiego 26 (West corner near Pszczyńska 36)
  // Street View s10: 2.5-story 1949 muted warm beige-gray residential house behind Pszczyńska 36, dark gable roof
  {
    x: -45.6,
    z: 723.2,
    w: 15,
    d: 15.4,
    h: 8.6,
    color: 0xcdc4b4,
    roofColor: 0x4c4540,
    style: 'domek',
    roofStyle: 'gable',
    polygon: [[-45.2, 721.9], [-43.6, 718.2], [-52.6, 714.4], [-56.9, 725], [-45.7, 729.8], [-44, 726], [-42.6, 725.8], [-41.9, 724.6], [-41.9, 724], [-42.4, 723.2], [-44.4, 722.4]],
  },
  // ul. Pszczyńska 36 (West corner at ul. Bandurskiego)
  // Street View s10: 1.5-story 1900 rich burnt-terracotta/rust orange stucco house, dark charcoal gable roof
  {
    x: -34.2,
    z: 729.6,
    w: 9.5,
    d: 13.4,
    h: 6.5,
    color: 0xa45134,
    roofColor: 0x3f4348,
    style: 'domek',
    roofStyle: 'gable',
    polygon: [[-38.7, 735], [-33.8, 734.8], [-29.5, 734.8], [-29.8, 721.6], [-39, 721.8]],
  },
  // ul. Pszczyńska 38 (West)
  // Street View s10: 2-story 1926 historic dark red-brown Silesian brick building, flat/low dark roof
  {
    x: -36.2,
    z: 748,
    w: 10.2,
    d: 10.4,
    h: 7.4,
    color: 0x824c38,
    roofColor: 0x443e3a,
    style: 'brick',
    roofStyle: 'flat',
    polygon: [[-39.2, 752.8], [-29.1, 752.5], [-29.5, 742.4], [-38.9, 742.6], [-38.8, 747.8], [-38.8, 748.8], [-39.3, 748.8]],
  },
  // ul. Pszczyńska 40A (West — Siłownia K8)
  // Street View s11: 2-story 1974 medium cool gray modern concrete/stucco gym ("Pszczyńska 40A"), flat roof
  {
    x: -30.3,
    z: 775.2,
    w: 21.1,
    d: 17.5,
    h: 6.8,
    color: 0x94989c,
    roofColor: 0x4c5156,
    style: 'retail',
    roofStyle: 'flat',
    polygon: [[-23.1, 783.9], [-19.8, 771.3], [-37.6, 766.4], [-40.9, 779.1]],
  },
  // Detached house east of ul. Pszczyńska near z=781
  // Street View s11: 2-story warm tan-ochre house behind wooden picket fence on East side, dark gable roof
  {
    x: 44.5,
    z: 781,
    w: 7.6,
    d: 9,
    h: 6.6,
    color: 0xc8a97e,
    roofColor: 0x46484d,
    style: 'domek',
    roofStyle: 'gable',
    polygon: [[47.5, 777.6], [42.4, 775.9], [39.9, 783.2], [45, 784.9], [45.4, 784], [46.6, 780.4]],
  },
  // ul. Pszczyńska 40 (West — 125m-long 5-story apartment block)
  // Street View s10/s11: massive 5-story yellow-ochre & olive-green banded apartment block, flat roof
  {
    x: -69.9,
    z: 797.5,
    w: 125.1,
    d: 40.6,
    h: 16.5,
    color: 0xc8bf78,
    roofColor: 0x555b5e,
    style: 'blok',
    roofStyle: 'flat',
    polygon: [[-133.5, 779.6], [-125.8, 781.6], [-113.2, 784.9], [-101.8, 787.9], [-89.8, 791], [-78, 794.1], [-66.2, 797.2], [-61.1, 798.5], [-60.2, 794.8], [-52.9, 796.7], [-40.3, 800], [-29.4, 802.9], [-16, 806.4], [-11.7, 807.5], [-15, 820.2], [-63.2, 807.6], [-64.2, 811.1], [-136.8, 792.1]],
  },
  // ul. Słoneczna 1 (East — 5-story MSM apartment block)
  // Street View s12: 5-story 1986 apartment block ("MSM Słoneczna 1"), cool pale gray with butter-yellow bay balconies, flat roof
  {
    x: 25.5,
    z: 822.7,
    w: 24.7,
    d: 37.9,
    h: 16.2,
    color: 0xcfd4d6,
    roofColor: 0x4b5158,
    style: 'blok',
    roofStyle: 'flat',
    polygon: [[18.4, 827], [14.1, 835.5], [25.9, 841.6], [30.5, 833.1], [30.5, 832.7], [29.7, 832.3], [29.5, 832], [38.8, 813.2], [30.7, 809.3], [31.1, 808.4], [31, 808], [22.4, 803.7], [16.4, 815.6], [24.5, 819.8], [23.9, 821.2], [22.8, 820.9], [19.6, 827.3], [18.8, 826.8]],
  },
  // ul. Pszczyńska 42 (West)
  // Street View s12: 3-story 1964 light warm-gray villa behind dark picket fence, terracotta-red hipped roof
  {
    x: -41.2,
    z: 837.5,
    w: 16.1,
    d: 17.9,
    h: 9.6,
    color: 0xc8c6be,
    roofColor: 0xa24535,
    style: 'domek',
    roofStyle: 'hipped',
    polygon: [[-38.5, 849.4], [-33.7, 833.3], [-39.7, 831.5], [-40.2, 833.1], [-45.5, 831.5], [-49.8, 846.1]],
  },
  // ul. Słoneczna 2 (East)
  // Street View s12: 2-story 1970 warm cream-beige detached house near Słoneczna, dark brown-slate gable roof
  {
    x: 25.1,
    z: 868.7,
    w: 11.7,
    d: 12,
    h: 7.2,
    color: 0xdfd6c3,
    roofColor: 0x48423d,
    style: 'domek',
    roofStyle: 'gable',
    polygon: [[25.7, 864.6], [25.4, 864.8], [22.8, 863.4], [19.7, 869.4], [23.4, 871.2], [22.1, 874], [24.9, 875.4], [26.1, 873], [27.9, 873.8], [31.4, 866.8], [26.3, 864], [25.9, 864]],
  },
  // ul. Pszczyńska 44 (West)
  // Street View s12: 2-story 1964 warm beige-tan detached house at south end, dark brown gable roof
  {
    x: -56.3,
    z: 872.7,
    w: 11.6,
    d: 11.8,
    h: 7.2,
    color: 0xd4c7b0,
    roofColor: 0x4e3c32,
    style: 'domek',
    roofStyle: 'gable',
    polygon: [[-53.2, 878.6], [-50.5, 869.6], [-59.4, 866.8], [-62.1, 875.8]],
  },
];
