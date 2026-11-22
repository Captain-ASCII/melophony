import React, { useRef, useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { useDispatch } from 'react-redux'

import StringUtils from '@utils/StringUtils'

import { selectMediaManager } from '@selectors/App'
import { selectPlaylistManager } from '@selectors/App'

import { setPlaylistManager, setMediaManager } from '@actions/App'

import InputRange from '@components/InputRange'
import Button from '@components/Button'

import MediaUtils from '@utils/MediaUtils'

const Player = (): JSX.Element => {
  const dispatch = useDispatch()

  const mediaManager = selectMediaManager()
  const playlist = selectPlaylistManager()
  const currentTrack = playlist.getCurrent()

  const [ title, setTitle ] = useState("")
  const [ artistName, setArtistName ] = useState("")
  const [ isPlaying, setIsPlaying ] = useState(false)
  const [ trackTime, setTrackTime ] = useState("-")
  const [ duration, setDuration ] = useState("-")

  const player = useRef<HTMLAudioElement>(null)

  useEffect(() => {
    dispatch(setMediaManager(mediaManager.init(player.current).onPlayerStateChange(
      (isPlaying: boolean, artistName: string, trackName: string, currentPos: number, duration: number) => {
        setTitle(trackName)
        setArtistName(artistName)
        setIsPlaying(isPlaying)
        setTrackTime(`${StringUtils.formatTime(Math.trunc(currentPos / 1000))}`)
        setDuration(`${StringUtils.formatTime(Math.trunc(duration / 1000))}`)
        MediaUtils.raiseFooterOnMobile()
      }
    )))
  }, [ dispatch ])

  useEffect(() => {
    if (currentTrack) {
      mediaManager.setTrack(currentTrack)
      mediaManager.play()
    }
  }, [ currentTrack, mediaManager ])

  const playPause = useCallback(() => {
    setIsPlaying(!isPlaying)
    if (currentTrack) {
      mediaManager.playPause()
    } else {
      dispatch(setPlaylistManager(playlist.next()))
    }
  }, [ dispatch, mediaManager, currentTrack, playlist, isPlaying ])

  const rewind = useCallback(() => {
    mediaManager.rewind()
  }, [ dispatch, playlist ])

  const previous = useCallback(() => {
    dispatch(setPlaylistManager(playlist.previous()))
  }, [ dispatch, playlist ])

  const next = useCallback(() => {
    dispatch(setPlaylistManager(playlist.next()))
  }, [ dispatch, playlist ])

  const goForward = useCallback(() => {
    mediaManager.goForward()
  }, [ dispatch, playlist ])

  return (
    <>
      <audio id="player" ref={player} >
        <p>If you are reading this, it is because your browser does not support the audio element.</p>
      </audio>
      <div id="left" />
      <div id="bubble" />
      <div id="right" />
      <div id="controls">
        <Button icon="backward" onClick={previous} onLongClick={rewind} />
        <Button id="playButton" icon={isPlaying ? 'pause' : 'play'} onClick={playPause} />
        <Button icon="forward" onClick={next} onLongClick={goForward} />
      </div>
      { currentTrack &&
        (
          <div id="currentTrackInfo">
            <Link to={`/modify/track/${currentTrack.getId()}`} id="trackTitle" className="currentTrackInfoLink" >{ title }</Link>
            <Link to={`/artist/${currentTrack.getArtist().getId()}`} id="trackArtist" className="currentTrackInfoLink" >{ artistName }</Link>
            <p id="trackTime">
              <span id="currentTime">{trackTime}</span>
              <span id="timeSlash">/</span>
              <span id="duration">{duration}</span>
            </p>
          </div>
        )
      }
      <InputRange track={currentTrack} asReader />
    </>
  )
}

export default Player