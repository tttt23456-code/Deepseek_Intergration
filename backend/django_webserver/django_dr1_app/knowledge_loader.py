
import os
import warnings

warnings.filterwarnings("ignore", category=DeprecationWarning)

from langchain_community.document_loaders import DirectoryLoader, PyPDFLoader
from langchain_community.vectorstores import Chroma
from langchain_core.prompts import ChatPromptTemplate
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

# ================= 1. 基础配置 =================
#FOLDER_PATH = r"C:\Users\taotao-x1\OneDrive\AI_Knowledge"
FOLDER_PATH = r"C:\Users\ttwqsup\OneDrive\AI_Knowledge"

# Embedding 引擎开关："local"（本地 BGE）或 "cloud"（云端兼容 Embedding 接口）
EMBEDDING_MODE = "cloud"

# 若已建库且不想重复写入，保持 False；想重新切块入库时改为 True
FORCE_REBUILD = False

# 大语言模型（LLM）：使用 DeepSeek 生成最终回答
# 建议后续迁移至环境变量或配置文件，用完也建议在控制台轮换 Key
DEEPSEEK_API_KEY = "-"
DEEPSEEK_BASE_URL = "https://api.deepseek.com"
DEEPSEEK_MODEL = "deepseek-chat"

# 云端 Embedding 配置（仅在 EMBEDDING_MODE == "cloud" 时生效）
CLOUD_EMBEDDING_API_KEY = "-"
CLOUD_EMBEDDING_BASE_URL = "https://open.bigmodel.cn/api/paas/v4/"
CLOUD_EMBEDDING_MODEL = "embedding-3"


def get_embeddings_and_db_dir(mode: str):
    if mode == "local":
        print("🧠 正在初始化 [本地] Embedding 模型 (BAAI/bge-small-zh-v1.5)...")
        # 若 ThinkPad CUDA 环境就绪，可将 device 改为 "cuda"
        emb = HuggingFaceEmbeddings(
            model_name="BAAI/bge-small-zh-v1.5",
            model_kwargs={"device": "cpu"},
        )
        return emb, "./chroma_db_local"

    if mode == "cloud":
        print("☁️ 正在初始化 [云端] Embedding 模型...")
        emb = OpenAIEmbeddings(
            api_key=CLOUD_EMBEDDING_API_KEY,
            base_url=CLOUD_EMBEDDING_BASE_URL,
            model=CLOUD_EMBEDDING_MODEL,
        )
        return emb, "./chroma_db_zhipu"

    raise ValueError(f"不支持的 EMBEDDING_MODE: {mode}，请使用 'local' 或 'cloud'")


def build_or_load_vectorstore(folder_path: str, persist_dir: str, embeddings, force_rebuild: bool = False) -> Chroma:
    db_exists = os.path.exists(persist_dir) and len(os.listdir(persist_dir)) > 0

    if db_exists and not force_rebuild:
        print(f"📂 检测到已有向量库 ({persist_dir})，直接加载复用...")
        return Chroma(persist_directory=persist_dir, embedding_function=embeddings)

    print(f"📂 正在扫描 PDF 目录: {folder_path} ...")
    loader = DirectoryLoader(folder_path, glob="**/*.pdf", loader_cls=PyPDFLoader)
    docs = loader.load()
    print(f"🎉 成功加载了 {len(docs)} 页 PDF 内容！")

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50,
    )
    split_docs = text_splitter.split_documents(docs)
    print(f"✂️ 文档切分完成，共生成 {len(split_docs)} 个文本块。")

    print(f"💾 正在写入 ChromaDB ({persist_dir}) ...")
    return Chroma.from_documents(
        documents=split_docs,
        embedding=embeddings,
        persist_directory=persist_dir,
    )


def format_context(docs) -> str:
    formatted = []
    for i, doc in enumerate(docs, start=1):
        source_path = doc.metadata.get("source", "未知文件")
        file_name = os.path.basename(source_path)
        raw_page = doc.metadata.get("page")
        page_str = f"第 {raw_page + 1} 页" if isinstance(raw_page, int) else "页码未知"
        formatted.append(f"[片段 {i} | {file_name} | {page_str}]\n{doc.page_content}")
    return "\n\n---\n\n".join(formatted)


def ask_knowledge_base(db: Chroma, question: str, k: int = 3):
    print(f"\n🧐 问题: {question}")
    relevant_docs = db.similarity_search(question, k=k)

    print(f"🎯 检索到 {len(relevant_docs)} 个相关片段：")
    for i, doc in enumerate(relevant_docs, start=1):
        raw_page = doc.metadata.get("page")
        page_str = f"第 {raw_page + 1} 页" if isinstance(raw_page, int) else "页码未知"
        print(f"  - [片段 {i}] ({page_str}) {doc.page_content[:80].replace(chr(10), ' ')}...")

    context_text = format_context(relevant_docs)

    llm = ChatOpenAI(
        api_key=DEEPSEEK_API_KEY,
        base_url=DEEPSEEK_BASE_URL,
        model=DEEPSEEK_MODEL,
        temperature=0.2,
    )

    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            "你是一个严谨的知识库问答助手。请严格依据【参考资料】回答问题，"
            "如果资料中没有相关信息，请明确说明“资料中未提及”，不要猜测或编造。"
            "回答时请清晰列出依据的文件名与页码。"
        ),
        (
            "human",
            "【参考资料】\n{context}\n\n【用户问题】\n{question}"
        ),
    ])

    print("\n🤖 正在调用 DeepSeek 生成回答...\n")
    chain = prompt | llm
    answer = chain.invoke({"context": context_text, "question": question})
    return answer.content


def main():
    embeddings, persist_dir = get_embeddings_and_db_dir(EMBEDDING_MODE)
    db = build_or_load_vectorstore(
        folder_path=FOLDER_PATH,
        persist_dir=persist_dir,
        embeddings=embeddings,
        force_rebuild=FORCE_REBUILD,
    )

    query = "万界数据公司的核心业务或者主营方向是什么？"
    final_answer = ask_knowledge_base(db=db, question=query, k=3)

    print("=" * 50)
    print(final_answer)
    print("=" * 50)


if __name__ == "__main__":
    main()