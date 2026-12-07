from django_dr1_app.langchain_api.document_loaders import PdfDocLoader
# import chromadb  # 导入 chromadb 库（当前未使用）
from chromadb.config import Settings
from sklearn.cluster import DBSCAN
import ollama  # 导入 ollama 库
#from langchain_ollama import OllamaEmbeddings  # 导入 OllamaEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter  # 导入文本分割器
from concurrent.futures import ThreadPoolExecutor  # 导入线程池执行器
from langchain_chroma import Chroma  # 导入 Chroma 向量数据库
from django_dr1_app.langchain_api.document_loaders import PdfDocLoader  # 导入 PDF 文档加载器
from django_dr1_app.db_action.embbeder import QwenInstruct  # 导入嵌入模型
from django_dr1_app.db_action.embbeder import CloudEmbeddingAPI,LocalEmbeddingAPI
from uuid import uuid4  # 导入 UUID 生成器
from langchain_core.documents.base import Document  # 导入文档基类
from django_dr1_app.db_action.alchemy_engine import SqlUtils
import json
from loguru import logger


class VectorDataHandle:

    def __init__(self,db_name: str, embedding_model: str,
                 store_dir: str):
        #self.chroma_client = chromadb.Client(Settings(persist_directory="./chroma_langchain_db"))
        #self.emb_func = OllamaEmbeddings(model = embedding_model)
        self.doc_loader = PdfDocLoader()
        self.sql_engine = SqlUtils()
        if embedding_model == "cloud_api":
            self.emb_func = CloudEmbeddingAPI("django_dr1_app/cloud_api_config.json")
        elif embedding_model == "local_api":
            self.emb_func = LocalEmbeddingAPI("django_dr1_app/cloud_api_config.json")
        else:
            self.emb_func = QwenInstruct(embedding_model)

        #this emb_func needs to be replaced in the future, for more stable and
        #scaleable solution in production env.

        self.vector_db = Chroma(collection_name=db_name, persist_directory="./chroma_langchian_db",
                                    embedding_function=self.emb_func,collection_metadata={"hnsw:space":"cosine"})
        print(self.vector_db._collection_metadata)
        
        self.valid_search_method = ["sim_search","sim_search_with_score","vector_search_vector"]

        self.spliter = RecursiveCharacterTextSplitter(chunk_size = 800, chunk_overlap = 150)

        self.info_retriver = self.vector_db.as_retriever()
    def emb_engine(self,text_chunk):
        # 嵌入文本块
        return self.emb_func.embed_documents(text_chunk.page_content)

    def show_collection_details(self):
        for document in self.vector_db.get()["metadatas"]:
            for i in document:
                print(i)
                print("--------------------------------")

    def add_new_doc(self, file_uuid, doc_path: str):
        # 加载并分割文档
        documents = self.doc_loader.load_and_split_text(doc_path)
        print(len(documents))
        #doc = pdf_loader.load_document()
        uuids = [uuid4().hex for _ in range(len(documents))]
        db_uuid_list = ",".join(uuids)
        self.vector_db.add_documents(documents=documents,ids=uuids)
        self.sql_engine.file_upload_tracker_update_chroma_id_mapping(file_uuid,db_uuid_list)


    def add_new_doc_from_text(self,text_chunk,metadata,file_uuid=uuid4().hex):
        # adding this part for news processing, but also able to handle any text chunk.
        splited_text = self.spliter.split_text(text_chunk)
        uuids = [uuid4().hex for _ in range(len(splited_text))]
        db_uuid_list = ",".join(uuids)
        generated_docs = [Document(page_content=text,metadata=metadata) for text in splited_text]
        logger.info(f"updating vector db with {len(generated_docs)} documents")
        self.vector_db.add_documents(documents=generated_docs,ids=uuids)
        self.sql_engine.file_upload_tracker_update_chroma_id_mapping(file_uuid,db_uuid_list)

    def update_doc(self,doc_ids:[str],doc_contents:[Document])->None:
        # 更新文档
        self.vector_db.update_documents(doc_ids,doc_contents)
        
    
    def delete_doc(self,file_uuid)->None:
        # 删除文档
        db_uuid_list = self.sql_engine.file_upload_tracker_fetch_chroma_id_mapping(file_uuid)
        db_uuid_list = db_uuid_list.split(",")
        self.vector_db.delete(ids=db_uuid_list)
        self.sql_engine.file_upload_tracker_delete(file_uuid)

    def smi_search(self,return_count:int, query, filter_by=None)->list[Document]:
        """
        通过 Chroma 执行相似性搜索，不调用向量，即使没有生成嵌入也可以运行
        :param return_count: 返回的结果数量
        :param query: 用户问题或描述
        :param filter_by: 通过元数据过滤数据库，可以为 None，默认值为 None，调用时应传递字典
        :return: 文档对象列表
        """
        result = self.vector_db.similarity_search(query,k=return_count,filter=filter_by)
        return result

    def smi_with_score(self,return_count:int, query,score_thresh_hold=0.9,filter_by=None)->list[(float,Document)]:
        """
        类似于 smi_search，但这次带有分数，0 表示完全不相关，1 表示最相关
        我们还可以设置阈值
        :param return_count: 返回的结果数量
        :param query: 用户问题或描述
        :param score_thresh_hold: 设置 0 到 1 之间的阈值以过滤结果
        :param filter_by: 通过元数据过滤数据库，可以为 None，默认值为 None，调用时应传递字典
        :return: [(分数, 文档)] 的元组列表
        """
        #adding this part to fix a bug in chromadb where score_threshold is negative and the actual score is 1-score_thresh_hold
        #TODO: think how ot fix this in the future, it is not returnning the cosine similarity score, but the cosine distance score
        #and changing the metadata metric does not work, need to find the source of similarity function or impliment a custom one.
        #logger.info(f"embedding: {self.emb_func.embed_query(query)}")
        query = "Instruct: Given a web search query, retrieve relevant passages that answer the query\nQuery: " + query
        logger.info(f"query: {query}")
        logger.info(f"embedding: {self.emb_func.embed_query(query)}")
        result = self.vector_db.similarity_search_with_relevance_scores(query,k=return_count,
                                                                        filter=filter_by,
                                                                        score_threshold=score_thresh_hold)
        logger.info(f"returnning {len(result)} search results from vector db")

        return result

    def sim_vector_search(self,query,return_count:int):
        """
        :param query: 用户问题或描述
        :param return_count: 返回的结果数量
        :return: 文档对象列表
        """
        logger.info(f"embedding: {self.emb_func.embed_query(query)}")
        result = self.vector_db.similarity_search_by_vector(embedding=self.emb_func.embed_query(query),
                                                   k=return_count)
        return result


    def clustering_dbscan(self,news_object:list[dict]):
        """
        :param news_list: original news api response
        :param return_count: 返回的结果数量
        :return: 文档对象列表
        """
        news_list = [news["summary"] for news in news_object]
        news_json = {"data":news_list}
        with open("news_list.json","w",encoding="utf-8") as f:
            json.dump(news_json,f,ensure_ascii=False)
        logger.info(f"embedding news list with {len(news_list)} news")
        logger.info(f"news list: {news_list}")
        embeddings = self.emb_func.embed_documents(news_list)

        labels = DBSCAN(eps=0.5, min_samples=2, metric='cosine').fit_predict(embeddings)
        labeled_format = {}

        for i,ori_text in enumerate(news_list):
            #print(f"Label: {labels[i]}, Original Text: {ori_text}")
            #news_object[i]["cluster_label"] = labels[i]
            current_label = labels[i]
            if current_label not in labeled_format:
                labeled_format[current_label] = []
            labeled_format[current_label].append(news_object[i])
        return labeled_format


    
    


