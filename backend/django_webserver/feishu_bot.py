import os
import json
import threading
import requests
from dotenv import load_dotenv
import lark_oapi as lark
from lark_oapi.api.im.v1 import (
    CreateMessageRequest,
    CreateMessageRequestBody,
    P2ImMessageReceiveV1,
)

# 加载根目录的 .env
load_dotenv(os.path.join(os.path.dirname(__file__), "..", "..", ".env"))

APP_ID = os.getenv("FEISHU_APP_ID", "").strip()
APP_SECRET = os.getenv("FEISHU_APP_SECRET", "").strip()

# 直接复用你本地 Django 的 RAG 接口（保持和网页版 100% 一致的双路召回效果）
DJANGO_RAG_ASK_URL = "http://127.0.0.1:8000/api/rag/ask/"
DJANGO_SYNC_NOTION_URL = "http://127.0.0.1:8000/api/rag/sync-notion/"

# 创建用于发送消息的 API 客户端
api_client = lark.Client.builder().app_id(APP_ID).app_secret(APP_SECRET).build()

# 简单的消息去重集合，防止网络波动导致重复回答
processed_msg_ids = set()


def send_text_message(chat_id: str, text: str):
    """向指定会话发送文本消息"""
    request = (
        CreateMessageRequest.builder()
        .receive_id_type("chat_id")
        .request_body(
            CreateMessageRequestBody.builder()
            .receive_id(chat_id)
            .msg_type("text")
            .content(json.dumps({"text": text}, ensure_ascii=False))
            .build()
        )
        .build()
    )
    response = api_client.im.v1.message.create(request)
    if not response.success():
        print(f"发送消息失败: code={response.code}, msg={response.msg}")


def handle_query_async(chat_id: str, user_text: str):
    """在独立线程中调用本地 RAG 接口并回复"""
    try:
        # 快捷指令：发送 /sync 触发 Notion 增量同步
        if user_text.strip().lower() == "/sync":
            send_text_message(chat_id, "正在增量同步 Notion 笔记，请稍候...")
            res = requests.post(DJANGO_SYNC_NOTION_URL, timeout=120)
            data = res.json()
            if res.ok:
                reply = (
                    f"Notion 同步完成：新增/更新 {data.get('added_pages', 0)} 篇"
                    f"（{data.get('added_chunks', 0)} 个切片），跳过 {data.get('skipped_pages', 0)} 篇。"
                )
            else:
                reply = f"同步失败：{data.get('error', res.text)}"
            send_text_message(chat_id, reply)
            return

        # 正常问答：请求本地 Django RAG 接口
        res = requests.post(
            DJANGO_RAG_ASK_URL,
            json={"question": user_text, "k": 5, "history": []},
            timeout=90,
        )
        data = res.json()
        if not res.ok:
            send_text_message(chat_id, f"知识库接口异常：{data.get('error', res.text)}")
            return

        answer = data.get("answer", "未生成有效回答")
        sources = data.get("sources", [])

        # 拼接参考来源
        if sources:
            unique_sources = []
            for s in sources:
                name = s.get("source", "")
                if name and name not in unique_sources:
                    unique_sources.append(name)
            if unique_sources:
                answer += "\n\n---\n参考来源：\n" + "\n".join(f"- {s}" for s in unique_sources)

        send_text_message(chat_id, answer)

    except requests.exceptions.ConnectionError:
        send_text_message(chat_id, "连接本地知识库失败，请确认 Django 服务 (127.0.0.1:8000) 已启动。")
    except Exception as e:
        send_text_message(chat_id, f"处理出错：{str(e)}")


def on_message_receive(data: P2ImMessageReceiveV1):
    """收到飞书消息时的回调"""
    msg = data.event.message
    msg_id = msg.message_id

    if msg_id in processed_msg_ids:
        return
    processed_msg_ids.add(msg_id)
    if len(processed_msg_ids) > 500:
        processed_msg_ids.clear()

    if msg.message_type != "text":
        send_text_message(msg.chat_id, "目前仅支持文本提问，请直接发文字。")
        return

    content_dict = json.loads(msg.content)
    user_text = content_dict.get("text", "").strip()
    if not user_text:
        return

    print(f"[收到飞书提问] {user_text}")
    # 开启后台线程处理，立刻返回给飞书避免超时重试
    threading.Thread(
        target=handle_query_async, args=(msg.chat_id, user_text), daemon=True
    ).start()


if __name__ == "__main__":
    if not APP_ID or not APP_SECRET:
        raise ValueError("请先在 .env 中配置 FEISHU_APP_ID 和 FEISHU_APP_SECRET")

    print("正在建立飞书长连接...")
    event_handler = (
        lark.EventDispatcherHandler.builder("", "")
        .register_p2_im_message_receive_v1(on_message_receive)
        .build()
    )
    ws_client = lark.ws.Client(
        APP_ID,
        APP_SECRET,
        event_handler=event_handler,
        log_level=lark.LogLevel.INFO,
    )
    ws_client.start()