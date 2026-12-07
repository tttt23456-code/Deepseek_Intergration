import os.path

from langchain_community.document_loaders import PyMuPDFLoader, WebBaseLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from loguru import logger
from langchain_core.documents.base import Document

class PdfDocLoader:
    def __init__(self, chunk_size=1000, chunk_overlap=200):
        # 初始化文本分割器
        self.spliter = RecursiveCharacterTextSplitter(chunk_size=chunk_size, chunk_overlap=chunk_overlap)

    def load_and_split_text(self, file_path):
        # 加载 PDF 文档并进行分割
        doc = PyMuPDFLoader(file_path).load()
        split_text = self.spliter.split_documents(doc)
        # 注意有时作者和标题信息为空，需要重置或找到方法在前端获取
        logger.info(f"Loading pdf {os.path.basename(file_path)} for splitting")
        print(list(split_text[0].metadata.keys()))
        print(type(split_text[0]))
        return split_text

    @staticmethod
    def override_metadata(param_dict: dict, source: Document) -> Document:
        """
        在文档页面上覆盖一个元数据
        :param param_dict: 需要更改的元数据参数字典，格式为 {key:new_value}
        :param source: langchain 核心文档类型 langchain_core.documents.base.Document
        :return: 修改后的 langchain 核心文档对象
        """
        meta_data_keys = source.metadata.keys()
        for keys in param_dict.keys():
            if keys in meta_data_keys:
                source.metadata[keys] = param_dict["keys"]

        return source

    @staticmethod
    def replace_metadata(source: Document, new_metadata: dict):
        """
        完全替换原始元数据
        :param source: langchain 核心文档类型 langchain_core.documents.base.Document
        :param new_metadata: 作为新元数据的字典，将替换原始元数据
        :return: 修改后的 langchain 核心文档对象
        """
        source.metadata = new_metadata
        return source





