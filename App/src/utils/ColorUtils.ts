export default class ColorUtils {

  static IMAGE_GRADIENT = 'linear-gradient(rgba(0,0,0,0), rgba(0,0,0,1))'

  static PASTEL_COLORS = [
    '#F7C5D0', // rose poudré
    '#FFD8AE', // pêche
    '#FFF0A8', // jaune doux
    '#C9E8BE', // vert menthe
    '#A8E4E0', // turquoise
    '#BBD7F7', // bleu ciel
    '#D6C4F2', // lavande
    '#F0C4E6',  // lilas
  ]

  /** Pick a stable pastel color from a seed (artist id, name, ...). */
  static getColorFor(seed: string | number): string {
    const value = String(seed)
    let hash = 0
    for (let i = 0; i < value.length; i++) {
      hash = (hash * 31 + value.charCodeAt(i)) >>> 0
    }
    return ColorUtils.PASTEL_COLORS[hash % ColorUtils.PASTEL_COLORS.length]
  }

  static getRandomColor(): string {
    return ColorUtils.PASTEL_COLORS[Math.floor(Math.random() * ColorUtils.PASTEL_COLORS.length)]
  }
}
