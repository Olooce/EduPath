import { ref } from 'vue'
import axios from 'axios'

const state = {
  appName: ref('EduPath'),
}

export const configStore = {
  state,

  async fetchConfig() {
    try {
      const response = await axios.get('/api/config')
      state.appName.value = response.data.app_name || 'EduPath'
      document.title = state.appName.value
    } catch (error) {
      console.error('Failed to fetch config:', error)
    }
  },

  setAppName(name) {
    state.appName.value = name
    document.title = name
  }
}
