import Track from "@models/Track";

const EXTRACT_DURATION = 2000

export default interface MediaManager {
  init(audio: HTMLAudioElement): MediaManager;
  setTrack(track: Track | null): void;
  play(): void;
  pause(): void;
  playPause(): void;
  previous(): void;
  next(): void;
  rewind(): void;
  goForward(): void;
  isPlaying(): boolean;
  preloadTrackForModification(track: Track, loadedCallback: () => void): void;
  playExtract(time: number): void;
  onPlayerStateChange(callback: (isPlaying: boolean, artistName: string, trackName: string, currentPos: number, duration: number) => void): MediaManager;
}

export { EXTRACT_DURATION }