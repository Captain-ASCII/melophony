
import { SET_CONFIGURATION, ConfigurationAction } from '@actions/Configuration'

import Log from '@utils/Log'

import Configuration from '@models/Configuration'

import { EN_TRANSLATION_KEY } from '@utils/TranslationUtils'

const MELOPHONY_CONFIGURATION = 'melophony-configuration'
const LOCAL_DEFAULT_APPLIED = 'melophony-local-default-applied'
const PRODUCTION_SERVER_ADDRESS = 'https://melophony.ddns.net'
const LOCAL_SERVER_ADDRESS = 'http://localhost:1804'

export function defaultServerAddress(): string {
  try {
    const hostname = window.location.hostname
    if (window.location.protocol === 'http:' && ['localhost', '127.0.0.1', '[::1]'].includes(hostname)) {
      // webpack-dev-server serves the app over http on the same machine as the
      // backend: target it by default instead of the production server.
      return LOCAL_SERVER_ADDRESS
    }
  } catch (error) {
    // No browser context (build/test): keep the production default.
  }
  return PRODUCTION_SERVER_ADDRESS
}

const INITIAL_CONFIG = new Configuration(defaultServerAddress(), true, true, 'date', 'ASC', 'itemList', EN_TRANSLATION_KEY, false, true, new Map())

function inflate(): Configuration {
  const jsonConfiguration = localStorage.getItem(MELOPHONY_CONFIGURATION)
  if (jsonConfiguration) {
    try {
      const c: any = JSON.parse(jsonConfiguration)
      let serverAddress = c.serverAddress || defaultServerAddress()
      // Configurations saved before this local default existed still point at
      // production. Switch them once; an explicit later choice is preserved.
      if (defaultServerAddress() === LOCAL_SERVER_ADDRESS && serverAddress === PRODUCTION_SERVER_ADDRESS && !localStorage.getItem(LOCAL_DEFAULT_APPLIED)) {
        serverAddress = LOCAL_SERVER_ADDRESS
        localStorage.setItem(LOCAL_DEFAULT_APPLIED, 'true')
      }
      return new Configuration(
        serverAddress,
        c.networkEnabled,
        c.shuffleMode,
        c.sortType || 'date',
        c.sortOrder || 'ASC',
        c.displayType || 'itemList',
        c.language || EN_TRANSLATION_KEY,
        c.keyboardNavEnabled,
        c.partialDownloadEnabled,
        c.keys || new Map()
      )
    } catch (error) {
      const errorLog: any = error
      Log.e('Unable to parse configuration', errorLog)
    }
  }
  return INITIAL_CONFIG
}

function store(newConfiguration: Configuration): Configuration {
  localStorage.setItem(MELOPHONY_CONFIGURATION, JSON.stringify(newConfiguration))
  return newConfiguration
}

const configuration = (state = inflate(), action: ConfigurationAction): Configuration => {
  switch (action.type) {
    case SET_CONFIGURATION:
      return store(action.configuration)
    default:
      return state
  }
}

export default configuration
