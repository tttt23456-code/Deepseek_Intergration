from django.urls import path
from . import views

urlpatterns = [
    # Health check endpoint
    path("health", views.health_check, name="health_check"),
    
    # Authentication endpoints
    path("register", views.register_user, name="register_user"),
    path("login", views.login_user, name="login_user"),
    path("logout", views.logout_user, name="logout_user"),
    path("auth-status", views.check_auth_status, name="check_auth_status"),
    
    # Example protected endpoints
    # path("admin-only", views.admin_only_function, name="admin_only_function"),
    # path("user-or-admin", views.user_or_admin_function, name="user_or_admin_function"),
    
    # Existing endpoints (now protected)
    path("chat_func", views.chat_func, name="chat_func"),
    path("rag_file_upload", views.rag_file_upload, name="rag_file_upload"),
    path("check_file_status", views.check_file_status, name="check_file_status"),
    path("process_news", views.process_news, name="process_news"),
    path("get_sql_form_data", views.get_sql_form_data, name="get_sql_form_data"),
    #path("get_news_result", views.get_news_result, name="get_news_result"),
    
    # News stack endpoints
    path("get_news_stack", views.get_news_stack, name="get_news_stack"),
    path("add_news_to_stack", views.add_news_to_stack, name="add_news_to_stack"),
    path("get_sql_data", views.get_sql_data, name="get_sql_data"),
    path("update_news_summary", views.update_news_summary, name="update_news_summary"),
    path("auth/register", views.register_user, name="register_user"),
    path("auth/register-admin", views.register_user, name="register_user"),
    path("auth/verify-email", views.verify_email, name="verify_email"),
    path("get_admin_news_stack", views.get_admin_news_stack, name="get_admin_news_stack"),
    path("get_user_cache_update", views.check_user_cache_update, name="get_user_cache_update"),
    path("dataengine", views.dataengine, name="dataengine"),
    path("save_user_cache_update", views.save_user_cache_update, name="save_user_cache_update"),
    path("public_news_changes", views.public_news_changes, name="public_news_changes"),
    path("get_project_graph_data", views.get_project_graph_data, name="get_project_graph_data"),
    path("add_news_entry", views.add_news_entry, name="add_news_entry"),
    path("get_finance_graph_data", views.get_finance_graph_data, name="get_finance_graph_data"),
    path("rag/ask/", views.rag_ask_view, name="rag_ask"),
    path("rag/sync/", views.rag_sync_view, name="rag_sync"),
    path("rag/sync-notion/", views.rag_sync_notion_view, name="rag_sync_notion"),
]