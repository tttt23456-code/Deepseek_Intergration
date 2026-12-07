<template>
  <div class="max-w-2xl mx-auto">
    <h1 class="text-4xl font-bold text-gray-900 mb-8 mt-10">联系我们</h1>

    <div class="bg-white p-6 rounded-lg shadow-md">
      <form class="space-y-6">
        <div>
          <label for="name" class="block text-sm font-medium text-gray-700">姓名</label>
          <input
            type="text"
            id="name"
            name="name"
            class="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
          />
        </div>

        <div>
          <label for="email" class="block text-sm font-medium text-gray-700">邮箱</label>
          <input
            type="email"
            id="email"
            name="email"
            class="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
          />
        </div>

        <div>
          <label for="message" class="block text-sm font-medium text-gray-700">留言</label>
          <textarea
            id="message"
            name="message"
            rows="4"
            class="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
          ></textarea>
        </div>

        <div>
          <button
            type="submit"
            class="w-full bg-blue-500 text-white py-2 px-4 rounded-md hover:bg-blue-600 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2"
          >
            发送消息
          </button>
        </div>
      </form>
    </div>

    <div class="mt-8 grid md:grid-cols-2 gap-6">
      <div class="bg-white p-6 rounded-lg shadow-md">
        <h3 class="text-lg font-semibold mb-2">地址</h3>
        <p class="text-gray-600">
          123 Main Street<br />
          City, State 12345<br />
          Country
        </p>
      </div>
      <div class="bg-white p-6 rounded-lg shadow-md">
        <h3 class="text-lg font-semibold mb-2">联系方式</h3>
        <p class="text-gray-600">
          邮箱：info@example.com<br />
          电话：(123) 456-7890
        </p>
      </div>
    </div>
  </div>
</template>

<script setup>
// Component logic here
</script> 