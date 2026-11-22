import React, { useState, useCallback, useEffect, useRef } from 'react'
import { Link } from 'react-router-dom'
import JWT from 'jwt-client'

import { selectArtists } from '@selectors/Artist'
import { selectConfiguration } from '@selectors/Configuration'
import { selectApiManager } from '@selectors/App'

import KeyboardManager, { AppIds } from '@utils/KeyboardManager'
import ColorUtils from '@utils/ColorUtils'
import { getFromSession, bindToSession } from '@utils/SessionUtils'
import { _ } from '@utils/TranslationUtils'

import TextInput from '@components/TextInput'
import Button from '@components/Button'

const ArtistsScreen = (): JSX.Element => {
  const ref = useRef(null)

  const configuration = selectConfiguration()
  const apiManager = selectApiManager()
  const artists = selectArtists()
  const [ filter, setFilter ] = useState(getFromSession('artistsFilter'))
  bindToSession('artistsFilter', filter)

  const handleFilter = useCallback(value => {
    setFilter(value)
    sessionStorage.setItem('artistsFilter', value)
  }, [])

  const filtered = artists.filter(artist => artist.getName().toUpperCase().indexOf(filter.toUpperCase()) > -1)
  const artistsComponents = filtered.map(artist => {
    const id = KeyboardManager.getId(artist)
    const hasImage = Boolean(artist.getImageName())
    const fallbackColor = hasImage ? undefined : ColorUtils.getColorFor(artist.getId())
    return (
      <div id={id} className="artistListItem" key={artist.getId()} style={hasImage ? {} : { backgroundColor: fallbackColor }} >
        <Link id={KeyboardManager.getClickId(artist)} to={`/artist/${artist.getId()}`} className="link" >
          <h5 className="artistName" style={hasImage ? {} : { color: '#2f3542' }}>{ artist.getName() }</h5>
        </Link>
        <div className="artistActions">
          <Link to={`/modify/artist/${artist.getId()}`}><Button className="floating mini" icon="pen" /></Link>
        </div>
      </div>
    )
  })
  useEffect(() => {
    filtered.forEach(artist => {
      const element = document.getElementById(KeyboardManager.getId(artist))
      if (element) {
        if (artist.getImageName()) {
          const token = JWT.get().substring(7)
          const img = `linear-gradient(rgba(0,0,0,0), rgba(0,0,0,1)), url(${configuration.getServerAddress()}/api/artist/${artist.getId()}/image/${artist.getImageName()}?jwt=${token})`
          element.style.backgroundImage = img
        } else {
          element.style.backgroundImage = ''
        }
      }
    })
  }, [filtered])

  bindToSession('artistsScroll', () => ref.current.scrollTop, (value) => ref.current.scrollTo({top: value}))

  KeyboardManager.addMainNodes(artists, {ref, redirectTo: AppIds.NO_OPERATION, withDifferentClickable: true}, 220)

  return (
    <div id="artistScreen" className="screen" >
      <div id="contentHeader">
        <h1>{ _("artists.screen.title") }</h1>
        <div className="searchbar">
          <TextInput id="trackSearch" icon="search" initialValue={filter} placeHolder="artists.search.placeholder" onInput={handleFilter} />
        </div>
      </div>
      <div className="delimiter" />
      <div ref={ref} className="itemBlocks">{ artistsComponents }</div>
      <Link to={'/artist/create'} ><Button className="floating" icon="plus" /></Link>
    </div>
  )
}

  export default ArtistsScreen