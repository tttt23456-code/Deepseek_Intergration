import os
import sys
import time
import sqlite3
import jieba
import fitz  # PyMuPDF
from docx import Document as DocxDocument
from pptx import Presentation

# 数据库放在用户主目录下（避开 Git 和 OneDrive 同步锁）
DB_PATH = os.path.join(os.path.expanduser("~"), "local_fulltext.db")

# 支持索引的纯文档后缀（自动忽略图片、视频、压缩包、代码依赖等）
SUPPORTED_EXTS = {".pdf", ".docx", ".pptx", ".md", ".txt"}
# 自动跳过的垃圾目录
IGNORE_DIRS = {".git", "node_modules", "venv", "__pycache__", ".venv", "$RECYCLE.BIN"}
# 单文件最大提取字符数（防止超大日志撑爆库，10万字约等于一篇长研报）
MAX_CHARS_PER_FILE = 100_000


def init_db(db_path: str = DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    # 开启 WAL 模式提升并发读写性能
    conn.execute("PRAGMA journal_mode=WAL;")
    # 1. 元数据表：用于增量判断（路径、修改时间、大小）
    conn.execute("""
        CREATE TABLE IF NOT EXISTS files_meta (
            path TEXT PRIMARY KEY,
            filename TEXT,
            mtime REAL,
            size INTEGER,
            status TEXT
        )
    """)
    # 2. FTS5 全文索引虚表：content_seg 存分词结果用于检索，content_raw 存原文用于给 AI 阅读
    conn.execute("""
        CREATE VIRTUAL TABLE IF NOT EXISTS files_fts USING fts5(
            path UNINDEXED,
            filename,
            content_seg,
            content_raw UNINDEXED,
            tokenize='unicode61'
        )
    """)
    conn.commit()
    return conn


def extract_text(file_path: str) -> str:
    ext = os.path.splitext(file_path)[1].lower()
    text_parts = []

    if ext == ".pdf":
        with fitz.open(file_path) as doc:
            if doc.is_encrypted:
                return ""
            for page in doc:
                t = page.get_text("text")
                if t:
                    text_parts.append(t)

    elif ext == ".docx":
        doc = DocxDocument(file_path)
        for p in doc.paragraphs:
            if p.text.strip():
                text_parts.append(p.text)
        for table in doc.tables:
            for row in table.rows:
                row_txt = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_txt:
                    text_parts.append(row_txt)

    elif ext == ".pptx":
        prs = Presentation(file_path)
        for slide in prs.slides:
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text.strip():
                    text_parts.append(shape.text)

    elif ext in (".md", ".txt"):
        for enc in ("utf-8", "gb18030", "latin-1"):
            try:
                with open(file_path, "r", encoding=enc) as f:
                    text_parts.append(f.read(MAX_CHARS_PER_FILE))
                break
            except UnicodeDecodeError:
                continue

    full_text = "\n".join(text_parts).strip()
    return full_text[:MAX_CHARS_PER_FILE]


def index_directory(root_dir: str):
    if not os.path.exists(root_dir):
        print(f"目录不存在: {root_dir}")
        return

    conn = init_db()
    cur = conn.cursor()

    # 预加载已有指纹到内存，增量跳过达到微秒级
    cur.execute("SELECT path, mtime, size FROM files_meta")
    existing = {row[0]: (row[1], row[2]) for row in cur.fetchall()}

    added, updated, skipped, failed = 0, 0, 0, 0
    start_time = time.time()

    print(f"开始扫描目录: {root_dir}")
    print(f"全文索引库位置: {DB_PATH}")

    for dirpath, dirnames, filenames in os.walk(root_dir):
        # 原地过滤忽略目录
        dirnames[:] = [d for d in dirnames if d not in IGNORE_DIRS and not d.startswith(".")]

        for fname in filenames:
            if fname.startswith("~$"):  # 跳过 Office 临时锁文件
                continue
            ext = os.path.splitext(fname)[1].lower()
            if ext not in SUPPORTED_EXTS:
                continue

            fpath = os.path.abspath(os.path.join(dirpath, fname))
            try:
                stat = os.stat(fpath)
                mtime, size = stat.st_mtime, stat.st_size
            except OSError:
                continue

            # 增量检查：未修改直接跳过
            if fpath in existing and existing[fpath] == (mtime, size):
                skipped += 1
                continue

            try:
                raw_text = extract_text(fpath)
                if not raw_text:
                    cur.execute(
                        "INSERT OR REPLACE INTO files_meta VALUES (?, ?, ?, ?, ?)",
                        (fpath, fname, mtime, size, "empty_or_scanned"),
                    )
                    skipped += 1
                    continue

                # 中文分词（搜索引擎模式，兼顾长词与两字词）
                seg_filename = " ".join(jieba.cut_for_search(fname))
                seg_content = " ".join(jieba.cut_for_search(raw_text))

                # 如果是更新文件，先删旧索引
                if fpath in existing:
                    cur.execute("DELETE FROM files_fts WHERE path = ?", (fpath,))
                    updated += 1
                else:
                    added += 1

                cur.execute(
                    "INSERT INTO files_fts (path, filename, content_seg, content_raw) VALUES (?, ?, ?, ?)",
                    (fpath, seg_filename, seg_content, raw_text),
                )
                cur.execute(
                    "INSERT OR REPLACE INTO files_meta VALUES (?, ?, ?, ?, ?)",
                    (fpath, fname, mtime, size, "ok"),
                )

                # 每 50 个文件提交一次磁盘，兼顾速度与断点续传
                if (added + updated) % 50 == 0:
                    conn.commit()
                    elapsed = time.time() - start_time
                    print(f"进度 -> 新增: {added}, 更新: {updated}, 跳过: {skipped}, 失败: {failed} ({elapsed:.1f}s)")

            except Exception as e:
                failed += 1
                cur.execute(
                    "INSERT OR REPLACE INTO files_meta VALUES (?, ?, ?, ?, ?)",
                    (fpath, fname, mtime, size, f"error: {str(e)[:100]}"),
                )

    conn.commit()
    conn.close()
    elapsed = time.time() - start_time
    print(f"\n索引完成！耗时 {elapsed:.1f}s | 新增: {added} | 更新: {updated} | 跳过: {skipped} | 失败: {failed}")


def search_fulltext(query: str, top_k: int = 3, snippet_chars: int = 600) -> list[dict]:
    """供 RAG 问答调用的全文检索函数（按 BM25 相关性排序，并截取关键词周边原文）"""
    if not os.path.exists(DB_PATH):
        return []

    # 提取有效查询词（过滤单字和标点）
    tokens = [t.strip() for t in jieba.cut_for_search(query) if len(t.strip()) >= 2]
    if not tokens:
        tokens = [query.strip()]
    # 拼装 FTS5 OR 查询（防止特殊符号引发语法错误，给每个词加双引号）
    fts_query = " OR ".join(f'"{t.replace(chr(34), "")}"' for t in tokens[:10])

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    try:
        # bm25() 在 SQLite FTS5 中值越小相关性越高，给文件名更高权重 (10.0 vs 1.0)
        cur.execute(
            """
            SELECT path, content_raw, bm25(files_fts, 0.0, 10.0, 1.0, 0.0) AS score
            FROM files_fts
            WHERE files_fts MATCH ?
            ORDER BY score
            LIMIT ?
            """,
            (fts_query, top_k),
        )
        rows = cur.fetchall()
    except sqlite3.OperationalError:
        rows = []
    finally:
        conn.close()

    results = []
    for path, raw_text, score in rows:
        # 在原文中定位第一个命中的关键词，截取前后片段给大模型精读
        pos = -1
        for t in tokens:
            idx = raw_text.lower().find(t.lower())
            if idx != -1:
                pos = idx
                break

        if pos == -1:
            excerpt = raw_text[:snippet_chars]
        else:
            start = max(0, pos - snippet_chars // 3)
            end = min(len(raw_text), start + snippet_chars)
            excerpt = raw_text[start:end]

        results.append({
            "source": f"本地档案: {os.path.basename(path)}",
            "path": path,
            "content": excerpt,
        })
    return results


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print('用法: python fulltext_indexer.py "要扫描的文件夹路径"')
        sys.exit(1)
    index_directory(sys.argv[1])