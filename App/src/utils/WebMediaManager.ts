
import JWT from 'jwt-client'

import { store } from '@store'

import Track from '@models/Track'

import { setPlaylistManager } from '@actions/App'

import MediaManager, { EXTRACT_DURATION } from '@utils/MediaManager'
import MediaUtils from '@utils/MediaUtils'
import Log from '@utils/Log'
import { Keys } from '@utils/KeyboardManager'

function doNothing() { }

export default class WebMediaManager implements MediaManager {

  static PREVIOUS_TRACK_ACTION = 'PREVIOUS'
  static PLAY_PAUSE_ACTION = 'PLAY_PAUSE'
  static PLAY_ACTION = 'PLAY'
  static PAUSE_ACTION = 'PAUSE'
  static NEXT_TRACK_ACTION = 'NEXT'

  private audio: HTMLAudioElement

  private playerStateCallback: (isPlaying: boolean, artistName: string, trackName: string, currentPos: number, duration: number) => void
  private onPlayDone: () => void
  private onError: (event: ErrorEvent) => any
  private onKey: (event: KeyboardEvent) => void
  private isPlayable: boolean
  private extractTimeout: any
  private hasPlayedOnce: boolean
  private currentTrack: Track

  constructor(audio: HTMLAudioElement = null) {
    this.audio = audio
    this.extractTimeout = null
    this.isPlayable = true
    this.onPlayDone = doNothing
    this.onError = doNothing
    this.onKey = this.handleKey.bind(this)
    this.hasPlayedOnce = false

    document.addEventListener('keydown', this.onKey)
  }

  private handleKey(event: KeyboardEvent): void {
    if (event.ctrlKey && event.code === Keys.PREVIOUS) {
      this.previous()
    } else if (event.ctrlKey && event.code === Keys.PLAY_PAUSE) {
      this.playPause()
    } else if (event.ctrlKey && event.code === Keys.NEXT) {
      this.next()
    }
  }

  clone(): WebMediaManager {
    document.removeEventListener('keydown', this.onKey)
    return new WebMediaManager(this.audio)
  }

  init(audio: HTMLAudioElement): MediaManager {
    const clone = this.clone()

    /* eslint-disable */
    // @ts-ignore
    audio.toJSON = function () {
      return 'HTMLAudioElement'
    }
    /* eslint-enable */

    clone.audio = audio
    return clone
  }

  setTrack(track: Track | null): void {
    if (this.audio !== null && track !== null && track.getFile()) {
      this.currentTrack = track
      const nextTrackTask = this.prepare(track)
      if (this.isPlayable) {
        nextTrackTask()
      } else {
        this.onPlayDone = nextTrackTask
      }
    }
  }

  private prepare(track: Track): () => void {
    return () => {
      // Error handling
      this.audio.removeEventListener('error', this.onError)
      this.onError = (event: any) => {
        Log.e(`Error while playing track: ${track.getTitle()}`, event)
        this.next()
      }
      this.audio.addEventListener('error', this.onError)

      this.isPlayable = false
      // Set data source and initialization
      this.audio.src = `${store.getState().configuration.getServerAddress()}/api/file/${track.getFile().getId()}/download/?jwt=${JWT.get()}`
      if (!store.getState().configuration.isPartialDownloadEnabled()) {
        this.audio.src += '&full=true'
      }
      this.audio.currentTime = track.getStartTime()

      // Handle track end, trigger play of next track
      this.audio.ontimeupdate = (): void => {
        this.notifyState(true)
        if (this.audio.currentTime > track.getEndTime()) {
          this.next()
          this.audio.ontimeupdate = null
        }
      }
      this.onPlayDone = doNothing
    }
  }

  play(): void {
    if (this.audio !== null && this.audio.src !== '') {
      this.hasPlayedOnce = true

      this.audio.onended = (): void => {
        this.next()
        this.audio.ontimeupdate = null
      }
      this.audio.play().then(() => {
        this.onPlayDone()
      }).catch(error => {
        Log.e(`Error while playing source: ${this.audio.src}`, error)
      }).finally(() => {
        this.isPlayable = true
      })
    }
    this.notifyState(true)
  }

  pause(): void {
    if (this.audio !== null) {
      this.audio.pause()
    }
    this.notifyState(false)
  }

  previous(): void {
    this.audio.pause()
    store.dispatch(setPlaylistManager(store.getState().app.playlist.previous()))
  }

  next(): void {
    this.audio.pause()
    store.dispatch(setPlaylistManager(store.getState().app.playlist.next()))
  }

  rewind(): void {
    if (this.audio !== null) {
      this.audio.currentTime -= 10
    }
  }

  goForward(): void {
    if (this.audio !== null) {
      this.audio.currentTime += 10
    }
  }

  playPause(): void {
    if (this.audio !== null && this.audio.paused) {
      this.play()
    } else {
      this.pause()
    }
  }

  preloadTrackForModification(track: Track, loadedCallback: () => void): void {
    if (!track.getFile()) {
      return
    }
    fetch(`${store.getState().configuration.getServerAddress()}/api/file/${track.getFile().getId()}/download?full=true&jwt=${JWT.get()}`)
    .then((response) => {
      if (response.status === 200) {
        response.blob().then((blob) => {
          const audioBlob = (window.webkitURL || window.URL).createObjectURL(blob)
          this.audio.src = audioBlob
          loadedCallback()
        })
      }
    })
  }

  playExtract(time: number): void {
    if (this.audio !== null) {
      this.audio.onended = (): boolean => false

      this.audio.currentTime = time
      this.audio.play()
      if (this.extractTimeout) {
        clearTimeout(this.extractTimeout)
      }
      this.extractTimeout = setTimeout(() => {
        this.audio.pause()
      }, EXTRACT_DURATION)
    }
  }

  isPlaying(): boolean {
    if (this.audio) {
      return ! this.audio.paused
    }
    return false
  }

  onPlayerStateChange(callback: (isPlaying: boolean, artistName: string, trackName: string, currentPos: number, duration: number) => void): MediaManager {
    this.playerStateCallback = callback
    return this
  }

  notifyState(isPlaying: boolean) {
    if (this.playerStateCallback && this.currentTrack && this.audio) {
      // The Android bridge and Player expect milliseconds, while the HTML
      // audio element exposes seconds. Normalize here so both platforms use
      // the same unit.
      const currentPos = (this.audio.currentTime || 0) * 1000
      const duration = Number.isFinite(this.audio.duration) ? this.audio.duration * 1000 : 0
      this.playerStateCallback(isPlaying, this.currentTrack.getTitle(), this.currentTrack.getArtist().getName(), currentPos, duration)
    }
  }
}
