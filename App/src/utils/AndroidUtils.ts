
export default class AndroidUtils {
  static isAndroidWebApp(): boolean {
    try {
      //@ts-ignore
      return Android.isAndroidWebApp()
    } catch (error) {
      return false
    }
  }

  static do(action: string, parameter: string = null): boolean {
    try {
      //@ts-ignore
      return Android.act(action, parameter)
    } catch (error) {
      return false
    }
  }
}