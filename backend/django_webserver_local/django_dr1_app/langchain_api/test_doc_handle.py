from document_loaders import PdfDocLoader
import os

if __name__ == "__main__":
    # 创建 PdfDocLoader 实例
    loader = PdfDocLoader()
    # 获取文档的绝对路径
    doc_path = os.path.abspath("../test_pdf_data/tanpai_tran.pdf")
    # 加载并分割文本
    loader.load_and_split_text(doc_path)

