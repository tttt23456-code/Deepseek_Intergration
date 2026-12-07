#from transformers import AutoTokenizer, AutoModel
import torch
from sentence_transformers import SentenceTransformer
import platform
import numpy as np
from openai import OpenAI
import ollama
import json
# 尝试从 7B deepseekr1 Qwen distll 中提取嵌入
# class DeepSeekR1Embedder:
#     def __init__(self, model_path="../../download/local_runable/DeepSeek-R1-Distill-Qwen-7B"):
#         # 初始化 tokenizer 和模型
#         self.tokenizer = AutoTokenizer.from_pretrained(model_path)
#         self.model = AutoModel.from_pretrained(model_path)
#         self.model.eval()  # 设置模型为评估模式

#     def embed_text(self, text: str) -> list[float]:
#         # 嵌入文本并返回嵌入向量
#         inputs = self.tokenizer(text, return_tensors="pt")
#         with torch.no_grad():
#             outputs = self.model(**inputs)
#         embeddings = outputs.last_hidden_state.mean(dim=1).squeeze().tolist()
#         return embeddings

# 来自阿里巴巴 Hugging Face 仓库的官方实现，Qwen-instruct-7B/1.5B，首次上线。
class QwenInstruct:
    def __init__(self, model_path):
        # 初始化 SentenceTransformer 模型
        if platform.system() == "Windows":
            self.model = SentenceTransformer(model_name_or_path=model_path, trust_remote_code= True, device="cuda")
        elif platform.system() == "Darwin":
            self.model = SentenceTransformer(model_name_or_path=model_path, trust_remote_code= True, device="mps")
        elif platform.system() == "Linux":
            self.model = SentenceTransformer(model_name_or_path=model_path, trust_remote_code= True, device="cuda")
        else:
            self.model = SentenceTransformer(model_name_or_path=model_path, trust_remote_code= True, device="cpu")
        print(self.model.max_seq_length)  # 打印模型的最大序列长度
        self.model.max_seq_length = 8192  # 设置最大序列长度

    def embed_documents(self, text: [str]) -> [list[float]]:
        # 嵌入文档并返回嵌入向量列表
        text_list = text
        embeddings = self.model.encode(text_list)
        return embeddings

    def embed_query(self, text: [str]) -> [list[float]]:
        text_list = text
        embeddings = self.model.encode(text_list,prompt_name='query')
        return embeddings

class OllamaEmbInference:
    def __init__(self, model_name):
        # 初始化 Ollama 模型名称
        self.model_name = model_name

    def emb_text(self, text: str):
        # 使用 Ollama 嵌入文本
        embeddings = ollama.embed(self.model_name, text)
        return embeddings

class CloudEmbeddingAPI:
    def __init__(self, cloud_api_config_path,):
        self.config = self.read_config(cloud_api_config_path)
        self.api_key = self.config["api_key"]
        self.base_url = self.config["base_url"]
        self.model_choice = self.config["model_choice"]
        # self.dimensions = self.config["dimensions"]
        self.encoding_format = self.config["encoding_format"]

    def read_config(self, config_path):
        with open(config_path, "r") as f:
            config = json.load(f)

        config = config["embedding_config"]
        return config
    
    def normalize_embedding(self,embedding_list:[list[float]])->[list[float]]:
        for embedding in embedding_list:
            norm = np.linalg.norm(embedding)
            if norm != 0:
                embedding = embedding/norm
        return embedding_list

    def web_model(self,text: [str])->[list[float]]:
        print(self.api_key)
        print(self.base_url)
        print(self.model_choice)
        print(self.encoding_format)
        client = OpenAI(
        api_key=self.api_key,  # 如果您没有配置环境变量，请在此处用您的API Key进行替换
        base_url=self.base_url  # 百炼服务的base_url
        )

        completion = client.embeddings.create(
            model=self.model_choice,
            input=text,
            dimensions=1024,
            # removed this line cuz we are using local model via vllm, and it does not support dimisions
            encoding_format="float"
        )
        resp = completion.model_dump_json()
        resp = json.loads(resp)
        embedding_list = []
        indexing = 0
        range_emb = len(resp["data"])
        while indexing < range_emb:
            embedding_list.append(resp["data"][indexing]["embedding"])
            indexing += 1
        normalized_embedding_list = self.normalize_embedding(embedding_list)
        return normalized_embedding_list
    def embed_documents(self,text: [str])->[list[float]]:
        text_list = text
        embedding_list = self.web_model(text_list)
        return embedding_list
    def embed_query(self,text:[str])->[list[float]]:
        text_list = text
        embedding_list = self.web_model(text_list)[0]
        print(np.array(embedding_list).shape)
        return embedding_list

class LocalEmbeddingAPI:
    # creating a seprate class just because the local vllm does not have the same interface as the cloud api
    # missing dimensions parameter, and dose not automatically support prompt name etc.
    # considering the fact that we might need to switch between these inference methods, its just better this way. 
    def __init__(self,config_path,sim_mode=False):
        self.config = self.read_config(config_path)
        self.model_choice = self.config["model_choice"]
        self.encoding_format = self.config["encoding_format"]
        self.api_key = self.config["api_key"]
        self.base_url = self.config["base_url"]
        self.emb_sim_mode = sim_mode

    def read_config(self,config_path):
        with open(config_path, "r") as f:
            config = json.load(f)

        config = config["local_embedding_service"]
        return config
    
    def normalize_embedding(self,embedding_list:[list[float]])->[list[float]]:
        for embedding in embedding_list:
            norm = np.linalg.norm(embedding)
            if norm != 0:
                embedding = embedding/norm
        return embedding_list
    

    def web_model(self,text: [str],emb_sim_mode=False)->[list[float]]:
        client = OpenAI(
        api_key=self.api_key,  # 如果您没有配置环境变量，请在此处用您的API Key进行替换
        base_url=self.base_url  # 百炼服务的base_url
        )

        completion = client.embeddings.create(
            model=self.model_choice,
            input=text,
            # removed this line cuz we are using local model via vllm, and it does not support dimisions
            encoding_format="float"
        )
        resp = completion.model_dump_json()
        resp = json.loads(resp)
        #vllm has different response format, extract embedding and reconstruct the list
        #print(resp)
        embedding_list = [i['embedding'] for i in resp['data']]
        normalized_embedding_list = self.normalize_embedding(embedding_list)
        # adding normalization to test for better reuslts
        return normalized_embedding_list

    def embed_documents(self,text: [str])->[list[float]]:
        text_list = text
        embedding_list = self.web_model(text_list)
        return embedding_list
    def embed_query(self,text:[str])->[list[float]]:
        text_list = text
        query_prompt = "Instruct: Given a web search query, retrieve relevant passages that answer the query\nQuery: "
        formatted_query = query_prompt + text_list
        embedding_list = self.web_model(formatted_query)[0]
        return embedding_list
