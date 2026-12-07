from openai import OpenAI
from django_dr1_app.db_action.vector_db_engine import VectorDataHandle


text_query = "What is the average salary of employees in the company?"
vector_engine = VectorDataHandle(db_name="user",embedding_model="local_api",store_dir="./user")
