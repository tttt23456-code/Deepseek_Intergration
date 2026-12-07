<template>
  <div class="news-block-container">
    <div @click="navigateToNews" class="news-block bg-white rounded-lg shadow-md pl-4 pr-4 pt-2 pb-2 flex flex-col gap-2 cursor-pointer">
      <div class="flex items-center gap-4">
        <div>
          <div class="font-bold text-lg">{{ news.title }} <span v-if="news.author"> - {{ news.author }}</span></div>
        </div>
      </div>
      <div class="mt-2 text-gray-700 text-sm">
        {{news.summary}}
      </div>
    </div>
  </div>
</template>

<script setup>
import { useRouter } from 'vue-router';

const router = useRouter();
const props = defineProps({
  news: {
    type: Object,
    required: true
  },
  isSearchResult: {
    type: Boolean,
    default: false
  }
});

const navigateToNews = () => {
  const newsData = {
    title: props.news.title,
    source: props.news.source,
    content: props.news.content,
    summary: props.news.summary,
    publish_time: props.news.publish_time
  };
  
  // Store in sessionStorage as backup
  sessionStorage.setItem('newsDetailData', JSON.stringify(newsData));
  
  router.push({
    name: 'news_detail',
    params: { title: encodeURIComponent(props.news.title) },
    state: { 
      news: newsData,
      isSearchResult: props.isSearchResult // Pass context
    }
  });
};
</script>

<style scoped>
.news-block-container {
  max-width: 900px;
  margin-left: auto;
  margin-right: auto;
}
.news-block {
  transition: box-shadow 0.2s;
}
.news-block:hover {
  box-shadow: 0 8px 24px rgba(0,0,0,0.12);
}
</style>
