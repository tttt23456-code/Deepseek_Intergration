from sklearn.cluster import DBSCAN
from django_webserver.django_dr1_app.db_action.embbeder import LocalEmbeddingAPI

text_list = [
    "微软确认拟裁员约 9000 人，2023 年以来规模最大一次",
    "乌克兰第聂伯罗市遭袭 致 8 死多伤",
    "乌克兰电力和天然气基础设施遭大规模空袭",
    "乌克兰和俄罗斯逾 80 家公司遭遇黑客攻击",
    "乐高集团总裁兼首席执行官倪志伟：将持续加码投资中国",
    "陈吉宁会见乐高集团倪志伟、默林娱乐集团菲奥娜・伊斯特伍德"]

vectorizer = LocalEmbeddingAPI("django_webserver/django_dr1_app/cloud_api_config.json")

embeddings = vectorizer.embed_documents(text_list)

labels = DBSCAN(eps=0.5, min_samples=2, metric='cosine').fit_predict(embeddings)

for i,ori_text in enumerate(text_list):
    print(f"Label: {labels[i]}, Original Text: {ori_text}")








# [Daily Articles] → [Embedding] → [Similarity Search] → [Assign to cluster]
#                         ↓                ↓
#           [No match] → New cluster → Generate summary
#           [Match]    → Add to existing cluster