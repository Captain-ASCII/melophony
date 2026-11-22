
export default class MediaUtils {
  static isMobileScreen(): boolean {
    return window.innerWidth <= 768
  }

  static raiseFooterOnMobile(): void {
    const footer = document.getElementById("footer")
    const currentTrackInfo = document.getElementById("currentTrackInfo")
    const bubble = document.getElementById("bubble")
    const mainContainer = document.getElementById("mainContainer")
    if (MediaUtils.isMobileScreen() && footer && currentTrackInfo && bubble && mainContainer && footer.style.height !== '80px') {
      footer.style.height = '80px'
      currentTrackInfo.style.height = '80px'
      bubble.style.bottom = `54px`
      mainContainer.style.height = `calc(100% - 160px)`
    }
  }

  static isThinMobileScreen(): boolean {
    return window.innerWidth <= 450
  }

  static isDebugMode(): boolean {
    return false
  }
}