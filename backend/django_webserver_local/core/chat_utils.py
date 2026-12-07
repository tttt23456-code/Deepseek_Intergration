from openai import OpenAI

apikey = "sk-kisrmstqfdnagodgpxmqniyyskmssfbiegodfnfwahvuwpzx"
client = OpenAI(api_key=apikey,base_url="https://api.siliconflow.cn/v1")

def stream_chat_response(prompt):
    url = "https://api.siliconflow.cn/v1/chat/completions"
    messages = [
        {"role": "system", "content": "You are a helpful assistant.Answer the question based on document content"},
        {"role": "user", "content": prompt}
    ]

    response = client.chat.completions.create(
        model="deepseek-ai/DeepSeek-V3",
        messages=messages,
        temperature=0.7,
        max_tokens=1024,
        stream=True
    )
    for chunk in response:
        chunk_message = chunk.choices[0].delta.content
        if chunk_message:
            print(chunk_message,end='',flush=True)

if __name__ == "__main__":
    stream_chat_response("In your opinion which country currently is the strongest around the world?")