from langchain_ollama import OllamaEmbeddings
import ollama
from embbeder import DeepSeekR1Embedder, QwenInstruct
from transformers import pipeline
import json

text = "this is a test"

# 创建 DeepSeekR1Embedder 实例
# embeder = DeepSeekR1Embedder()
# custom_emb_res = embeder.embed_text(text)
# 创建特征提取管道
# trans_pipe = pipeline('feature-extraction',
#                      model='../../download/local_runable/DeepSeek-R1-Distill-Qwen-7B',
#                      device=-1)
# custom_emb_res = trans_pipe(text)

# 创建 QwenInstruct 实例
embeder_Qwen = QwenInstruct(model_path="../../download/local_runable/gte-Qwen2-1.5B-instruct")
# 嵌入文本并将结果转换为列表
custom_emb_res = embeder_Qwen.embed_text(text).tolist()
# 将结果写入 JSON 文件
with open("emb_res3.json", "w", encoding='utf8') as jfile:
    # res_json = {"custom": custom_emb_res, "pipe_embed": pipe_embed}
    res_json = {"result": custom_emb_res}
    print(res_json)
    json.dump(res_json, jfile)
