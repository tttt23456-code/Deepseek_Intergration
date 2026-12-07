from django_dr1_app.db_action.vector_db_engine import VectorDataHandle
import uuid
from django_dr1_app.db_action.alchemy_engine import SqlUtils
import tqdm
sql_engine = SqlUtils()


def upload_from_news_stack(news_stack):
    vector_engines = {"admin":VectorDataHandle(db_name="admin",embedding_model="cloud_api",store_dir="./admin"),
                    "user":VectorDataHandle(db_name="user",embedding_model="cloud_api",store_dir="./user")}

    user_engine = vector_engines["user"]

    for news_item in tqdm.tqdm(news_stack):
        file_uuid = news_item["news_id"]
        user_engine.add_new_doc_from_text(news_item["summary"], news_item, file_uuid)






def main():
    news_stack = sql_engine.get_news_stack_entries(0,1000)
    print(len(news_stack))
    test_news = news_stack[0]
    print(test_news.keys())
    upload_from_news_stack(news_stack)






if __name__ == "__main__":
    main()