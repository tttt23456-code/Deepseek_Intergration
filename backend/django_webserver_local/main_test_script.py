from django_dr1_app.db_action.vector_db_engine import VectorDataHandle

engine = VectorDataHandle(db_name="dr1_test", embedding_model="../local_models/gte-Qwen2-7B-instruct", store_dir="./")
def test_upload():
    file_path = "../test_pdf.pdf"
    engine.add_new_doc(file_path)


def test_retriv():
    prompt = "如何查看流水号"

    vector_search_result = engine.sim_vector_search(prompt,1)
    similarity_search_result = engine.smi_search(return_count=1,query=prompt)
    sim_score_search_res = engine.smi_with_score(return_count=1,query=prompt)

    print(f"vector search: {vector_search_result}")
    print(f"sim search:{similarity_search_result}")
    print(f"sim score search:{sim_score_search_res}")

if __name__ == "__main__":
    test_upload()
    test_retriv()