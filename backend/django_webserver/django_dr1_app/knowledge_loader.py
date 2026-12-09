
import os
from dotenv import load_dotenv
from pathlib import Path
load_dotenv()
from openai import OpenAI
import json
from pathlib import Path
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

import warnings
warnings.filterwarnings("ignore", category=DeprecationWarning)

from langchain_community.document_loaders import DirectoryLoader, PyPDFLoader
from langchain_community.vectorstores import Chroma
from langchain_core.prompts import ChatPromptTemplate
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

# 锁定当前文件所在目录，防止 Django 从 manage.py 启动时路径错位
BASE_DIR = Path(__file__).resolve().parent
ZHIPU_DB_DIR = str(Path.home() / "chroma_db_zhipu")

# 全局缓存，Django 启动后只在首次请求时加载一次向量库
_CACHED_DB = None

def get_vectorstore():
    global _CACHED_DB
    if _CACHED_DB is None:
        embeddings, _ = get_embeddings_and_db_dir("cloud")
        # 直接使用绝对路径加载已有向量库
        _CACHED_DB = build_or_load_vectorstore(
            folder_path=FOLDER_PATH,
            persist_dir=ZHIPU_DB_DIR,
            embeddings=embeddings,
            force_rebuild=False,
        )
    return _CACHED_DB

def query_rag(question: str, k: int = 3, history: list = None) -> dict:
    """供 Django 接口调用的标准 RAG 查询函数（支持多轮上下文）"""
    db = get_vectorstore()
    docs = db.similarity_search(question, k=k)

    # 整理参考来源，方便前端展示引用
    sources = [
        {
            "source": os.path.basename(doc.metadata.get("source", "未知文档")),
            "page": doc.metadata.get("page", 0) + 1,
            "snippet": doc.page_content[:150],
        }
        for doc in docs
    ]

    # 拼接检索到的上下文文本
    context = "\n\n".join(
        f"[来源: {os.path.basename(doc.metadata.get('source', '未知文档'))} 第{doc.metadata.get('page', 0) + 1}页]\n{doc.page_content}"
        for doc in docs
    )

    # 构造发送给 DeepSeek 的多轮消息列表
    messages = [
        {
            "role": "system",
            "content": (
                "你是一个严谨的个人知识库助手。请优先基于提供的【参考资料】回答用户问题，"
                "如果资料中未提及请如实说明，不要编造。请使用清晰的 Markdown 格式（如加粗、分点列表、表格）组织回答。"
            ),
        }
    ]

    # 拼接最近 6 条历史记录（3 轮对话）
    if history:
        for item in history[-6:]:
            role = item.get("role")
            content = item.get("content", "").strip()
            if role in ("user", "assistant") and content:
                messages.append({"role": role, "content": content})

    # 追加当前轮次的参考资料与问题
    messages.append(
        {
            "role": "user",
            "content": f"【参考资料】\n{context}\n\n【当前问题】\n{question}",
        }
    )

# 测试阶段设为 True（用免费 glm-4-flash），正式使用设为 False（切回 DeepSeek）
    USE_FREE_LLM = True

    if USE_FREE_LLM:
        client = OpenAI(
            api_key=os.getenv("ZHIPU_API_KEY"),
            base_url="https://open.bigmodel.cn/api/paas/v4/",
        )
        model_name = "glm-4-flash"
    else:
        client = OpenAI(
            api_key=os.getenv("DEEPSEEK_API_KEY"),
            base_url="https://api.deepseek.com",
        )
        model_name = "deepseek-chat"

    response = client.chat.completions.create(
        model=model_name,
        messages=messages,
        temperature=0.3,
    )

    answer = response.choices[0].message.content

    return {
        "question": question,
        "answer": answer,
        "sources": sources,
    }

# ================= 1. 基础配置 =================
#FOLDER_PATH = r"C:\Users\taotao-x1\OneDrive\AI_Knowledge"
FOLDER_PATH = r"C:\Users\ttwqsup\OneDrive\AI_Knowledge"

# Embedding 引擎开关："local"（本地 BGE）或 "cloud"（云端兼容 Embedding 接口）
EMBEDDING_MODE = "cloud"

# 若已建库且不想重复写入，保持 False；想重新切块入库时改为 True
FORCE_REBUILD = False

# 大语言模型（LLM）：使用 DeepSeek 生成最终回答
# 建议后续迁移至环境变量或配置文件，用完也建议在控制台轮换 Key
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
DEEPSEEK_BASE_URL = "https://api.deepseek.com"
DEEPSEEK_MODEL = "deepseek-chat"

# 云端 Embedding 配置（仅在 EMBEDDING_MODE == "cloud" 时生效）
CLOUD_EMBEDDING_API_KEY = os.getenv("ZHIPU_API_KEY")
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

    query = "奥克兰大学更换代理填写的主要信息是什么？"
    final_answer = ask_knowledge_base(db=db, question=query, k=3)

    print("=" * 50)
    print(final_answer)
    print("=" * 50)

# 记录已入库文件指纹的清单路径（放在纯英文向量库目录内，避开 OneDrive 锁）
MANIFEST_PATH = Path(ZHIPU_DB_DIR) / "indexed_files.json"
# 你的 PDF 存放目录（如果文件上方已有同类变量，可直接复用）
PDF_SOURCE_DIR = Path(r"C:\Users\ttwqsup\OneDrive\AI_Knowledge")


def _load_manifest() -> dict:
    if MANIFEST_PATH.exists():
        try:
            return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def _save_manifest(manifest: dict) -> None:
    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST_PATH.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def sync_knowledge_base() -> dict:
    """
    增量同步本地 PDF 目录到 ChromaDB：
    - 未变动的文件：直接跳过（0 Token 消耗）
    - 新增或修改的文件：切块并追加写入向量库
    """
    if not PDF_SOURCE_DIR.exists():
        return {"status": "error", "message": f"目录不存在: {PDF_SOURCE_DIR}"}

    db = get_vectorstore()
    manifest = _load_manifest()

    pdf_files = list(PDF_SOURCE_DIR.rglob("*.pdf"))
    added_files = []
    skipped_count = 0
    total_new_chunks = 0

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=100,
    )

    for pdf_path in pdf_files:
        file_key = str(pdf_path.resolve())
        stat = pdf_path.stat()
        fingerprint = {"size": stat.st_size, "mtime": stat.st_mtime}

        # 1. 指纹完全一致 -> 跳过
        if manifest.get(file_key) == fingerprint:
            skipped_count += 1
            continue

        # 2. 如果是已入库但被修改过的文件，先清理旧切片防重复
        if file_key in manifest:
            try:
                db._collection.delete(where={"source": file_key})
            except Exception as e:
                print(f"⚠️ 清理旧切片失败 ({pdf_path.name}): {e}")

        # 3. 读取、切块并追加写入向量库
        try:
            print(f"📄 增量入库: {pdf_path.name}")
            loader = PyPDFLoader(file_key)
            docs = loader.load()
            chunks = splitter.split_documents(docs)

            if chunks:
                db.add_documents(chunks)
                total_new_chunks += len(chunks)

            manifest[file_key] = fingerprint
            added_files.append(pdf_path.name)
        except Exception as e:
            print(f"❌ 处理文件失败 ({pdf_path.name}): {e}")

    _save_manifest(manifest)

    return {
        "status": "success",
        "added_files": added_files,
        "added_count": len(added_files),
        "skipped_count": skipped_count,
        "added_chunks": total_new_chunks,
    }



if __name__ == "__main__":
    main()