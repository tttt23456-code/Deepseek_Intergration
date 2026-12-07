from django_dr1_app.db_action.vector_db_engine import VectorDataHandle
from django_dr1_app.db_action.

class UpTask:
    def __init__(self):
        self.engine = VectorDataHandle(db_name=self.configs["db_name"],
                                       embedding_model=self.configs["rag_model_path"],
                                       store_dir="./")