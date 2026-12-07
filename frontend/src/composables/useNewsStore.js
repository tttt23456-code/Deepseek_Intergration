import { defineStore } from 'pinia';
import axios from 'axios';
import { useLoginState } from './useLoginState';
import { useAuthToken } from './useAuthToken';

export const useNewsStore = defineStore('news', {
  state: () => ({
    newsList: [],
    reachedLimit: false
  }),
  getters: {
    getNewsByTitle: (state) => (title) => {
      return state.newsList.find(news => news.name === title);
    }
  },
  actions: {
    /**
     * Reset the reached limit state
     */
    resetLimit() {
      this.reachedLimit = false;
    },
    /**
     * Fetch news in batches of 5. If not logged in and newsList reaches 50, stop and set reachedLimit.
     * Uses login state from useLoginState composable.
     * @returns {object} { reachedLimit: boolean }
     */
    async fetchNews() {
      const { isLogin } = useLoginState();
      const { getToken } = useAuthToken();
      if (!isLogin.value && this.newsList.length >= 10) {
        this.reachedLimit = true;
        return { reachedLimit: true };
      }
      const index = this.newsList.length;
      const count = 5;
      try {
        const token = getToken();
        const axiosConfig = token ? { headers: { 'Authorization': `Token ${token}` } } : {};
        const response = await axios.post(
          '/api/get_news_stack',
          { index, count },
          axiosConfig
        );
        if (response.data && response.data.code === 200 && Array.isArray(response.data.data)) {
          // If the response data is empty, we've hit the limit
          if (response.data.data.length === 0) {
            this.reachedLimit = true;
            return { reachedLimit: true };
          }
          
          // Remove new line breaks from each summary
          const cleanedData = response.data.data.map(item => ({
            ...item,
            title : item.title ? item.title.replace(/n/g, ' ') : item.title,
            summary: item.summary ? item.summary.replace(/n/g, ' ') : item.summary,
            content: item.content ? item.content.replace(/n/g, ' ') : item.content
          }));
          // Append new news
          this.newsList = this.newsList.concat(cleanedData);
          // Check again after appending for non-logged in users
          if (!isLogin.value && this.newsList.length >= 10) {
            this.reachedLimit = true;
            return { reachedLimit: true };
          } else {
            this.reachedLimit = false;
            return { reachedLimit: false };
          }
        } else {
          return { reachedLimit: false };
        }
      } catch (e) {
        return { reachedLimit: false };
      }
    }
  }
}); 