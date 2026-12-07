from openai import OpenAI
from flask import Flask, request, jsonify, Response
from logging.config import dictConfig
import json
from uuid import uuid4

apikey = "sk-kisrmstqfdnagodgpxmqniyyskmssfbiegodfnfwahvuwpzx"
client = OpenAI(api_key=apikey, base_url="https://api.siliconflow.cn/v1")

app = Flask(__name__)

def get_chat_response(prompt):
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
            yield chunk_message

@app.route('/api/chat_func', methods=['POST'])
def stream_chat_response():
    prompt = request.get_json()['question']
    gen_res = get_chat_response(prompt)
    return Response(gen_res,mimetype='text/plain')


@app.route("/api/user_auth", methods=['POST'])
def user_auth():
    auth = request.get_json()
    return {"code":'200','grant_passage':True,'message':"success"}


@app.route("/api/user_regi", methods=['POST'])
def user_regi():

    return {"code":'200',"message":"success"}

@app.route('/api/rag_file_upload',methods=['POST'])
def user_file_upload():
    file = request.files.get('file')
    filename = request.form.get('file_name',type=str)
    return {"code":200, 'message':'success','file_uuid':uuid4().hex}

if __name__ == "__main__":
    dictConfig({
        'version': 1,
        'formatters': {'default': {
            'format': '[%(asctime)s] %(levelname)s in %(module)s: %(message)s',
        }},
        'handlers': {'wsgi': {
            'class': 'logging.StreamHandler',
            'stream': 'ext://flask.logging.wsgi_errors_stream',
            'formatter': 'default'
        }},
        'root': {
            'level': 'INFO',
            'handlers': ['wsgi']
        }
    })

    app.run(
        host='0.0.0.0',
        port=4321,
        debug=False
    )
