from alchemy_engine import SqlUtils
from sqlalchemy import text
import datetime
import json
import os
from openai import OpenAI


def infer_sql_type(value):
    if value is None:
        return "NULL"
    elif isinstance(value, bool):
        return "BOOLEAN"
    elif isinstance(value, int):
        return "INT"
    elif isinstance(value, float):
        return "FLOAT"
    elif isinstance(value, datetime.datetime):
        return "DATETIME"
    elif isinstance(value, datetime.date):
        return "DATE"
    elif isinstance(value, list) or isinstance(value, dict):
        return "JSON"
    elif isinstance(value, str):
        # Try to parse datetime
        try:
            datetime.datetime.fromisoformat(value)
            return "DATETIME"
        except ValueError:
            pass
        try:
            json.loads(value)
            return "JSON"
        except ValueError:
            pass
        return "VARCHAR"
    else:
        return "TEXT"
    
def sql_data_test():
    sql_utils = SqlUtils()
    with sql_utils.engine.connect() as conn:
        query = text("SELECT * FROM user_memory LEFT JOIN dr1_users ON user_memory.user_uuid = dr1_users.user_uuid")
        result = conn.execute(query)
        for row in result:
            for i in row:
                print(i)
                print(infer_sql_type(i)) 

def generater_return_value_test():
    chunks = [1,2,3,4,5,6,6]
    yield "5555"
    for i in chunks:
        yield i

def test_stream():
    generater = generater_return_value_test()
    for i in generater:
        print(i)



def test_vector_api():
    client = OpenAI(
    api_key="sk-4b385917df114afbb00162b6ad5fd486",  # 如果您没有配置环境变量，请在此处用您的API Key进行替换
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1"  # 百炼服务的base_url
)

    completion = client.embeddings.create(
        model="text-embedding-v3",
        input=["what is the correct way to use Bluetooth mouse?"],
        dimensions=1024,
        encoding_format="float"
    )
    resp = completion.model_dump_json()
    resp = json.loads(resp)
    for i in resp["data"]:
        print(i["index"])
        print(len(i["embedding"]))
        print(resp["model"])
        print("--------------------------------")


if __name__ == "__main__":
    # 创建 vector_data_handle 实例，指定数据库名称、嵌入模型和存储
    test_vector_api()