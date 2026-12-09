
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

import requests
from langchain_core.documents import Document

import jieba
from langchain_core.documents import Document
from .fulltext_indexer import search_fulltext
from langchain_core.documents import Document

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

def hybrid_retrieve(db, question: str, k: int = 5) -> list[Document]:
    """混合检索：向量扩大召回 + 标题/正文关键词精准加权"""
    # 1. 提取问题中的核心词（过滤单字和常见停用词）
    stop_words = {"多少", "什么", "怎么", "如何", "哪些", "请问", "一下", "可以", "关于", "目前", "今年", "明年"}
    keywords = [
        w.strip() for w in jieba.cut_for_search(question)
        if len(w.strip()) >= 2 and w.strip() not in stop_words
    ]

    # 2. 向量扩大召回（先捞 20 条，避免漏掉）
    candidates = db.similarity_search(question, k=max(k * 4, 20))
    seen_contents = {doc.page_content for doc in candidates}

    # 3. 精准补捞：直接去 ChromaDB 查正文或标题里包含核心词的切片
    #    解决“达梦”被“营收预期”淹没的问题
    if keywords:
        raw_data = db.get(include=["documents", "metadatas"])
        docs_all = raw_data.get("documents", [])
        metas_all = raw_data.get("metadatas", [])

        title_hits = []
        for text, meta in zip(docs_all, metas_all):
            if not text or text in seen_contents:
                continue
            src = (meta or {}).get("source", "")
            # 只要笔记标题（如 "Notion: 达梦专家"）命中任意核心词，强制拉入候选池
            if any(kw.lower() in src.lower() for kw in keywords):
                title_hits.append(Document(page_content=text, metadata=meta or {}))
                seen_contents.add(text)
                if len(title_hits) >= 15:  # 防止单篇超长笔记占满
                    break
        candidates = title_hits + candidates

    # 4. 轻量重排（Rerank）：标题命中 > 正文命中 > 原始向量顺序
    def score_doc(doc: Document) -> int:
        src = doc.metadata.get("source", "").lower()
        content = doc.page_content.lower()
        score = 0
        for kw in keywords:
            kw_l = kw.lower()
            if kw_l in src:
                score += 10  # 标题直接命中公司名/主题，最高权重
            if kw_l in content:
                score += 3   # 正文包含关键词，次高权重
        return score

    # 稳定排序：同分时保留原有的向量相似度顺序
    candidates.sort(key=score_doc, reverse=True)
    return candidates[:k]


def query_rag(question: str, k: int = 3, history: list = None) -> dict:
    """供 Django 接口调用的标准 RAG 查询函数（支持多轮上下文）"""
    db = get_vectorstore()
   # 1. 左路：ChromaDB 混合检索（查 Notion 笔记 + 核心文档）
    docs = hybrid_retrieve(db, question, k=k)

    sources = []
    context_parts = []

    for doc in docs:
        src = os.path.basename(doc.metadata.get("source", "未知文档"))
        page = doc.metadata.get("page", 0) + 1
        sources.append({
            "source": src,
            "page": page,
            "snippet": doc.page_content[:150],
        })
        context_parts.append(f"[来源: {src} 第{page}页]\n{doc.page_content}")

    # 2. 右路：SQLite FTS5 全文检索（查本地海量文件夹，0 Token 消耗）
    ft_hits = search_fulltext(question, top_k=3)
    for hit in ft_hits:
        sources.append({
            "source": hit["source"],
            "page": 0,
            "snippet": hit["content"][:150],
        })
        context_parts.append(f"[来源: {hit['source']}]\n{hit['content']}")

    # 合并两路检索结果
    context = "\n\n---\n\n".join(context_parts)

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

# ==================== Notion 增量同步 ====================
NOTION_HEADERS_BASE = {"Notion-Version": "2022-06-28"}


def _get_notion_headers() -> dict:
    token = os.getenv("NOTION_API_KEY", "").strip()
    if not token:
        raise ValueError("未检测到 NOTION_API_KEY，请检查 .env 配置")
    return {
        "Authorization": f"Bearer {token}",
        "Notion-Version": "2022-06-28",
        "Content-Type": "application/json",
    }


def _extract_notion_title(page: dict) -> str:
    """从 Notion Page 对象中提取标题"""
    props = page.get("properties", {})
    for prop in props.values():
        if prop.get("type") == "title":
            title_items = prop.get("title", [])
            text = "".join(t.get("plain_text", "") for t in title_items).strip()
            if text:
                return text
    return "未命名 Notion 页面"


def _extract_block_text(block: dict) -> str:
    """提取单个 Block 的纯文本"""
    b_type = block.get("type", "")
    data = block.get(b_type, {})
    if not isinstance(data, dict):
        return ""

    if "rich_text" in data:
        text = "".join(t.get("plain_text", "") for t in data["rich_text"]).strip()
        if not text:
            return ""
        if b_type.startswith("heading_"):
            return f"## {text}"
        if b_type in ("bulleted_list_item", "numbered_list_item", "to_do"):
            return f"- {text}"
        return text

    if b_type == "table_row":
        cells = data.get("cells", [])
        row_texts = ["".join(t.get("plain_text", "") for t in cell).strip() for cell in cells]
        return " | ".join(row_texts)

    return ""


def _fetch_page_content(page_id: str, headers: dict) -> str:
    """分页拉取单个 Notion 页面的全部文本块"""
    lines = []
    cursor = None
    while True:
        url = f"https://api.notion.com/v1/blocks/{page_id}/children?page_size=100"
        if cursor:
            url += f"&start_cursor={cursor}"
        res = requests.get(url, headers=headers, timeout=20)
        if res.status_code != 200:
            break
        data = res.json()
        for block in data.get("results", []):
            line = _extract_block_text(block)
            if line:
                lines.append(line)
        if not data.get("has_more"):
            break
        cursor = data.get("next_cursor")
    return "\n".join(lines)


def sync_notion_pages(max_pages: int = 20) -> dict:
    """增量同步 Notion 页面到 ChromaDB（按 page_id + last_edited_time 去重）"""
    headers = _get_notion_headers()
    db = get_vectorstore()

    # 指纹文件与向量库同目录
    persist_dir = getattr(db, "_persist_directory", None) or os.path.dirname(os.path.abspath(__file__))
    manifest_path = os.path.join(persist_dir, "indexed_notion.json")
    manifest = {}
    if os.path.exists(manifest_path):
        with open(manifest_path, "r", encoding="utf-8") as f:
            manifest = json.load(f)

# 分页拉取全部授权页面（按最后编辑时间倒序，新笔记排在最前）
    pages = []
    cursor = None
    while True:
        payload = {
            "filter": {"value": "page", "property": "object"},
            "sort": {"direction": "descending", "timestamp": "last_edited_time"},
            "page_size": 100,
        }
        if cursor:
            payload["start_cursor"] = cursor

        res = requests.post(
            "https://api.notion.com/v1/search",
            headers=headers,
            json=payload,
            timeout=20,
        )
        res.raise_for_status()
        data = res.json()
        pages.extend(data.get("results", []))

        if not data.get("has_more"):
            break
        cursor = data.get("next_cursor")

    splitter = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=100)
    added_pages = 0
    skipped_pages = 0
    added_chunks = 0

    for page in pages:
        page_id = page.get("id")
        last_edited = page.get("last_edited_time", "")
        title = _extract_notion_title(page)

        # 指纹一致则跳过（0 Token 消耗）
        if manifest.get(page_id, {}).get("last_edited_time") == last_edited:
            skipped_pages += 1
            continue

        # 达到单次同步上限则停止，剩余页面下次点同步继续
        if added_pages >= max_pages:
            break

        content = _fetch_page_content(page_id, headers)
        if not content.strip():
            # 空页面也记录指纹，避免下次重复扫描
            manifest[page_id] = {"title": title, "last_edited_time": last_edited}
            skipped_pages += 1
            continue

        # 如果是更新过的旧页面，先删除旧切片
        if page_id in manifest:
            try:
                db._collection.delete(where={"notion_page_id": page_id})
            except Exception:
                pass

        doc = Document(
            page_content=f"【Notion 笔记：{title}】\n{content}",
            metadata={
                "source": f"Notion: {title}",
                "page": 0,
                "notion_page_id": page_id,
            },
        )
        chunks = splitter.split_documents([doc])
        for c in chunks:
             c.page_content = f"【{title}】\n{c.page_content}"

        if chunks:
            # 智谱 Embedding 单次最多 64 条，按 32 条分批写入
            batch_size = 32
            for i in range(0, len(chunks), batch_size):
                db.add_documents(chunks[i : i + batch_size])
            added_chunks += len(chunks)

        manifest[page_id] = {"title": title, "last_edited_time": last_edited}
        added_pages += 1

        # 每完成一篇立刻写入指纹文件，支持断点续传
        with open(manifest_path, "w", encoding="utf-8") as f:
            json.dump(manifest, f, ensure_ascii=False, indent=2)
        print(f"[{added_pages}] 已同步: {title} ({len(chunks)} 切片)")

    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    return {
        "added_pages": added_pages,
        "skipped_pages": skipped_pages,
        "added_chunks": added_chunks,
        "total_scanned": len(pages),
    }

if __name__ == "__main__":
    main()