<template>
  <div v-if="isLogin" class="fixed bottom-4 right-4 z-50 md:bottom-4 md:right-4">
    <!-- Chat Button -->
    <button
      @click="toggleChat"
      class="bg-[#257c1d] text-white rounded-full p-3 md:p-4 shadow-lg hover:bg-[#1c5a16] transition-colors duration-200"
      aria-label="Toggle chat"
    >
      <svg
        v-if="!isOpen"
        xmlns="http://www.w3.org/2000/svg"
        class="h-5 w-5 md:h-6 md:w-6"
        fill="none"
        viewBox="0 0 24 24"
        stroke="currentColor"
      >
        <path
          stroke-linecap="round"
          stroke-linejoin="round"
          stroke-width="2"
          d="M8 10h.01M12 10h.01M16 10h.01M9 16H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-5l-5 5v-5z"
        />
      </svg>
      <svg
        v-else
        xmlns="http://www.w3.org/2000/svg"
        class="h-5 w-5 md:h-6 md:w-6"
        fill="none"
        viewBox="0 0 24 24"
        stroke="currentColor"
      >
        <path
          stroke-linecap="round"
          stroke-linejoin="round"
          stroke-width="2"
          d="M6 18L18 6M6 6l12 12"
        />
      </svg>
    </button>

    <!-- Chat Window -->
    <div
      v-show="isOpen"
      class="fixed bottom-0 right-0 w-full md:w-1/2 lg:w-1/2 bg-white shadow-xl transition-transform duration-300 transform h-[85vh] md:h-auto md:bottom-20 md:right-4 md:rounded-lg max-w-3xl"
      :class="isOpen ? 'translate-y-0' : 'translate-y-full md:translate-x-full'"
    >
      <!-- Chat Header -->
      <div class="bg-[#257c1d] text-white p-4 md:rounded-t-lg">
        <div class="flex justify-between items-center">
          <h3 class="font-semibold text-lg">与我们聊天</h3>
          <button @click="toggleChat" class="text-white hover:text-gray-200">
            <svg xmlns="http://www.w3.org/2000/svg" class="h-6 w-6" viewBox="0 0 20 20" fill="currentColor">
              <path fill-rule="evenodd" d="M4.293 4.293a1 1 0 011.414 0L10 8.586l4.293-4.293a1 1 0 111.414 1.414L11.414 10l4.293 4.293a1 1 0 01-1.414 1.414L10 11.414l-4.293 4.293a1 1 0 01-1.414-1.414L8.586 10 4.293 5.707a1 1 0 010-1.414z" clip-rule="evenodd" />
            </svg>
          </button>
        </div>
      </div>

      <!-- Chat Messages -->
      <div 
        ref="messagesContainer"
        class="flex-1 overflow-y-auto p-4 space-y-4" 
        style="height: calc(70vh - 180px); @media (min-width: 768px) { height: 460px; }"
        @scroll="handleScroll"
      >
        <div v-for="(message, index) in messages" :key="index" class="flex" :class="message.isUser ? 'justify-end' : 'justify-start'">
          <div
            class="max-w-[85%] md:max-w-[80%] rounded-lg p-3 text-sm md:text-sm"
            :class="message.isUser ? 'bg-[#257c1d] text-white' : 'bg-gray-100 text-gray-800'"
          >
            <template v-if="message.isLoading">
              <div class="flex items-center space-x-2">
                <div class="typing-indicator">
                  <span></span>
                  <span></span>
                  <span></span>
                </div>
              </div>
            </template>
            <template v-else>
              <span class="whitespace-pre-wrap">{{ message.text }}</span>
            </template>
          </div>
        </div>
      </div>

      <!-- Chat Input -->
      <div class="border-t border-gray-200 p-4">
        <div class="flex space-x-2">
          <input
            v-model="newMessage"
            @keyup.enter="sendMessage"
            type="text"
            placeholder="请输入消息..."
            class="flex-1 border border-gray-300 rounded-lg px-4 py-2 focus:outline-none focus:border-[#257c1d]"
          />
          <button
            @click="sendMessage"
            class="bg-[#257c1d] text-white px-4 py-2 rounded-lg hover:bg-[#1c5a16] transition-colors duration-200"
          >
            发送
          </button>
          <button
            @click="triggerFileUpload"
            class="bg-[#257c1d] text-white px-4 py-2 rounded-lg hover:bg-[#1c5a16] transition-colors duration-200"
          >
            <svg xmlns="http://www.w3.org/2000/svg" class="h-5 w-5" viewBox="0 0 20 20" fill="currentColor">
              <path fill-rule="evenodd" d="M3 17a1 1 0 011-1h12a1 1 0 110 2H4a1 1 0 01-1-1zM6.293 6.707a1 1 0 010-1.414l3-3a1 1 0 011.414 0l3 3a1 1 0 01-1.414 1.414L11 5.414V13a1 1 0 11-2 0V5.414L7.707 6.707a1 1 0 01-1.414 0z" clip-rule="evenodd" />
            </svg>
          </button>
          <input
            ref="fileInput"
            type="file"
            class="hidden"
            @change="handleFileUpload"
          />
        </div>
      </div>

      <!-- Chat Footer -->
      <div class="flex justify-center space-x-8 p-3 bg-[#257c1d] text-sm border-t md:rounded-b-lg">
        <label class="flex items-center space-x-2 cursor-pointer">
          <span class="text-white">RAG</span>
          <div class="relative inline-block w-10 h-5 transition duration-200 ease-in-out">
            <input
              type="checkbox"
              v-model="useRAG"
              class="absolute w-0 h-0 opacity-0"
            />
            <div
              class="w-10 h-5 bg-gray-300 rounded-full transition-all duration-200"
              :class="{ 'bg-green-400': useRAG }"
            ></div>
            <div
              class="absolute left-0 w-5 h-5 bg-white rounded-full transition-all duration-200 transform shadow-sm"
              :class="{ 'translate-x-5': useRAG }"
              style="top: 0"
            ></div>
          </div>
        </label>
        <label class="flex items-center space-x-2 cursor-pointer">
          <span class="text-white">SQL</span>
          <div class="relative inline-block w-10 h-5 transition duration-200 ease-in-out">
            <input
              type="checkbox"
              v-model="useSQL"
              class="absolute w-0 h-0 opacity-0"
            />
            <div
              class="w-10 h-5 bg-gray-300 rounded-full transition-all duration-200"
              :class="{ 'bg-green-400': useSQL }"
            ></div>
            <div
              class="absolute left-0 w-5 h-5 bg-white rounded-full transition-all duration-200 transform shadow-sm"
              :class="{ 'translate-x-5': useSQL }"
              style="top: 0"
            ></div>
          </div>
        </label>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, watch } from 'vue'
import { useLoginState } from '../composables/useLoginState'

const { isLogin } = useLoginState()
const isOpen = ref(false)
const newMessage = ref('')
const useRAG = ref(false)
const useSQL = ref(false)
const messagesContainer = ref(null)
const shouldAutoScroll = ref(true)
const fileInput = ref(null)

const messages = ref([
  { text: '您好！今天我们可以为您做些什么？', isUser: false }
])

// Reset switches when chat is closed
watch(isOpen, (newValue) => {
  if (!newValue) {
    useRAG.value = false
    useSQL.value = false
  }
})

// Watch messages for changes and scroll to bottom if needed
watch(() => messages.value, () => {
  if (shouldAutoScroll.value) {
    scrollToBottom()
  }
}, { deep: true })

const scrollToBottom = () => {
  if (messagesContainer.value) {
    setTimeout(() => {
      messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
    }, 0)
  }
}

const handleScroll = () => {
  if (!messagesContainer.value) return

  const { scrollTop, scrollHeight, clientHeight } = messagesContainer.value
  const isAtBottom = Math.abs(scrollHeight - scrollTop - clientHeight) < 50
  shouldAutoScroll.value = isAtBottom
}

const toggleChat = () => {
  isOpen.value = !isOpen.value
  if (isOpen.value) {
    // Reset auto-scroll when chat is opened
    shouldAutoScroll.value = true
    scrollToBottom()
  }
}
var demo_1_json = {
    "data": [
        {
            "content": [
                {
                    "uuid": "cd223c81-31dd-4239-8697-fe57876b8639",
                    " name": "AeroCision acquired by Liberty Hall Capital Partners",
                    " price_usd": null,
                    " acquired_on": "2018-04-03",
                    " acquiree_name": "AeroCision",
                    " acquirer_name": "Liberty Hall Capital Partners"
                },
                {
                    "uuid": "8d4a8151-5a0a-417c-9aec-2830b0210534",
                    " name": "Wind Lake Solutions acquired by SSP Innovations",
                    " price_usd": null,
                    " acquired_on": "2018-04-05",
                    " acquiree_name": "Wind Lake Solutions",
                    " acquirer_name": "SSP Innovations"
                },
                {
                    "uuid": "759ca128-c15f-4465-9ff5-d5b6616a5c33",
                    " name": "Karan Beef acquired by Public Investment Corporation",
                    " price_usd": null,
                    " acquired_on": "2018-10-23",
                    " acquiree_name": "Karan Beef",
                    " acquirer_name": "Public Investment Corporation"
                },
                {
                    "uuid": "6073c17a-e412-b2d7-ac8c-ee176118dc22",
                    " name": "Surfright acquired by Sophos",
                    " price_usd": 31800000.0,
                    " acquired_on": "2015-12-14",
                    " acquiree_name": "Surfright",
                    " acquirer_name": "Sophos"
                },
                {
                    "uuid": "c3c129a5-e78d-70c7-7326-5493ce397703",
                    " name": "Smart Technology Rentals acquired by ABCOMRENTS",
                    " price_usd": null,
                    " acquired_on": "2017-08-23",
                    " acquiree_name": "Smart Technology Rentals",
                    " acquirer_name": "ABCOMRENTS"
                },
                {
                    "uuid": "2b1e89f3-d020-4615-af19-8c19393910c0",
                    " name": "Aquto acquired by Mavenir Systems",
                    " price_usd": null,
                    " acquired_on": "2017-12-28",
                    " acquiree_name": "Aquto",
                    " acquirer_name": "Mavenir Systems"
                },
                {
                    "uuid": "ea196895-fb72-ea0e-cc21-ef59ad6a44cc",
                    " name": "Spotzot acquired by Valassis",
                    " price_usd": null,
                    " acquired_on": "2015-02-10",
                    " acquiree_name": "Spotzot",
                    " acquirer_name": "Valassis"
                },
                {
                    "uuid": "b00fb2a3-edf2-d05c-98eb-fd90c997e372",
                    " name": "Casteel acquired by Horizon Services",
                    " price_usd": null,
                    " acquired_on": "2017-07-11",
                    " acquiree_name": "Casteel",
                    " acquirer_name": "Horizon Services"
                },
                {
                    "uuid": "37f8d13d-77ad-0366-5ded-e2235d47ef69",
                    " name": "audibene acquired by Sivantos",
                    " price_usd": null,
                    " acquired_on": "2015-03-31",
                    " acquiree_name": "audibene",
                    " acquirer_name": "Sivantos"
                },
                {
                    "uuid": "6acb38ea-a718-2d52-a5d3-841427319e0a",
                    " name": "Landmark Home Warranty acquired by American Home Shield",
                    " price_usd": null,
                    " acquired_on": "2016-12-01",
                    " acquiree_name": "Landmark Home Warranty",
                    " acquirer_name": "American Home Shield"
                },
                {
                    "uuid": "b66ec35a-241a-9296-1de6-b94caf3687d6",
                    " name": "LOMOSOFT acquired by PDI Software",
                    " price_usd": null,
                    " acquired_on": "2017-04-05",
                    " acquiree_name": "LOMOSOFT",
                    " acquirer_name": "PDI Software"
                },
                {
                    "uuid": "1cd23f1e-0ca5-4c73-843f-79a9d5193c27",
                    " name": "Stryking Entertainment acquired by Animoca Brands",
                    " price_usd": 3300000.0,
                    " acquired_on": "2019-04-04",
                    " acquiree_name": "Stryking Entertainment",
                    " acquirer_name": "Animoca Brands"
                },
                {
                    "uuid": "e2e8d658-b309-4214-8b02-0f3d7e25fb81",
                    " name": "Partner in Pet Food Hungária acquired by Pamplona Capital Management",
                    " price_usd": 342642699.0,
                    " acquired_on": "2015-04-02",
                    " acquiree_name": "Partner in Pet Food Hungária",
                    " acquirer_name": "Pamplona Capital Management"
                },
                {
                    "uuid": "7346714d-c6d8-4a16-a365-06b25467eb08",
                    " name": "Master of Malt acquired by Anheuser-Busch InBev",
                    " price_usd": null,
                    " acquired_on": "2018-04-19",
                    " acquiree_name": "Master of Malt",
                    " acquirer_name": "Anheuser-Busch InBev"
                },
                {
                    "uuid": "03d37c21-2b37-9f37-47c4-dcf3bb246553",
                    " name": "WineBid.com acquired by Third Leaf Partners",
                    " price_usd": null,
                    " acquired_on": "2017-06-08",
                    " acquiree_name": "WineBid.com",
                    " acquirer_name": "Third Leaf Partners"
                },
                {
                    "uuid": "d72c7e91-af41-4cc6-ad35-44dd7162ca0e",
                    " name": "Thailand YellowPages acquired by Teleinfo Media Public Co.",
                    " price_usd": null,
                    " acquired_on": "2017-10-19",
                    " acquiree_name": "Thailand YellowPages",
                    " acquirer_name": "Teleinfo Media Public Co."
                },
                {
                    "uuid": "04e834a3-d443-417e-9a1d-5f93f8c68f9f",
                    " name": "Atos Klinik Heidelberg acquired by Waterland Private Equity",
                    " price_usd": null,
                    " acquired_on": "2016-08-01",
                    " acquiree_name": "Atos Klinik Heidelberg",
                    " acquirer_name": "Waterland Private Equity"
                },
                {
                    "uuid": "a4c9e06e-881a-4574-a00d-3da1c4bcb9eb",
                    " name": "AthleteTrax acquired by Pineapple Payments",
                    " price_usd": null,
                    " acquired_on": "2019-01-31",
                    " acquiree_name": "AthleteTrax",
                    " acquirer_name": "Pineapple Payments"
                },
                {
                    "uuid": "bc8402e5-12d7-44c0-a573-9f785d1efc8e",
                    " name": "Mondo Minerals acquired by Elementis",
                    " price_usd": 600000000.0,
                    " acquired_on": "2018-06-29",
                    " acquiree_name": "Mondo Minerals",
                    " acquirer_name": "Elementis"
                },
                {
                    "uuid": "533e7c42-4337-bb21-5cce-569f0f4f0cb6",
                    " name": "Allegheny Pellet Corp. acquired by New England Wood Pellet",
                    " price_usd": null,
                    " acquired_on": "2015-02-23",
                    " acquiree_name": "Allegheny Pellet Corp.",
                    " acquirer_name": "New England Wood Pellet"
                },
                {
                    "uuid": "e345ce55-9145-cb3c-3a4b-9ac0e4672df2",
                    " name": "Tonomi, Inc. acquired by Grid Dynamics",
                    " price_usd": null,
                    " acquired_on": "2015-08-17",
                    " acquiree_name": "Tonomi, Inc.",
                    " acquirer_name": "Grid Dynamics"
                },
                {
                    "uuid": "b5c9cb9e-12ee-7fdb-4b14-46567159261e",
                    " name": "Staminus acquired by StackPath",
                    " price_usd": null,
                    " acquired_on": "2016-07-25",
                    " acquiree_name": "Staminus",
                    " acquirer_name": "StackPath"
                },
                {
                    "uuid": "094ca0f0-9d29-b0e7-ab1b-b2837531e13a",
                    " name": "Summit Marketing acquired by Acosta",
                    " price_usd": null,
                    " acquired_on": "2017-06-06",
                    " acquiree_name": "Summit Marketing",
                    " acquirer_name": "Acosta"
                }
            ],
            "cols_type": {
                "uuid": "VARCHAR",
                " name": "VARCHAR",
                " price_usd": "FLOAT",
                " acquired_on": "DATETIME",
                " acquiree_name": "VARCHAR",
                " acquirer_name": "VARCHAR"
            },
            "table_name": "acquisitions"
        },
        {
            "content": [
                {
                    "uuid": "375959cd-b7c4-4af3-9ed5-4b16d75c6ddc",
                    " name": "Grant - Imperial Europe Srl",
                    " org_name": "Imperial Europe Srl",
                    " announced_on": "2015-05-01",
                    " investment_type": "grant",
                    " raised_amount_usd": 55997.0
                },
                {
                    "uuid": "2079fcc0-b408-c788-598c-003760201db5",
                    " name": "Series D - Aspire Health",
                    " org_name": "Aspire Health",
                    " announced_on": "2016-10-03",
                    " investment_type": "series_d",
                    " raised_amount_usd": 32000000.0
                },
                {
                    "uuid": "a826647b-ec11-be9a-7134-f7b17099f24f",
                    " name": "Seed Round - Aira Tech Corp",
                    " org_name": "Aira Tech Corp",
                    " announced_on": "2015-10-29",
                    " investment_type": "seed",
                    " raised_amount_usd": 790000.0
                },
                {
                    "uuid": "1fe730f2-7d48-ef12-e524-a939dd152120",
                    " name": "Non Equity Assistance - Shiftiez",
                    " org_name": "Shiftiez",
                    " announced_on": "2016-08-11",
                    " investment_type": "non_equity_assistance",
                    " raised_amount_usd": null
                },
                {
                    "uuid": "1e8bc6be-1355-4a07-89ef-eb94450bf789",
                    " name": "Grant - Quantum NanoPure",
                    " org_name": "Quantum NanoPure",
                    " announced_on": "2018-03-28",
                    " investment_type": "grant",
                    " raised_amount_usd": 3870.0
                },
                {
                    "uuid": "e5236653-3f11-4d06-9048-cbd516e64df2",
                    " name": "Venture Round - Biotechware",
                    " org_name": "Biotechware",
                    " announced_on": "2017-10-11",
                    " investment_type": "series_unknown",
                    " raised_amount_usd": 2372898.0
                },
                {
                    "uuid": "5d400ebe-1cf7-0416-4a23-c1b668f596d1",
                    " name": "Venture Round - NRT Technology Corp",
                    " org_name": "NRT Technology Corp",
                    " announced_on": "2017-09-20",
                    " investment_type": "series_unknown",
                    " raised_amount_usd": null
                },
                {
                    "uuid": "8c8ffbdf-5b7d-45bc-8d6e-de55e6058b80",
                    " name": "Pre Seed Round - Altius Analytics Labs",
                    " org_name": "Altius Analytics Labs",
                    " announced_on": "2018-12-21",
                    " investment_type": "pre_seed",
                    " raised_amount_usd": 147052.0
                },
                {
                    "uuid": "db35b3d6-621e-53a6-4f98-d01f461c31b1",
                    " name": "Seed Round - Clinton Education",
                    " org_name": "Clinton Education",
                    " announced_on": "2016-04-01",
                    " investment_type": "seed",
                    " raised_amount_usd": null
                },
                {
                    "uuid": "dba56466-a41d-c188-82f0-9ff6bb7d6d63",
                    " name": "Non Equity Assistance - Keregen",
                    " org_name": "Keregen",
                    " announced_on": "2016-03-07",
                    " investment_type": "non_equity_assistance",
                    " raised_amount_usd": null
                },
                {
                    "uuid": "049c39b7-4771-c001-57c1-1e5f9fc0ca0c",
                    " name": "Venture Round - Ioptima",
                    " org_name": "Ioptima",
                    " announced_on": "2015-11-26",
                    " investment_type": "series_unknown",
                    " raised_amount_usd": 7200000.0
                },
                {
                    "uuid": "bdfa3102-8efc-9dbe-6a61-97c02917e0b5",
                    " name": "Venture Round - Linkable Networks",
                    " org_name": "Linkable Networks",
                    " announced_on": "2015-05-01",
                    " investment_type": "series_unknown",
                    " raised_amount_usd": 16662272.0
                },
                {
                    "uuid": "8bbcdc25-675e-4df4-f87a-f15ae6ddf49d",
                    " name": "Seed Round - Float",
                    " org_name": "Float",
                    " announced_on": "2016-02-09",
                    " investment_type": "seed",
                    " raised_amount_usd": 1500000.0
                },
                {
                    "uuid": "5c3929ad-6abe-57e1-0081-ea0117d599cb",
                    " name": "Venture Round - SiiLA",
                    " org_name": "SiiLA",
                    " announced_on": "2016-06-23",
                    " investment_type": "series_unknown",
                    " raised_amount_usd": null
                },
                {
                    "uuid": "aac86ef2-51a0-9e57-cb26-d358477f763e",
                    " name": "Venture Round - Optireno",
                    " org_name": "Optireno",
                    " announced_on": "2017-04-04",
                    " investment_type": "series_unknown",
                    " raised_amount_usd": 779502.0
                },
                {
                    "uuid": "26c270e0-a62d-4b11-9e35-aefdbd4feeb8",
                    " name": "Seed Round - Raybaby",
                    " org_name": "Raybaby",
                    " announced_on": "2018-03-15",
                    " investment_type": "seed",
                    " raised_amount_usd": null
                },
                {
                    "uuid": "fc523818-1013-5d5b-15a9-822eaada451b",
                    " name": "Equity Crowdfunding - Rentivo",
                    " org_name": "Rentivo",
                    " announced_on": "2017-01-11",
                    " investment_type": "equity_crowdfunding",
                    " raised_amount_usd": 417261.0
                },
                {
                    "uuid": "ad198b65-6b98-4b85-b6fe-903025492ee3",
                    " name": "Seed Round - Prodentor AB",
                    " org_name": "Prodentor AB",
                    " announced_on": "2015-06-01",
                    " investment_type": "seed",
                    " raised_amount_usd": null
                },
                {
                    "uuid": "ea5d9e45-b12a-4f7b-95e7-0c717ff75f02",
                    " name": "Series B - Shanghai AllDream Network Technology Co.",
                    " org_name": "Shanghai AllDream Network Technology Co.",
                    " announced_on": "2018-09-12",
                    " investment_type": "series_b",
                    " raised_amount_usd": 17500000.0
                },
                {
                    "uuid": "5c6ab605-d130-d548-3683-bd08c31693cb",
                    " name": "Seed Round - Rocket.La",
                    " org_name": "Rocket.La",
                    " announced_on": "2016-01-01",
                    " investment_type": "seed",
                    " raised_amount_usd": null
                },
                {
                    "uuid": "e2fecce6-ac35-44b2-b342-c0726b9dfd57",
                    " name": "Venture Round - The Accountancy Cloud",
                    " org_name": "The Accountancy Cloud",
                    " announced_on": "2019-01-25",
                    " investment_type": "series_unknown",
                    " raised_amount_usd": null
                },
                {
                    "uuid": "8f8a967c-5dd0-4610-af8b-018a7bb1cb86",
                    " name": "Seed Round - GenHao Education",
                    " org_name": "GenHao Education",
                    " announced_on": "2018-10-23",
                    " investment_type": "seed",
                    " raised_amount_usd": 2593511.0
                },
                {
                    "uuid": "13ed903e-6dfe-40cb-920e-10595e04faa1",
                    " name": "Seed Round - Figment Networks",
                    " org_name": "Figment Networks",
                    " announced_on": "2019-02-15",
                    " investment_type": "seed",
                    " raised_amount_usd": 1509946.0
                },
                {
                    "uuid": "2d13f4cd-ca47-4a51-a176-f97ed0796e4d",
                    " name": "Seed Round - Accelerate Places",
                    " org_name": "Accelerate Places",
                    " announced_on": "2015-06-01",
                    " investment_type": "seed",
                    " raised_amount_usd": null
                },
                {
                    "uuid": "dbf13c7f-76a4-53c4-2da2-1ba13ff48cd7",
                    " name": "Convertible Note - Civocracy",
                    " org_name": "Civocracy",
                    " announced_on": "2016-10-01",
                    " investment_type": "convertible_note",
                    " raised_amount_usd": null
                }
            ],
            "cols_type": {
                "uuid": "VARCHAR",
                " name": "VARCHAR",
                " org_name": "VARCHAR",
                " announced_on": "DATETIME",
                " investment_type": "VARCHAR",
                " raised_amount_usd": "FLOAT"
            },
            "table_name": "funding_rounds"
        },
        {
            "content": [
                {
                    "uuid": "cde85834-8fea-4e12-be3d-9a9f6e5b6c2e",
                    " name": "btov Industrial Technologies Fund",
                    " entity_name": "btov Partners",
                    " announced_on": "2019-02-13",
                    " raised_amount_usd": 90123988.0
                },
                {
                    "uuid": "6a1c8d77-481b-478f-ab2f-483ac98c426d",
                    " name": "Fund VII",
                    " entity_name": "Veritas Capital",
                    " announced_on": "2019-03-21",
                    " raised_amount_usd": null
                },
                {
                    "uuid": "434e2509-8e4b-19ad-8238-14af93fa6c97",
                    " name": "Flexpoint Fund III LP",
                    " entity_name": "Flexpoint Ford",
                    " announced_on": "2015-08-11",
                    " raised_amount_usd": 950000000.0
                },
                {
                    "uuid": "f4074192-812c-9ee6-043f-e36d2a4bcd8b",
                    " name": "Resilience Fund IV",
                    " entity_name": "Resilience Capital Partners",
                    " announced_on": "2016-01-04",
                    " raised_amount_usd": 350000000.0
                },
                {
                    "uuid": "07c892f5-e0f1-b674-7a37-3eafe37a4c60",
                    " name": "Indiana Seed Fund III",
                    " entity_name": "BioCrossroads",
                    " announced_on": "2018-10-10",
                    " raised_amount_usd": 9000000.0
                },
                {
                    "uuid": "0652a059-0103-450c-0cbb-1a72dcc3f323",
                    " name": "Eclipse Fund II",
                    " entity_name": "Eclipse Ventures",
                    " announced_on": "2017-01-11",
                    " raised_amount_usd": 183775000.0
                },
                {
                    "uuid": "92f56b4d-12ae-ae44-d9d9-9af23ad81e81",
                    " name": "Fifth Wall Ventures",
                    " entity_name": "Fifth Wall",
                    " announced_on": "2017-05-02",
                    " raised_amount_usd": 212000000.0
                },
                {
                    "uuid": "57cd107a-9d47-0fa8-927d-33fda7708022",
                    " name": "SBX LP1",
                    " entity_name": "Southbox",
                    " announced_on": "2017-10-01",
                    " raised_amount_usd": 30000000.0
                },
                {
                    "uuid": "52ca43b9-65f1-1a40-7890-27ef1e7b843b",
                    " name": "True Capital Partners Buyout Fund II",
                    " entity_name": "True.",
                    " announced_on": "2017-03-16",
                    " raised_amount_usd": 123498718.0
                },
                {
                    "uuid": "0da33ea1-39a9-4779-b0e9-500d85b0b06c",
                    " name": "Partners Innovation Fund",
                    " entity_name": "Partners HealthCare",
                    " announced_on": "2017-11-08",
                    " raised_amount_usd": 105000000.0
                },
                {
                    "uuid": "a9a23eaf-b76b-4ca9-adab-dbc46d15fd40",
                    " name": "Fund I",
                    " entity_name": "Rio Investment Partners",
                    " announced_on": "2019-04-02",
                    " raised_amount_usd": 77500000.0
                },
                {
                    "uuid": "0494d788-4248-4c72-23ab-90fa2a7943fa",
                    " name": "Madrona Venture Fund VI",
                    " entity_name": "Madrona Venture Group",
                    " announced_on": "2015-06-04",
                    " raised_amount_usd": 300000000.0
                },
                {
                    "uuid": "e0e371e9-bd2c-4084-b0c7-50bbb8a857fa",
                    " name": "Makara Innovation Fund",
                    " entity_name": "Makara Capital",
                    " announced_on": "2018-07-05",
                    " raised_amount_usd": 150000000.0
                },
                {
                    "uuid": "90302b4e-2338-17f0-2a61-6bd5c7b01d19",
                    " name": "CapitalPitch Ventures Fund 1",
                    " entity_name": "",
                    " announced_on": "2016-05-31",
                    " raised_amount_usd": 7703630.0
                },
                {
                    "uuid": "534fdb6e-1fc2-4421-9188-275d1f52b1e9",
                    " name": "AB Value Bridge VI",
                    " entity_name": "AB Value Capital Partners",
                    " announced_on": "2018-01-11",
                    " raised_amount_usd": 100000000.0
                },
                {
                    "uuid": "bb43ff26-4697-4c48-ae6e-6e460df9c119",
                    " name": "MRCF 5",
                    " entity_name": "Brandon Capital Partners",
                    " announced_on": "2019-04-30",
                    " raised_amount_usd": 210000000.0
                },
                {
                    "uuid": "58a33e98-b735-4172-833c-b707546f3eeb",
                    " name": "LDV Capital II",
                    " entity_name": "LDV Capital",
                    " announced_on": "2018-02-01",
                    " raised_amount_usd": 10000000.0
                },
                {
                    "uuid": "4f4b3746-3865-40da-af2a-87d0b3f0c1bb",
                    " name": "Brynwood Partners VIII",
                    " entity_name": "Brynwood Partners",
                    " announced_on": "2018-01-22",
                    " raised_amount_usd": 649000000.0
                },
                {
                    "uuid": "7f10c52c-1eff-580d-3448-a30e9cd49531",
                    " name": "GoldPoint Partners Co-Investment V, L.P.",
                    " entity_name": "GoldPoint Partners",
                    " announced_on": "2015-01-20",
                    " raised_amount_usd": 675000000.0
                },
                {
                    "uuid": "6b61ca79-c229-981e-61bb-c5fd88e3781b",
                    " name": "TTV Fund IV",
                    " entity_name": "TTV Capital",
                    " announced_on": "2017-03-16",
                    " raised_amount_usd": 93000000.0
                },
                {
                    "uuid": "9780f3b1-1121-4215-af47-139f81054d9f",
                    " name": "Orion Mine Finance Fund II",
                    " entity_name": "Orion Resource Partners",
                    " announced_on": "2018-02-09",
                    " raised_amount_usd": 2100000000.0
                },
                {
                    "uuid": "b542e26e-6050-856d-9ad4-18ce2a8b63df",
                    " name": "Rosecliff Venture Partners, LP",
                    " entity_name": "Rosecliff Ventures",
                    " announced_on": "2016-11-14",
                    " raised_amount_usd": 18320000.0
                },
                {
                    "uuid": "289e0863-6e91-44a5-90e6-f23170e577f6",
                    " name": "Poplar Ventures L.P.",
                    " entity_name": "Poplar Ventures",
                    " announced_on": "2019-03-07",
                    " raised_amount_usd": 17000000.0
                },
                {
                    "uuid": "3c90596d-b21b-9732-e298-a8caa89143d1",
                    " name": "Bridge Line Ventures",
                    " entity_name": "Bridge Line Ventures",
                    " announced_on": "2017-05-23",
                    " raised_amount_usd": 2003998.0
                },
                {
                    "uuid": "4dc8cf56-d236-4d84-9101-fb27eed353f2",
                    " name": "Comeback Capital Fund",
                    " entity_name": "Comeback Capital",
                    " announced_on": "2018-10-16",
                    " raised_amount_usd": 2250000.0
                },
                {
                    "uuid": "aa689997-e4c8-daf2-66c3-00b68b708c23",
                    " name": "Flagship Pioneering Fund VI",
                    " entity_name": "Flagship Pioneering",
                    " announced_on": "2017-09-14",
                    " raised_amount_usd": 618000000.0
                },
                {
                    "uuid": "60f8bfea-2453-4bc6-882d-4c44787b69a4",
                    " name": "Real Estate Credit Fund III",
                    " entity_name": "Calmwater Capital",
                    " announced_on": "2018-01-16",
                    " raised_amount_usd": 636000000.0
                },
                {
                    "uuid": "17c27f0e-1622-4a3c-a030-b1a24a6f376c",
                    " name": "M33 Growth I",
                    " entity_name": "M33 Growth",
                    " announced_on": "2017-10-13",
                    " raised_amount_usd": 180000000.0
                }
            ],
            "cols_type": {
                "uuid": "VARCHAR",
                " name": "VARCHAR",
                " entity_name": "VARCHAR",
                " announced_on": "DATETIME",
                " raised_amount_usd": "FLOAT"
            },
            "table_name": "funds"
        },
        {
            "content": [
                {
                    "uuid": "1b163266-9312-4b1d-a830-e24bd63c8582",
                    " org_name": "Shurgard Self-Storage",
                    " went_public_on": "2018-10-15",
                    " share_price_usd": 26.641091219096303,
                    " money_raised_usd": 666027280.0,
                    " valuation_price_usd": 2362948960.0
                },
                {
                    "uuid": "e8a6cc7a-b1f0-e68d-4acf-38c24eca0771",
                    " org_name": "Thyrocare Technologies",
                    " went_public_on": "2016-05-10",
                    " share_price_usd": null,
                    " money_raised_usd": 72000000.0,
                    " valuation_price_usd": 533000000.0
                },
                {
                    "uuid": "6e35ae81-d696-8ccc-8634-8c8443b3f206",
                    " org_name": "Cellnex Telecom",
                    " went_public_on": "2015-05-15",
                    " share_price_usd": null,
                    " money_raised_usd": null,
                    " valuation_price_usd": null
                },
                {
                    "uuid": "7211656a-7790-8c96-62ed-6b4cf8125473",
                    " org_name": "elf Cosmetics",
                    " went_public_on": "2016-09-22",
                    " share_price_usd": null,
                    " money_raised_usd": 63000000.0,
                    " valuation_price_usd": null
                },
                {
                    "uuid": "fb8bba33-34b9-4f27-806f-4ed586ee5d77",
                    " org_name": "Shield Therapeutics",
                    " went_public_on": "2016-02-12",
                    " share_price_usd": 0.21756220103327495,
                    " money_raised_usd": 47138476.0,
                    " valuation_price_usd": 234967177.0
                },
                {
                    "uuid": "25fd5b8d-f424-4ba3-86f9-84e29ae71827",
                    " org_name": "NexOptic",
                    " went_public_on": "2016-02-22",
                    " share_price_usd": null,
                    " money_raised_usd": null,
                    " valuation_price_usd": null
                },
                {
                    "uuid": "2a06a7f4-f746-4c3e-9441-34558174c700",
                    " org_name": "WhiteHawk",
                    " went_public_on": "2018-01-24",
                    " share_price_usd": 0.16100557642814,
                    " money_raised_usd": 3622625.0,
                    " valuation_price_usd": null
                },
                {
                    "uuid": "4b24eddf-face-473c-aa5a-0d86dcf02c61",
                    " org_name": "Bryah Resources",
                    " went_public_on": "2017-10-18",
                    " share_price_usd": 0.156847982934939,
                    " money_raised_usd": 3921199.0,
                    " valuation_price_usd": 8783487.0
                },
                {
                    "uuid": "8bec2a0a-d7bc-49b3-ba03-7095884433d3",
                    " org_name": "OneMarket",
                    " went_public_on": "2018-05-31",
                    " share_price_usd": null,
                    " money_raised_usd": null,
                    " valuation_price_usd": null
                },
                {
                    "uuid": "a8844788-b9c1-4453-a605-bf1f1002e380",
                    " org_name": "Valbiotis",
                    " went_public_on": "2017-06-08",
                    " share_price_usd": null,
                    " money_raised_usd": null,
                    " valuation_price_usd": null
                }
            ],
            "cols_type": {
                "uuid": "VARCHAR",
                " org_name": "VARCHAR",
                " went_public_on": "DATETIME",
                " share_price_usd": "FLOAT",
                " money_raised_usd": "FLOAT",
                " valuation_price_usd": "FLOAT"
            },
            "table_name": "ipos"
        }
    ]
};
var demo_2_json = {
    "data": [
        {
            "content": [
                {
                    "name": "Origin Ventures III",
                    " type": "fund",
                    " cb_url": "https://www.crunchbase.com/fund/origin-ventures-raised-origin-ventures-iii--0edd8770",
                    " permalink": "origin-ventures-raised-origin-ventures-iii--0edd8770",
                    " created_at": "2013-06-12 05:26:57",
                    " updated_at": "2019-03-22 20:53:50",
                    " entity_name": "Origin Ventures",
                    " announced_on": "2013-11-20",
                    " raised_amount": 39000000.0,
                    " raised_amount_usd": 39000000.0,
                    " raised_amount_currency_code": "USD"
                },
                {
                    "name": "Vives II – Louvain Technology Fund",
                    " type": "fund",
                    " cb_url": "https://www.crunchbase.com/fund/vives-fund-raised-vives-ii---louvain-technology-fund--fd889675",
                    " permalink": "vives-fund-raised-vives-ii---louvain-technology-fund--fd889675",
                    " created_at": "2014-06-02 09:12:32",
                    " updated_at": "2018-02-12 23:46:19",
                    " entity_name": "Vives Fund",
                    " announced_on": "2011-09-01",
                    " raised_amount": null,
                    " raised_amount_usd": null,
                    " raised_amount_currency_code": ""
                },
                {
                    "name": "btov Industrial Technologies Fund",
                    " type": "fund",
                    " cb_url": "https://www.crunchbase.com/fund/btovpartners-raised-btov-industrial-technologies-fund--cde85834",
                    " permalink": "btovpartners-raised-btov-industrial-technologies-fund--cde85834",
                    " created_at": "2019-02-14 01:12:09",
                    " updated_at": "2019-02-14 01:12:09",
                    " entity_name": "btov Partners",
                    " announced_on": "2019-02-13",
                    " raised_amount": 80000000.0,
                    " raised_amount_usd": 90123988.0,
                    " raised_amount_currency_code": "EUR"
                },
                {
                    "name": "Origin Capital Fund II, LLC",
                    " type": "fund",
                    " cb_url": "https://www.crunchbase.com/fund/origin-capital-partners-raised-origin-capital-fund-ii--llc--28801a59",
                    " permalink": "origin-capital-partners-raised-origin-capital-fund-ii--llc--28801a59",
                    " created_at": "2013-10-04 12:24:54",
                    " updated_at": "2018-02-12 23:32:08",
                    " entity_name": "Origin Investments",
                    " announced_on": "2013-10-04",
                    " raised_amount": 100000000.0,
                    " raised_amount_usd": 100000000.0,
                    " raised_amount_currency_code": "USD"
                },
                {
                    "name": "Shunwei Capital US dollar-denominated fund 1",
                    " type": "fund",
                    " cb_url": "https://www.crunchbase.com/fund/shunwei-china-internet-fund-raised-shunwei-capital-us-dollar-denominated-fund-1--198ced8e",
                    " permalink": "shunwei-china-internet-fund-raised-shunwei-capital-us-dollar-denominated-fund-1--198ced8e",
                    " created_at": "2016-02-21 14:39:07",
                    " updated_at": "2018-02-13 01:18:07",
                    " entity_name": "Shunwei Capital",
                    " announced_on": "2011-04-11",
                    " raised_amount": 225000000.0,
                    " raised_amount_usd": 225000000.0,
                    " raised_amount_currency_code": "USD"
                },
                {
                    "name": "Fund VII",
                    " type": "fund",
                    " cb_url": "https://www.crunchbase.com/fund/veritas-capital-raised-fund-vii--6a1c8d77",
                    " permalink": "veritas-capital-raised-fund-vii--6a1c8d77",
                    " created_at": "2019-03-22 10:08:50",
                    " updated_at": "2019-03-22 10:08:50",
                    " entity_name": "Veritas Capital",
                    " announced_on": "2019-03-21",
                    " raised_amount": null,
                    " raised_amount_usd": null,
                    " raised_amount_currency_code": ""
                },
                {
                    "name": "Flexpoint Fund III LP",
                    " type": "fund",
                    " cb_url": "https://www.crunchbase.com/fund/flexpoint-ford-raised-flexpoint-fund-iii-lp--434e2509",
                    " permalink": "flexpoint-ford-raised-flexpoint-fund-iii-lp--434e2509",
                    " created_at": "2015-08-12 06:08:27",
                    " updated_at": "2018-02-12 23:42:28",
                    " entity_name": "Flexpoint Ford",
                    " announced_on": "2015-08-11",
                    " raised_amount": 950000000.0,
                    " raised_amount_usd": 950000000.0,
                    " raised_amount_currency_code": "USD"
                },
                {
                    "name": "Resilience Fund IV",
                    " type": "fund",
                    " cb_url": "https://www.crunchbase.com/fund/resilience-capital-partners-raised-resilience-fund-iv--f4074192",
                    " permalink": "resilience-capital-partners-raised-resilience-fund-iv--f4074192",
                    " created_at": "2016-01-05 06:16:04",
                    " updated_at": "2018-02-13 00:36:10",
                    " entity_name": "Resilience Capital Partners",
                    " announced_on": "2016-01-04",
                    " raised_amount": 350000000.0,
                    " raised_amount_usd": 350000000.0,
                    " raised_amount_currency_code": "USD"
                },
                {
                    "name": "Trident Capital Fund IV",
                    " type": "fund",
                    " cb_url": "https://www.crunchbase.com/fund/trident-capital-raised-trident-capital-fund-iv--5d6a396c",
                    " permalink": "trident-capital-raised-trident-capital-fund-iv--5d6a396c",
                    " created_at": "2016-01-08 09:39:35",
                    " updated_at": "2018-02-12 23:44:19",
                    " entity_name": "Trident Capital",
                    " announced_on": "2000-01-18",
                    " raised_amount": 350000000.0,
                    " raised_amount_usd": 350000000.0,
                    " raised_amount_currency_code": "USD"
                },
                {
                    "name": "Indiana Seed Fund III",
                    " type": "fund",
                    " cb_url": "https://www.crunchbase.com/fund/biocrossroads-raised-indiana-seed-fund-iii--07c892f5",
                    " permalink": "biocrossroads-raised-indiana-seed-fund-iii--07c892f5",
                    " created_at": "2017-07-13 04:31:05",
                    " updated_at": "2018-10-11 03:44:02",
                    " entity_name": "BioCrossroads",
                    " announced_on": "2018-10-10",
                    " raised_amount": 9000000.0,
                    " raised_amount_usd": 9000000.0,
                    " raised_amount_currency_code": "USD"
                },
                {
                    "name": "Vanguard VI",
                    " type": "fund",
                    " cb_url": "https://www.crunchbase.com/fund/vanguard-ventures-raised-vanguard-vi--94cd8111",
                    " permalink": "vanguard-ventures-raised-vanguard-vi--94cd8111",
                    " created_at": "2018-07-05 11:13:56",
                    " updated_at": "2018-07-05 11:13:56",
                    " entity_name": "Vanguard Ventures",
                    " announced_on": "1998-01-01",
                    " raised_amount": null,
                    " raised_amount_usd": null,
                    " raised_amount_currency_code": ""
                },
                {
                    "name": "Eclipse Fund II",
                    " type": "fund",
                    " cb_url": "https://www.crunchbase.com/fund/eclipse-ventures-raised-eclipse-fund-ii--0652a059",
                    " permalink": "eclipse-ventures-raised-eclipse-fund-ii--0652a059",
                    " created_at": "2017-01-11 12:54:33",
                    " updated_at": "2018-02-12 23:51:49",
                    " entity_name": "Eclipse Ventures",
                    " announced_on": "2017-01-11",
                    " raised_amount": 183775000.0,
                    " raised_amount_usd": 183775000.0,
                    " raised_amount_currency_code": "USD"
                },
                {
                    "name": "Fifth Wall Ventures",
                    " type": "fund",
                    " cb_url": "https://www.crunchbase.com/fund/fifth-wall-ventures-management-raised-fifth-wall-ventures--92f56b4d",
                    " permalink": "fifth-wall-ventures-management-raised-fifth-wall-ventures--92f56b4d",
                    " created_at": "2016-12-14 04:12:36",
                    " updated_at": "2018-02-12 23:57:16",
                    " entity_name": "Fifth Wall",
                    " announced_on": "2017-05-02",
                    " raised_amount": 212000000.0,
                    " raised_amount_usd": 212000000.0,
                    " raised_amount_currency_code": "USD"
                },
                {
                    "name": "SBX LP1",
                    " type": "fund",
                    " cb_url": "https://www.crunchbase.com/fund/southbox-raised-sbx-lp1--57cd107a",
                    " permalink": "southbox-raised-sbx-lp1--57cd107a",
                    " created_at": "2017-03-11 11:51:13",
                    " updated_at": "2018-02-13 01:18:09",
                    " entity_name": "Southbox",
                    " announced_on": "2017-10-01",
                    " raised_amount": 30000000.0,
                    " raised_amount_usd": 30000000.0,
                    " raised_amount_currency_code": "USD"
                },
                {
                    "name": "True Capital Partners Buyout Fund II",
                    " type": "fund",
                    " cb_url": "https://www.crunchbase.com/fund/trueglobal-raised-true-capital-partners-buyout-fund-ii--52ca43b9",
                    " permalink": "trueglobal-raised-true-capital-partners-buyout-fund-ii--52ca43b9",
                    " created_at": "2017-03-17 11:47:01",
                    " updated_at": "2018-02-12 22:13:12",
                    " entity_name": "True.",
                    " announced_on": "2017-03-16",
                    " raised_amount": 100000000.0,
                    " raised_amount_usd": 123498718.0,
                    " raised_amount_currency_code": "GBP"
                },
                {
                    "name": "Norwest Mezzanine Partners II",
                    " type": "fund",
                    " cb_url": "https://www.crunchbase.com/fund/norwest-mezzanine-partners-raised-norwest-mezzanine-partners-ii--f373153b",
                    " permalink": "norwest-mezzanine-partners-raised-norwest-mezzanine-partners-ii--f373153b",
                    " created_at": "2016-03-18 21:32:43",
                    " updated_at": "2018-02-13 01:18:07",
                    " entity_name": "Norwest Mezzanine Partners",
                    " announced_on": "2004-01-01",
                    " raised_amount": 400000000.0,
                    " raised_amount_usd": 400000000.0,
                    " raised_amount_currency_code": "USD"
                },
                {
                    "name": "Partners Innovation Fund",
                    " type": "fund",
                    " cb_url": "https://www.crunchbase.com/fund/partners-healthcare-raised-partners-innovation-fund--0da33ea1",
                    " permalink": "partners-healthcare-raised-partners-innovation-fund--0da33ea1",
                    " created_at": "2017-11-09 05:39:00",
                    " updated_at": "2018-11-08 19:12:16",
                    " entity_name": "Partners HealthCare",
                    " announced_on": "2017-11-08",
                    " raised_amount": 105000000.0,
                    " raised_amount_usd": 105000000.0,
                    " raised_amount_currency_code": "USD"
                },
                {
                    "name": "Fund I",
                    " type": "fund",
                    " cb_url": "https://www.crunchbase.com/fund/rio-investment-partners-raised-fund-i--a9a23eaf",
                    " permalink": "rio-investment-partners-raised-fund-i--a9a23eaf",
                    " created_at": "2019-04-02 12:23:14",
                    " updated_at": "2019-04-02 12:23:14",
                    " entity_name": "Rio Investment Partners",
                    " announced_on": "2019-04-02",
                    " raised_amount": 77500000.0,
                    " raised_amount_usd": 77500000.0,
                    " raised_amount_currency_code": "USD"
                },
                {
                    "name": "TAC ACP I",
                    " type": "fund",
                    " cb_url": "https://www.crunchbase.com/fund/atlantic-capital-partners-raised-tac-acp-i--bd5cc245",
                    " permalink": "atlantic-capital-partners-raised-tac-acp-i--bd5cc245",
                    " created_at": "2014-07-15 18:15:52",
                    " updated_at": "2018-02-13 01:18:10",
                    " entity_name": "TA Capital",
                    " announced_on": "2010-01-17",
                    " raised_amount": 50000000.0,
                    " raised_amount_usd": 50000000.0,
                    " raised_amount_currency_code": "USD"
                },
                {
                    "name": "Avet Fonsinnocat FCR",
                    " type": "fund",
                    " cb_url": "https://www.crunchbase.com/fund/avet-ventures-raised-avet-fonsinnocat-fcr--7ec3c0b9",
                    " permalink": "avet-ventures-raised-avet-fonsinnocat-fcr--7ec3c0b9",
                    " created_at": "2016-04-23 05:54:06",
                    " updated_at": "2018-02-13 01:18:08",
                    " entity_name": "Avet Ventures",
                    " announced_on": "2002-05-02",
                    " raised_amount": 20000000.0,
                    " raised_amount_usd": 18060321.0,
                    " raised_amount_currency_code": "EUR"
                },
                {
                    "name": "Madrona Venture Fund VI",
                    " type": "fund",
                    " cb_url": "https://www.crunchbase.com/fund/madrona-venture-group-raised-madrona-venture-fund-vi--0494d788",
                    " permalink": "madrona-venture-group-raised-madrona-venture-fund-vi--0494d788",
                    " created_at": "2015-06-04 11:59:08",
                    " updated_at": "2019-04-23 06:13:57",
                    " entity_name": "Madrona Venture Group",
                    " announced_on": "2015-06-04",
                    " raised_amount": 300000000.0,
                    " raised_amount_usd": 300000000.0,
                    " raised_amount_currency_code": "USD"
                },
                {
                    "name": "Prudential Capital Partners III",
                    " type": "fund",
                    " cb_url": "https://www.crunchbase.com/fund/prudential-capital-partners-raised-prudential-capital-partners-iii--b985e20e",
                    " permalink": "prudential-capital-partners-raised-prudential-capital-partners-iii--b985e20e",
                    " created_at": "2010-01-21 02:45:58",
                    " updated_at": "2018-02-12 23:56:09",
                    " entity_name": "Prudential Capital Partners",
                    " announced_on": "2010-01-20",
                    " raised_amount": 965000000.0,
                    " raised_amount_usd": 965000000.0,
                    " raised_amount_currency_code": "USD"
                },
                {
                    "name": "Makara Innovation Fund",
                    " type": "fund",
                    " cb_url": "https://www.crunchbase.com/fund/makara-capital-raised-makara-innovation-fund--e0e371e9",
                    " permalink": "makara-capital-raised-makara-innovation-fund--e0e371e9",
                    " created_at": "2018-07-05 05:49:31",
                    " updated_at": "2018-07-05 05:49:31",
                    " entity_name": "Makara Capital",
                    " announced_on": "2018-07-05",
                    " raised_amount": 150000000.0,
                    " raised_amount_usd": 150000000.0,
                    " raised_amount_currency_code": "USD"
                },
                {
                    "name": "CapitalPitch Ventures Fund 1",
                    " type": "fund",
                    " cb_url": "",
                    " permalink": "",
                    " created_at": "2017-08-04 09:21:49",
                    " updated_at": "2018-07-31 02:40:37",
                    " entity_name": "",
                    " announced_on": "2016-05-31",
                    " raised_amount": 10650000.0,
                    " raised_amount_usd": 7703630.0,
                    " raised_amount_currency_code": "AUD"
                },
                {
                    "name": "Business Angel Co-investment Loan Facility",
                    " type": "fund",
                    " cb_url": "https://www.crunchbase.com/fund/finance-south-east-raised-business-angel-co-investment-loan-facility--d15fb6d0",
                    " permalink": "finance-south-east-raised-business-angel-co-investment-loan-facility--d15fb6d0",
                    " created_at": "2010-10-12 13:21:09",
                    " updated_at": "2018-02-12 23:56:04",
                    " entity_name": "The FSE Group",
                    " announced_on": "2010-10-12",
                    " raised_amount": 1250000.0,
                    " raised_amount_usd": 1976465.0,
                    " raised_amount_currency_code": "GBP"
                },
                {
                    "name": "AB Value Bridge VI",
                    " type": "fund",
                    " cb_url": "https://www.crunchbase.com/fund/ab-value-capital-partners-raised-ab-value-bridge-vi--534fdb6e",
                    " permalink": "ab-value-capital-partners-raised-ab-value-bridge-vi--534fdb6e",
                    " created_at": "2018-01-15 10:39:06",
                    " updated_at": "2018-10-26 18:56:03",
                    " entity_name": "AB Value Capital Partners",
                    " announced_on": "2018-01-11",
                    " raised_amount": 100000000.0,
                    " raised_amount_usd": 100000000.0,
                    " raised_amount_currency_code": "USD"
                },
                {
                    "name": "Club Italia Investmenti",
                    " type": "fund",
                    " cb_url": "https://www.crunchbase.com/fund/nanabianca-raised-club-italia-investmenti--09068f11",
                    " permalink": "nanabianca-raised-club-italia-investmenti--09068f11",
                    " created_at": "2014-09-23 20:13:25",
                    " updated_at": "2018-02-13 01:18:07",
                    " entity_name": "Nanabianca",
                    " announced_on": "2012-01-01",
                    " raised_amount": null,
                    " raised_amount_usd": null,
                    " raised_amount_currency_code": ""
                },
                {
                    "name": "MRCF 5",
                    " type": "fund",
                    " cb_url": "https://www.crunchbase.com/fund/brandon-capital-partners-raised-mrcf-5--bb43ff26",
                    " permalink": "brandon-capital-partners-raised-mrcf-5--bb43ff26",
                    " created_at": "2019-05-01 03:31:21",
                    " updated_at": "2019-05-01 03:31:52",
                    " entity_name": "Brandon Capital Partners",
                    " announced_on": "2019-04-30",
                    " raised_amount": 210000000.0,
                    " raised_amount_usd": 210000000.0,
                    " raised_amount_currency_code": "USD"
                },
                {
                    "name": "LDV Capital II",
                    " type": "fund",
                    " cb_url": "https://www.crunchbase.com/fund/ldv-capital-raised-ldv-capital-ii--58a33e98",
                    " permalink": "ldv-capital-raised-ldv-capital-ii--58a33e98",
                    " created_at": "2018-02-02 03:55:09",
                    " updated_at": "2018-02-12 23:24:06",
                    " entity_name": "LDV Capital",
                    " announced_on": "2018-02-01",
                    " raised_amount": 10000000.0,
                    " raised_amount_usd": 10000000.0,
                    " raised_amount_currency_code": "USD"
                },
                {
                    "name": "Brynwood Partners VIII",
                    " type": "fund",
                    " cb_url": "https://www.crunchbase.com/fund/brynwood-partners-raised-brynwood-partners-viii--4f4b3746",
                    " permalink": "brynwood-partners-raised-brynwood-partners-viii--4f4b3746",
                    " created_at": "2018-01-04 04:21:42",
                    " updated_at": "2018-02-12 23:57:27",
                    " entity_name": "Brynwood Partners",
                    " announced_on": "2018-01-22",
                    " raised_amount": 649000000.0,
                    " raised_amount_usd": 649000000.0,
                    " raised_amount_currency_code": "USD"
                },
                {
                    "name": "GoldPoint Partners Co-Investment V, L.P.",
                    " type": "fund",
                    " cb_url": "https://www.crunchbase.com/fund/goldpoint-partners-raised-goldpoint-partners-co-investment-v--l-p---7f10c52c",
                    " permalink": "goldpoint-partners-raised-goldpoint-partners-co-investment-v--l-p---7f10c52c",
                    " created_at": "2015-01-22 05:39:33",
                    " updated_at": "2018-02-12 23:23:47",
                    " entity_name": "GoldPoint Partners",
                    " announced_on": "2015-01-20",
                    " raised_amount": 675000000.0,
                    " raised_amount_usd": 675000000.0,
                    " raised_amount_currency_code": "USD"
                },
                {
                    "name": "Summit Partners Venture Capital Fund III",
                    " type": "fund",
                    " cb_url": "https://www.crunchbase.com/fund/summit-partners-raised-summit-partners-venture-capital-fund-iii--51914f73",
                    " permalink": "summit-partners-raised-summit-partners-venture-capital-fund-iii--51914f73",
                    " created_at": "2014-05-31 12:00:38",
                    " updated_at": "2018-02-12 23:44:42",
                    " entity_name": "Summit Partners",
                    " announced_on": "2012-01-01",
                    " raised_amount": 520000000.0,
                    " raised_amount_usd": 520000000.0,
                    " raised_amount_currency_code": "USD"
                },
                {
                    "name": "JPV",
                    " type": "fund",
                    " cb_url": "https://www.crunchbase.com/fund/jerusalem-venture-partners-raised-jpv--a740484e",
                    " permalink": "jerusalem-venture-partners-raised-jpv--a740484e",
                    " created_at": "2015-04-12 18:31:05",
                    " updated_at": "2018-02-13 01:18:07",
                    " entity_name": "Jerusalem Venture Partners (JVP)",
                    " announced_on": "1993-01-01",
                    " raised_amount": 20000000.0,
                    " raised_amount_usd": 20000000.0,
                    " raised_amount_currency_code": "USD"
                },
                {
                    "name": "TTV Fund IV",
                    " type": "fund",
                    " cb_url": "https://www.crunchbase.com/fund/ttv-capital-raised-ttv-fund-iv--6b61ca79",
                    " permalink": "ttv-capital-raised-ttv-fund-iv--6b61ca79",
                    " created_at": "2016-08-17 04:33:45",
                    " updated_at": "2018-02-12 23:39:26",
                    " entity_name": "TTV Capital",
                    " announced_on": "2017-03-16",
                    " raised_amount": 93000000.0,
                    " raised_amount_usd": 93000000.0,
                    " raised_amount_currency_code": "USD"
                },
                {
                    "name": "Orion Mine Finance Fund II",
                    " type": "fund",
                    " cb_url": "https://www.crunchbase.com/fund/orion-resource-partners-raised-orion-mine-finance-fund-ii--9780f3b1",
                    " permalink": "orion-resource-partners-raised-orion-mine-finance-fund-ii--9780f3b1",
                    " created_at": "2018-02-12 10:54:30",
                    " updated_at": "2018-02-12 22:33:03",
                    " entity_name": "Orion Resource Partners",
                    " announced_on": "2018-02-09",
                    " raised_amount": 2100000000.0,
                    " raised_amount_usd": 2100000000.0,
                    " raised_amount_currency_code": "USD"
                },
                {
                    "name": "Rosecliff Venture Partners, LP",
                    " type": "fund",
                    " cb_url": "https://www.crunchbase.com/fund/rosecliff-ventures-raised-rosecliff-venture-partners--lp--b542e26e",
                    " permalink": "rosecliff-ventures-raised-rosecliff-venture-partners--lp--b542e26e",
                    " created_at": "2017-02-22 16:10:38",
                    " updated_at": "2018-02-12 23:10:46",
                    " entity_name": "Rosecliff Ventures",
                    " announced_on": "2016-11-14",
                    " raised_amount": 18320000.0,
                    " raised_amount_usd": 18320000.0,
                    " raised_amount_currency_code": "USD"
                },
                {
                    "name": "BRM Capital Fund",
                    " type": "fund",
                    " cb_url": "https://www.crunchbase.com/fund/brm-capital-raised-brm-capital-fund--eb880e4c",
                    " permalink": "brm-capital-raised-brm-capital-fund--eb880e4c",
                    " created_at": "2018-07-04 12:01:21",
                    " updated_at": "2018-07-04 12:01:21",
                    " entity_name": "BRM Capital",
                    " announced_on": "2002-07-08",
                    " raised_amount": 150000000.0,
                    " raised_amount_usd": 150000000.0,
                    " raised_amount_currency_code": "USD"
                },
                {
                    "name": "BOM Capital Biobased Fund Brabant",
                    " type": "fund",
                    " cb_url": "https://www.crunchbase.com/fund/brabantse-ontwikkelings-maatschappij-bom-raised-bom-capital-biobased-fund-brabant--dc914e6d",
                    " permalink": "brabantse-ontwikkelings-maatschappij-bom-raised-bom-capital-biobased-fund-brabant--dc914e6d",
                    " created_at": "2014-05-06 13:22:45",
                    " updated_at": "2018-02-12 23:56:03",
                    " entity_name": "BOM Capital",
                    " announced_on": "2012-09-11",
                    " raised_amount": 10000000.0,
                    " raised_amount_usd": 12849490.0,
                    " raised_amount_currency_code": "EUR"
                },
                {
                    "name": "Freeman Spogli Fund VII",
                    " type": "fund",
                    " cb_url": "https://www.crunchbase.com/fund/freeman-spogli-raised-freeman-spogli-fund-vii--203a1f4e",
                    " permalink": "freeman-spogli-raised-freeman-spogli-fund-vii--203a1f4e",
                    " created_at": "2014-10-23 03:49:27",
                    " updated_at": "2018-02-12 23:46:30",
                    " entity_name": "Freeman Spogli",
                    " announced_on": "2014-10-22",
                    " raised_amount": 1300000000.0,
                    " raised_amount_usd": 1300000000.0,
                    " raised_amount_currency_code": "USD"
                },
                {
                    "name": "Poplar Ventures L.P.",
                    " type": "fund",
                    " cb_url": "https://www.crunchbase.com/fund/poplar-ventures-raised-poplar-ventures-l-p---289e0863",
                    " permalink": "poplar-ventures-raised-poplar-ventures-l-p---289e0863",
                    " created_at": "2019-03-07 23:27:11",
                    " updated_at": "2019-03-08 03:26:30",
                    " entity_name": "Poplar Ventures",
                    " announced_on": "2019-03-07",
                    " raised_amount": 17000000.0,
                    " raised_amount_usd": 17000000.0,
                    " raised_amount_currency_code": "USD"
                },
                {
                    "name": "Bridge Line Ventures",
                    " type": "fund",
                    " cb_url": "https://www.crunchbase.com/fund/bridge-line-ventures-raised-bridge-line-ventures--3c90596d",
                    " permalink": "bridge-line-ventures-raised-bridge-line-ventures--3c90596d",
                    " created_at": "2017-05-25 03:50:50",
                    " updated_at": "2018-02-12 23:46:35",
                    " entity_name": "Bridge Line Ventures",
                    " announced_on": "2017-05-23",
                    " raised_amount": 2003998.0,
                    " raised_amount_usd": 2003998.0,
                    " raised_amount_currency_code": "USD"
                },
                {
                    "name": "China Materialia Venture Capital Fund I",
                    " type": "fund",
                    " cb_url": "https://www.crunchbase.com/fund/china-materialia-raised-china-materialia-venture-capital-fund-i--ecdd0ab0",
                    " permalink": "china-materialia-raised-china-materialia-venture-capital-fund-i--ecdd0ab0",
                    " created_at": "2019-03-11 21:01:09",
                    " updated_at": "2019-03-11 21:01:09",
                    " entity_name": "China Materialia",
                    " announced_on": "2011-06-20",
                    " raised_amount": 150000000.0,
                    " raised_amount_usd": 23162832.0,
                    " raised_amount_currency_code": "CNY"
                },
                {
                    "name": "Comeback Capital Fund",
                    " type": "fund",
                    " cb_url": "https://www.crunchbase.com/fund/comeback-capital-raised-comeback-capital-fund--4dc8cf56",
                    " permalink": "comeback-capital-raised-comeback-capital-fund--4dc8cf56",
                    " created_at": "2018-10-17 06:44:56",
                    " updated_at": "2018-10-17 06:44:56",
                    " entity_name": "Comeback Capital",
                    " announced_on": "2018-10-16",
                    " raised_amount": 2250000.0,
                    " raised_amount_usd": 2250000.0,
                    " raised_amount_currency_code": "USD"
                },
                {
                    "name": "Flagship Pioneering Fund VI",
                    " type": "fund",
                    " cb_url": "https://www.crunchbase.com/fund/flagship-ventures-raised-flagship-pioneering-fund-vi--aa689997",
                    " permalink": "flagship-ventures-raised-flagship-pioneering-fund-vi--aa689997",
                    " created_at": "2017-09-16 03:35:29",
                    " updated_at": "2018-02-12 23:32:23",
                    " entity_name": "Flagship Pioneering",
                    " announced_on": "2017-09-14",
                    " raised_amount": 618000000.0,
                    " raised_amount_usd": 618000000.0,
                    " raised_amount_currency_code": "USD"
                },
                {
                    "name": "The Paragon Fund I",
                    " type": "fund",
                    " cb_url": "https://www.crunchbase.com/fund/paragon-partners-raised-the-paragon-fund-i--66cdfab3",
                    " permalink": "paragon-partners-raised-the-paragon-fund-i--66cdfab3",
                    " created_at": "2015-07-07 07:58:43",
                    " updated_at": "2018-02-13 01:18:07",
                    " entity_name": "Paragon Partners",
                    " announced_on": "2008-07-01",
                    " raised_amount": 222000000.0,
                    " raised_amount_usd": 350396484.0,
                    " raised_amount_currency_code": "EUR"
                },
                {
                    "name": "Real Estate Credit Fund III",
                    " type": "fund",
                    " cb_url": "https://www.crunchbase.com/fund/calmwater-capital-raised-real-estate-credit-fund-iii--60f8bfea",
                    " permalink": "calmwater-capital-raised-real-estate-credit-fund-iii--60f8bfea",
                    " created_at": "2018-01-17 04:40:48",
                    " updated_at": "2018-02-12 23:51:36",
                    " entity_name": "Calmwater Capital",
                    " announced_on": "2018-01-16",
                    " raised_amount": 636000000.0,
                    " raised_amount_usd": 636000000.0,
                    " raised_amount_currency_code": "USD"
                },
                {
                    "name": "M33 Growth I",
                    " type": "fund",
                    " cb_url": "https://www.crunchbase.com/fund/m33-growth-raised-m33-growth-i--17c27f0e",
                    " permalink": "m33-growth-raised-m33-growth-i--17c27f0e",
                    " created_at": "2017-10-14 03:16:27",
                    " updated_at": "2018-10-26 18:56:01",
                    " entity_name": "M33 Growth",
                    " announced_on": "2017-10-13",
                    " raised_amount": 180000000.0,
                    " raised_amount_usd": 180000000.0,
                    " raised_amount_currency_code": "USD"
                },
                {
                    "name": "Newfund1",
                    " type": "fund",
                    " cb_url": "https://www.crunchbase.com/fund/newfund-management-raised-newfund1--1a79fabe",
                    " permalink": "newfund-management-raised-newfund1--1a79fabe",
                    " created_at": "2015-05-15 22:00:47",
                    " updated_at": "2018-02-13 01:18:07",
                    " entity_name": "Newfund Capital",
                    " announced_on": "2008-09-01",
                    " raised_amount": 72000000.0,
                    " raised_amount_usd": 105303801.0,
                    " raised_amount_currency_code": "EUR"
                },
                {
                    "name": "Mozaik Impact Fund",
                    " type": "fund",
                    " cb_url": "https://www.crunchbase.com/fund/mozaik-foundation-raised-mozaik-impact-fund--7569defb",
                    " permalink": "mozaik-foundation-raised-mozaik-impact-fund--7569defb",
                    " created_at": "2017-06-30 18:54:17",
                    " updated_at": "2018-02-13 01:18:09",
                    " entity_name": "Mozaik Foundation",
                    " announced_on": "2013-11-10",
                    " raised_amount": 5000000.0,
                    " raised_amount_usd": 6680321.0,
                    " raised_amount_currency_code": "EUR"
                },
                {
                    "name": "Fund I",
                    " type": "fund",
                    " cb_url": "https://www.crunchbase.com/fund/almaz-capital-raised-fund-i--d546de30",
                    " permalink": "almaz-capital-raised-fund-i--d546de30",
                    " created_at": "2017-11-02 15:54:07",
                    " updated_at": "2018-02-13 00:03:59",
                    " entity_name": "Almaz Capital",
                    " announced_on": "",
                    " raised_amount": 72000000.0,
                    " raised_amount_usd": null,
                    " raised_amount_currency_code": "USD"
                }
            ],
            "cols_type": {
                "name": "VARCHAR",
                " type": "VARCHAR",
                " cb_url": "VARCHAR",
                " permalink": "VARCHAR",
                " created_at": "DATETIME",
                " updated_at": "DATETIME",
                " entity_name": "VARCHAR",
                " announced_on": "DATETIME",
                " raised_amount": "FLOAT",
                " raised_amount_usd": "FLOAT",
                " raised_amount_currency_code": "VARCHAR"
            },
            "table_name": "funds"
        }
    ]
};
var demo_3_json = {
    "data": [
        {
            "content": [
                {
                    "name": "Meridian Entertainment Group",
                    " domain": "meridianconcerts.com",
                    " homepage_url": "http://meridianconcerts.com",
                    " category_list": "Consulting,Events",
                    " short_description": "Meridian Entertainment Group provides with event and entertainment consultation, programming and management services in Michigan."
                },
                {
                    "name": "RushRate",
                    " domain": "",
                    " homepage_url": "",
                    " category_list": "Communities,Internet",
                    " short_description": "Ranking potential members of a fraternity."
                },
                {
                    "name": "specdox",
                    " domain": "specdox.com",
                    " homepage_url": "http://specdox.com",
                    " category_list": "Information Technology,Robotics,Software",
                    " short_description": "Specfox is a web specification tool that allows users to upload screens, add notes, and generate PDFs to share with their developers."
                },
                {
                    "name": "Rhode Island Airport Corporation",
                    " domain": "pvdairport.com",
                    " homepage_url": "http://www.pvdairport.com",
                    " category_list": "Travel",
                    " short_description": "Rhode Island Airport Corporation provides airport services for several airlines."
                },
                {
                    "name": "University of Maiduguri",
                    " domain": "unimaid.edu.ng",
                    " homepage_url": "http://www.unimaid.edu.ng",
                    " category_list": "",
                    " short_description": "The vision of the University is to be a first class institution committed to imparting knowledge and to extending its frontiers."
                },
                {
                    "name": "WTSP-TV",
                    " domain": "wtsp.com",
                    " homepage_url": "http://wtsp.com",
                    " category_list": "Broadcasting,Digital Media,News,Publishing",
                    " short_description": "WTSP-TV is a broadcast media company offering news, breaking news, weather, and live streaming services."
                },
                {
                    "name": "AutomationDirect",
                    " domain": "automationdirect.com",
                    " homepage_url": "http://www.automationdirect.com/",
                    " category_list": "Electronics,Hardware,Manufacturing",
                    " short_description": "AutomationDirect is a distributor of 10,000+ industrial automation products, such as Programmable Logic Controllers (PLCs) & much more."
                },
                {
                    "name": "Fully Functional",
                    " domain": "fullyfunctional.com.au",
                    " homepage_url": "https://fullyfunctional.com.au/",
                    " category_list": "Health Care,Health Diagnostics,Personal Health",
                    " short_description": "Allied Healthcare and Health resource website"
                },
                {
                    "name": "Fox Electronics",
                    " domain": "foxonline.com",
                    " homepage_url": "http://foxonline.com",
                    " category_list": "Electronics,Manufacturing,Product Design,Wearables",
                    " short_description": "Fox Electronics manufactures crystal oscillator's design and supply in Lee County, Florida."
                },
                {
                    "name": "Professional Benefit Administrators, Inc.",
                    " domain": "pbaclaims.com",
                    " homepage_url": "http://pbaclaims.com",
                    " category_list": "",
                    " short_description": "Professional Benefit Administrators is an insurance company offering benefits management services."
                },
                {
                    "name": "Farmacia Online Italia",
                    " domain": "farmaciasanita.com",
                    " homepage_url": "http://www.farmaciasanita.com/",
                    " category_list": "Health Care",
                    " short_description": "Online pharmacy, widespread across Europe and Italy, which offers range of available medical products that can be purchased easily"
                }
            ],
            "cols_type": {
                "name": "VARCHAR",
                " domain": "VARCHAR",
                " homepage_url": "VARCHAR",
                " category_list": "VARCHAR",
                " short_description": "VARCHAR"
            },
            "table_name": "organizations"
        }
    ]
};

const sendMessage = async () => {

  //if newMessage trim is including demo 1, return demo_1_json as the response
  if (newMessage.value.trim().includes('demo 1')) {
    messages.value.push({
      text: demo_1_json,
      isUser: false
    })
    newMessage.value = ''
    shouldAutoScroll.value = true

    return
  }
  
  //if newMessage trim is including demo 2, return demo_2_json as the response
  if (newMessage.value.trim().includes('demo 2')) {
    messages.value.push({
      text: demo_2_json,
      isUser: false
    })
    newMessage.value = ''
    shouldAutoScroll.value = true
    return
  }
  //if newMessage trim is including demo 3
  if (newMessage.value.trim().includes('demo 3')) {
    messages.value.push({
      text: demo_3_json, 
      isUser: false
    })
    newMessage.value = ''
    shouldAutoScroll.value = true
    return
  }

  if (newMessage.value.trim()) {
    // Add user message to chat
    const userMessage = newMessage.value
    messages.value.push({ 
      text: userMessage, 
      isUser: true 
    })
    
    // Reset auto-scroll when sending a new message
    shouldAutoScroll.value = true
    
    // Clear input field
    newMessage.value = ''

    try {
      // Prepare request data
      const requestData = {
        question: userMessage,
        rag: useRAG.value,
        sql: useSQL.value
      }

      // Add loading message that we'll update
      const responseMessageIndex = messages.value.length
      messages.value.push({
        text: '',
        isUser: false,
        isLoading: true
      })

      // Make API call using relative path (will be proxied)
      const response = await fetch('/api/chat_func', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(requestData)
      })

      if (!response.ok) {
        throw new Error('Network response was not ok')
      }

      // Get the response reader for streaming
      const reader = response.body.getReader()
      const decoder = new TextDecoder()
      let accumulatedText = ''

      // Remove loading state when we get the first chunk
      messages.value[responseMessageIndex].isLoading = false

      while (true) {
        const { done, value } = await reader.read()
        
        if (done) {
          break
        }

        // Decode the received chunk and accumulate it
        const chunk = decoder.decode(value, { stream: true })
        accumulatedText += chunk

        // Update the last message with accumulated text
        messages.value[responseMessageIndex] = {
          text: accumulatedText,
          isUser: false,
          isLoading: false
        }
      }

    } catch (error) {
      console.error('错误:', error)
      // Add error message to chat
      messages.value.push({
        text: '抱歉，处理请求时发生错误。请重试。',
        isUser: false,
        isLoading: false
      })
    }
  }
}

// Function to trigger file input click
const triggerFileUpload = () => {
  fileInput.value.click()
}

// Function to handle file upload
const handleFileUpload = (event) => {
  const file = event.target.files[0]
  if (file) {
    // Here you can handle the file upload
    // 1. Add a message showing the file name
    messages.value.push({
      text: `已选择文件：${file.name}`,
      isUser: true
    })
    
    // 2. Upload the file to your server
    // const formData = new FormData()
    // formData.append('file', file)
    // await uploadFile(formData)
    
    // Reset the file input
    event.target.value = ''
  }
}
</script>

<style scoped>
.typing-indicator {
  display: flex;
  align-items: center;
  height: 20px;
}

.typing-indicator span {
  display: inline-block;
  width: 8px;
  height: 8px;
  background-color: #718096;
  border-radius: 50%;
  margin: 0 2px;
  opacity: 0.4;
  animation: typing 1s infinite ease-in-out;
}

.typing-indicator span:nth-child(1) {
  animation-delay: 200ms;
}

.typing-indicator span:nth-child(2) {
  animation-delay: 300ms;
}

.typing-indicator span:nth-child(3) {
  animation-delay: 400ms;
}

@keyframes typing {
  0%, 100% {
    transform: translateY(0);
    opacity: 0.4;
  }
  50% {
    transform: translateY(-5px);
    opacity: 0.8;
  }
}
</style> 