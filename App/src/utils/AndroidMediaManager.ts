
import Track from '@models/Track';
import AndroidUtils from '@utils/AndroidUtils'
import MediaManager from '@utils/MediaManager'

export default class AndroidMediaManager implements MediaManager {

  private webMediaManager: MediaManager;

  private playerStateCallback: (isPlaying: boolean, artistName: string, trackName: string, currentPos: number, duration: number) => void

  private static SET_TRACK_ACTION = "com.benlulud.melophony.SET_TRACK"
  private static PLAY_ACTION = "com.benlulud.melophony.PLAY"
  private static PAUSE_ACTION = "com.benlulud.melophony.PAUSE"
  private static PLAY_PAUSE_ACTION = "com.benlulud.melophony.PLAY_PAUSE"
  private static PREVIOUS_ACTION = "com.benlulud.melophony.PREVIOUS"
  private static NEXT_ACTION = "com.benlulud.melophony.NEXT"
  private static REWIND_ACTION = "com.benlulud.melophony.REWIND"
  private static GO_FORWARD_ACTION = "com.benlulud.melophony.GO_FORWARD"

  constructor(webMediaManager: MediaManager) {
    this.webMediaManager = webMediaManager
  }

  init(audio: HTMLAudioElement): MediaManager {
    return this
  }

  setTrack(track: Track | null): void {
    if (track && track.getFile()) {
      AndroidUtils.do(AndroidMediaManager.SET_TRACK_ACTION, track.getFile().getFileId())
    }
  }

  play(): void {
    AndroidUtils.do(AndroidMediaManager.PLAY_ACTION)
  }

  pause(): void {
    AndroidUtils.do(AndroidMediaManager.PAUSE_ACTION)
  }

  playPause(): void {
    AndroidUtils.do(AndroidMediaManager.PLAY_PAUSE_ACTION)
  }

  previous(): void {
    AndroidUtils.do(AndroidMediaManager.PREVIOUS_ACTION)
  }

  next(): void {
    AndroidUtils.do(AndroidMediaManager.NEXT_ACTION)
  }

  rewind(): void {
    AndroidUtils.do(AndroidMediaManager.REWIND_ACTION, "10")
  }

  goForward(): void {
    AndroidUtils.do(AndroidMediaManager.GO_FORWARD_ACTION, "10")
  }

  isPlaying(): boolean {
    return false
  }

  preloadTrackForModification(track: Track, loadedCallback: () => void): void {
    this.webMediaManager.preloadTrackForModification(track, loadedCallback)
  }

  playExtract(time: number): void {
    this.webMediaManager.playExtract(time)
  }

  onPlayerStateChange(callback: (isPlaying: boolean, artistName: string, trackName: string, currentPos: number, duration: number) => void): MediaManager {
    this.playerStateCallback = callback
    return this
  }

  notifyPlayerStateChange(isPlaying: boolean, artistName: string, trackName: string, currentPos: number, duration: number) {
    if (this.playerStateCallback) {
      this.playerStateCallback(isPlaying, artistName, trackName, currentPos, duration)
    }
  }
}