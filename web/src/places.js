// Camera spots, metres in the campus frame: X south-east along the spine, Z south-west toward the motorway, Y = 0 at the plaza.
// back: how much further away to stand on tall screens. walk: where somebody on foot starts, height roughly; without it people arrive flying
export const PLACES = [
  { id: 'skyline', name: 'Skyline', eye: [-250, 150, 520], target: [30, 75, 0], back: 1.35 },
  { id: 'garden', name: 'Central garden', eye: [92, 2.4, 9], target: [0, 16, -26], walk: [92, 0, 9] },
  { id: 'central-bank', name: 'Central Bank', eye: [150, 90, -560], target: [-22, 172, -104], back: 1.25, walk: [-22, -7, -176], look: [-22, 40, -104] },
  { id: 'ziraat', name: 'Ziraat Bankası', eye: [-150, 45, 330], target: [-70, 92, 60], back: 1.2, walk: [-79, -7, 169], look: [-73, 38, 60] },
  { id: 'halkbank', name: 'Halkbank', eye: [250, 70, 430], target: [66, 100, 60], back: 1.02, walk: [73, -7, 170], look: [70, 38, 60] },
  { id: 'vakifbank', name: 'VakıfBank', eye: [176, 6, 330], target: [164, 88, 60], back: 1.15, walk: [162, -7, 168], look: [164, 30, 60] },
  { id: 'mosque', name: 'Mosque', eye: [476, 25, 92], target: [380, 8, -18], walk: [344, 0, -24], look: [385, 9, -18] },
  { id: 'piaz', name: 'Piaz', eye: [312.6, 1.75, -44.6], target: [306.5, 2, -58], walk: [313.2, 0, -45.2], look: [312, 2, -58] },
  { id: 'west-garden', name: 'West garden', eye: [-473, 5, 140], target: [-400, 12, 70], walk: [-476, -9, 150], look: [-400, 12, 70] },
  { id: 'above', name: 'From above', eye: [20, 900, 260], target: [20, 0, 0], back: 1.15 },
];
// text, models whose common top it stands on, own height
export const NAMES = [
  ['Central Bank', ['CBRT']], ['Ziraat Bankası', ['ZiraatA']], ['Halkbank', ['HalkA']], ['VakıfBank', ['VakifA']], ['VakıfBank', ['VakifB']], ['Kuveyt Türk', ['KuveytTurk']], ['Mosque', ['Mosque'], 24],
  ['Block A', ['BlockA']], ['Block G', ['BlockG']], ['Block H', ['BlockH']],
];
