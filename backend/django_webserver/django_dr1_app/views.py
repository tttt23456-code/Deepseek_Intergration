from django.shortcuts import render
from django.http import HttpResponse,HttpRequest,StreamingHttpResponse
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.contrib.sites.shortcuts import get_current_site
from django.utils.http import urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from rest_framework.authtoken.models import Token
from django.utils.http import urlsafe_base64_encode
from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.template.loader import render_to_string
from django.core.cache import cache
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated, IsAdminUser
from rest_framework.response import Response
from loguru import logger
from rest_framework import status
from uuid import uuid4
from django_dr1_app.db_action.alchemy_engine import SqlUtils
import requests
import json
import asyncio
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
from django_dr1_app.db_action.vector_db_engine import VectorDataHandle
import os
from datetime import datetime
import uuid
from django.conf import settings
import re
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from django_dr1_app.clean_news_page import MainContent
from webdriver_manager.chrome import ChromeDriverManager
from .knowledge_loader import query_rag, sync_knowledge_base

#from webdriver_manager.firefox import GeckoDriverManager
from bs4 import BeautifulSoup
import time
from sqlalchemy import text
import psutil

# from .models import UploadedDocument
# from .serializers import UserSerializer, UploadedDocumentSerializer
from .rag_utils import langchain_loader
from django_dr1_app.chat_utils import ChatUtils
from .serializers import UserRegistrationSerializer, UserLoginSerializer
from .models import UserProfile

import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from .knowledge_loader import query_rag, sync_notion_pages

@csrf_exempt
@require_POST
def rag_ask_view(request):
    try:
        body = json.loads(request.body.decode("utf-8"))
        question = body.get("question", "").strip()
        k = int(body.get("k", 3))
        history = body.get("history", [])  # 新增：接收历史对话

        if not question:
            return JsonResponse({"error": "question 参数不能为空"}, status=400)

        result = query_rag(question=question, k=k, history=history)
        return JsonResponse(result, status=200, json_dumps_params={"ensure_ascii": False})

    except json.JSONDecodeError:
        return JsonResponse({"error": "请求体必须是合法的 JSON"}, status=400)
    except Exception as e:
        return JsonResponse({"error": f"RAG 服务异常: {str(e)}"}, status=500)
    
@csrf_exempt
@require_POST
def rag_sync_view(request):
    try:
        result = sync_knowledge_base()
        json_dumps_params={"ensure_ascii": False}
        return JsonResponse(result, status=200)
    except Exception as e:
        return JsonResponse({"error": f"增量同步失败: {str(e)}"}, status=500)
# Create your views here.

try:
    chat_engine = ChatUtils("django_dr1_app/chat_config.toml")
except Exception as e:
    print(f"⚠️ 跳过旧版 chat_engine 初始化（缺少本地配置表）: {e}")
    chat_engine = None
sql_engine = SqlUtils()
vector_engines = {"admin":VectorDataHandle(db_name="admin",embedding_model="cloud_api",store_dir="./admin"),
                  "user":VectorDataHandle(db_name="user",embedding_model="cloud_api",store_dir="./user")}


class GenerateToken(PasswordResetTokenGenerator):
    def _make_hash_value(self,user,timestamp):
        return str(user.pk) + str(timestamp) + str(user.is_active)

generate_token = GenerateToken()

# Authentication Views
@api_view(['POST'])
@permission_classes([AllowAny])
def register_user(request):
    """Register a new user"""
    host_email = settings.EMAIL_HOST_USER
    data = request.data
    user_class = data["access"]
    username = data["email"]
    user_pwd = data["password"]
    regi_user = User.objects.create_user(username=username,email=username,password=user_pwd)

    #需要确认是否能直接在前后隔离的情况下给domin 传递过来
    domain = get_current_site(request).domain
    if user_class == "user":
        
        try:
            subject = "欢迎使用智能查询碳排放系统"
            message = render_to_string("authantication/regi_template.html",{
                "name":regi_user.username,
                "uid":urlsafe_base64_encode(force_bytes(regi_user.pk)),
                "domain":domain,
                "token":default_token_generator.make_token(regi_user)
            })
            send_mail(subject,message,host_email,[regi_user.email],fail_silently=False)
            regi_user.is_active = False
            regi_user.userprofile.user_group = user_class
            regi_user.save()
            return Response({
                "code": 200,
                "message": "成功注册，请到您的邮箱点击确认链接",
                "success": True,
                "data": {
                    "username": regi_user.username,
                    "email": regi_user.email,
                    "user_group": regi_user.userprofile.user_group
                }
            }, status=status.HTTP_201_CREATED)

        except Exception as e:
            regi_user.delete()
            return Response({
                "code": 500,
                "message": "注册失败，请稍后再试",
                "success": False,
                "errors": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    if user_class == "admin":
        try:
            legal_name = data["name"]
            phone_number = data["phone"]
            message = render_to_string("authantication/adm_template.html",{
                "legal_name":legal_name,
                "phone_number":phone_number,
                "email":regi_user.email,
                "domain":domain,
                "uid":urlsafe_base64_encode(force_bytes(regi_user.pk)),
                "token":default_token_generator.make_token(regi_user)
            })
            subject = f"请审查新管理元用户{legal_name}的注册"
            send_mail(subject,message,host_email,[host_email],fail_silently=False)
            regi_user.is_active = False
            regi_user.is_staff = True
            regi_user.save()
            regi_user.userprofile.user_group = user_class
            regi_user.userprofile.save()
            return Response({
                "code": 200,
                "message": "成功申请，请等待审核",
                "success": True,
                "data": {
                    "username": regi_user.username,
                    "email": regi_user.email,
                    "user_group": regi_user.userprofile.user_group
                }
            }, status=status.HTTP_201_CREATED)
        except Exception as e:
            regi_user.delete()
            return Response({
                "code": 500,
                "message": "申请失败，请稍后再试",
                "success": False,
                "errors": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(["POST"])
@permission_classes([AllowAny])
def verify_email(request):
    # try:
    data = request.data
    token_strings = data.get("token").split("&")
    uid = token_strings[0].replace("uid=","")
    token = token_strings[1].replace("token=","")
    uid = force_str(urlsafe_base64_decode(uid))
    regi_user = User.objects.get(pk=uid)
    # except Exception as e:
    #     return Response({
    #         "code": 400,
    #         "message": "验证失败，请重试",
    #         "success": False,
    #         "errors": str(e)
    #     }, status=status.HTTP_400_BAD_REQUEST)
    logger.info(f"token: {token}")
    logger.info(f"regi_user: {regi_user}")
    #logger.info(f"generate_token.check_token(regi_user,token): {generate_token.check_token(regi_user,token)}")

    if default_token_generator.check_token(regi_user,token):
        regi_user.is_active = True
        regi_user.save()
        return Response({
            "code": 200,
            "message": "验证成功",
            "success": True,
            "data": {
                "username": regi_user.username,
                "email": regi_user.email,
                "user_group": regi_user.userprofile.user_group
            }
        }, status=status.HTTP_200_OK)
    else:
        return Response({
            "code": 400,
            "message": "验证失败，请重试",
            "success": False,
            "errors": "验证失败，请重试"
        }, status=status.HTTP_400_BAD_REQUEST)




@api_view(['POST'])
@permission_classes([AllowAny])
def login_user(request):
    """Login user and create session"""
    serializer = UserLoginSerializer(data=request.data)
    if serializer.is_valid():
        user = serializer.validated_data['user']
        login(request, user)
        print(f"user_session_key: {request.session.session_key}")
        user_token,_ = Token.objects.get_or_create(user=user)
        return Response({
            "code": 200,
            "message": "Login successful",
            "data": {
                "username": user.username,
                "email": user.email,
                "user_group": user.userprofile.user_group,
                "user_id": user.id,
                "user_token": user_token.key
            }
        }, status=status.HTTP_200_OK)
    
    return Response({
        "code": 401,
        "message": "Login failed",
        "errors": serializer.errors
    }, status=status.HTTP_401_UNAUTHORIZED)


@api_view(['POST'])
@permission_classes([AllowAny])
def logout_user(request):
    """Logout user and destroy session"""
    
    if request.user:
        print(f"session_key: {request.session.session_key}")
        print(f"user: {request.user}")
        print(f"user_id: {request.user.id}")
        print(f"user_group: {request.user.userprofile.user_group}")
        print(f"user_email: {request.user.email}")
        print(f"user_username: {request.user.username}")
        print(f"user_is_authenticated: {request.user.is_authenticated}")
    return Response({
        "code": 200,
        "message": "Logout successful"
    }, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([AllowAny])
def check_auth_status(request):
    """Check if user is authenticated and return user info"""
    logger.info(f"session_key: {request.session.session_key}")
    #logger.info(f"user_token:{request.auth.key}")
    logger.info(f"headers:{request.headers.get('Authorization')}")

    if request.user.is_authenticated:
        return Response({
            "code": 200,
            "message": "User is authenticated",
            "data": {
                "username": request.user.username,
                "email": request.user.email,
                "user_group": request.user.userprofile.user_group,
                "user_id": request.user.id,
                "is_authenticated": True
            }
        }, status=status.HTTP_200_OK)
    else:
        return Response({
            "code": 401,
            "message": "User is not authenticated",
            "data": {}
        }, status=status.HTTP_401_UNAUTHORIZED)


# Helper function to get user group (guest or normal_user)
def get_user_group(request):
    """Get user group from request - returns 'guest' for anonymous users"""
    if request.user.is_authenticated:
        return request.user.userprofile.user_group
    return 'guest'


# Helper function to modify response based on user group
def modify_response_for_user_group(response_text, user_group):
    """
    Modify the response based on user group.
    Guest users get shorter responses, normal users get full responses.
    """
    if user_group == 'guest':
        # TODO: Implement your logic here to shorten the response
        # For example:
        # - Truncate to first 200 characters
        # - Remove detailed explanations
        # - Keep only key points
        # - Add a message encouraging registration for full access
        
        # Placeholder implementation - replace with your logic
        if len(response_text) > 200:
            response_text = response_text[:200] + "...\n\n[Register for full access to get complete responses]"
        
    return response_text


@api_view(['POST'])
@permission_classes([AllowAny])  # Allow both guest and authenticated users
def chat_func(request):
    question = request.data.get('question')
    rag_on = request.data.get('rag')
    sql_on = request.data.get('sql')
    user_type = request.data.get('user_type')
    user_id = request.data.get('user_id')

    logger.info(f"user's data:\nquestion:{question}\nrag_on:{rag_on}\nsql_on:{sql_on}")
    #esponse = chat_engine.get_chat_response(user_query=question,rag_on=rag_on,sql_on=sql_on)
    #return {"chat_response":StreamingHttpResponse(response),"extra":{}}

    # Get the chat response generator
    response_generator = chat_engine.get_chat_response(user_query=question, rag_on=rag_on, sql_on=sql_on)

    # def generate_combined_response():
    #     # If SQL is enabled, we need to send the form data first
    #     # if sql_on:
    #     #     # Get SQL form data - this should be implemented in your ChatUtils class
    #     #     sql_form_data = chat_engine.get_sql_form_data(question)
    #     #     # Send the SQL form data as a special message
    #     #     yield f"{uuid4().hex}\n\n"
        
    #     # Now stream the chat response
    #     for chunk in response_generator:
    #         if chunk:
    #             # Send the chat message chunks
    #             yield chunk

    # return StreamingHttpResponse(
    #     generate_combined_response(),
    #     content_type='text/event-stream'
    # )
    return Response({"code":200,"message":"success","data":response_generator}, status=status.HTTP_200_OK)

@api_view(['GET'])
@permission_classes([AllowAny])  # Allow both guest and authenticated users
def get_sql_form_data(request):

    #TODOs: need to add user content length limit here, for guest users only display 5 line maxium.
    # and for normal users display all result. 
    sql_uuid = request.GET.get('sql_uuid')
    sql_form_data = sql_engine.fetch_web_sql_form(sql_uuid)
    return Response({"code":200,"answer_type":"sql","message":"success","data":sql_form_data}, status=status.HTTP_200_OK)
        

@api_view(['POST'])
@permission_classes([AllowAny])
def lgoin_user(request):
    username = request.data.get('username')
    password = request.data.get('password')
    user = authenticate(username=username, password=password)
    if user is not None:
        login(request, user)
        return Response({"message": "Login successful"}, status=status.HTTP_200_OK)
    else:
        return Response({"message": "Invalid credentials"}, status=status.HTTP_401_UNAUTHORIZED)

def sanitize_filename(filename):
    # Remove any directory components
    filename = os.path.basename(filename)
    # Remove any non-alphanumeric characters except for ._- 
    filename = re.sub(r'[^a-zA-Z0-9._-]', '', filename)
    return filename

@api_view(['POST'])
@permission_classes([IsAdminUser])  # Only authenticated users can upload files
def rag_file_upload(request):
    try:
        # Get the uploaded file and metadata
        file = request.FILES.get('file')
        file_name = request.data.get('file_name')
        user_group = request.user.userprofile.user_group  # Use authenticated user's group
        
        if user_group not in vector_engines.keys():
            return Response({
                "code": 400,
                "message": "Invalid user group"
            }, status=status.HTTP_400_BAD_REQUEST)
        
        date_time = request.data.get('date_time', datetime.now().isoformat())

        if not file or not file_name:
            return Response({
                "code": 400,
                "message": "Missing required fields: file or file_name"
            }, status=status.HTTP_400_BAD_REQUEST)

        # Generate a unique ID for this upload
        upload_id = str(uuid.uuid4())
        
        # Sanitize the filename
        safe_filename = sanitize_filename(file_name)
        
        # Create a safe path using the upload ID and sanitized filename
        temp_filename = f"{upload_id}_{safe_filename}"
        temp_path = os.path.join('temp_uploads', temp_filename)

        # Save the file using Django's storage system
        path = default_storage.save(temp_path, ContentFile(file.read()))

        # Return immediate response
        response_data = {
            "code": 200,
            "message": "File upload started",
            "upload_id": upload_id,
            "user_group": user_group
        }

        # Process the file in the background using asyncio
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.create_task(process_uploaded_file(path, user_group, upload_id, safe_filename))
        loop.run_until_complete(asyncio.sleep(0))  # Allow the task to start
        loop.close()

        return Response(response_data, status=status.HTTP_200_OK)

    except Exception as e:
        return Response({
            "code": 500,
            "message": f"Error processing upload: {str(e)}"
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    


async def process_uploaded_file(file_path, user_group, upload_id, file_name):
    try:
        # Initialize vector database handler with user group as db name
        sql_engine.file_upload_tracker(file_name, upload_id)
        
        # Get the full path to the file
        full_file_path = os.path.join(settings.MEDIA_ROOT, file_path)
        
        vector_handler = vector_engines[user_group]

        # Add the document to the vector database with full path
        vector_handler.add_new_doc(upload_id, full_file_path)

        # Clean up the temporary file
        if os.path.exists(full_file_path):
            os.remove(full_file_path)
        sql_engine.file_upload_tracker_update(upload_id, "success")

    except Exception as e:
        # Log the error and handle cleanup
        print(f"Error processing file {file_path}: {str(e)}")
        full_file_path = os.path.join(settings.MEDIA_ROOT, file_path)
        if os.path.exists(full_file_path):
            os.remove(full_file_path)

  
async def process_news_background_task(filtered_news):
    chrome_options = Options()
    chrome_options.add_argument('--headless')  # Run in headless mode
    chrome_options.add_argument('--no-sandbox')
    chrome_options.add_argument('--disable-dev-shm-usage')
    logger.info("start to process news")
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=chrome_options)
    processed_news = []
    news_for_stack = []  # News items to be stored in news_stack table
        
    try:
        for news_item in filtered_news['data']:
            logger.info(f"start to process news: {news_item['original_url']}")
            try:
                # Get the article content
                driver.get(news_item['original_url'])
                  # Wait for page to load
                logger.info(f"page loaded: {news_item['original_url']}")
                # Get page source and parse with BeautifulSoup
                page_source = driver.page_source
                # soup = BeautifulSoup(page_source, 'html.parser')
                
                # # Remove script and style elements
                # for script in soup(["script", "style"]):
                #     script.decompose()
                # logger.info(f"script removed: {news_item['original_url']}")
                # # Get text content
                # text_content = soup.get_text()
                # # Clean up text
                # lines = (line.strip() for line in text_content.splitlines())
                # chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
                # text_content = ' '.join(chunk for chunk in chunks if chunk)
                title, text_content = MainContent().extract(news_item['original_url'],page_source)
                logger.info(f"text content: {text_content}")
                # 5. Summarize the news
                logger.info(f"start to summarize news: {news_item['original_url']}")
                time.sleep(10)
                summary = chat_engine.summarize_news(text_content,news_title=news_item['name'])
                logger.info(f"summary: {summary}")
        
                news_meta = {
                    "title": news_item['name'],
                    "author": news_item['author'],
                    "publish_time": news_item['publish_time'],
                    "tags":[],
                    "summary": summary,
                    "source_url": news_item['original_url']
                }
                
                # Add to processed news list
                processed_news.append(news_meta)
                
                
                # Prepare news item for news_stack table


            except Exception as e:
                logger.error(f"Error processing news item: {str(e)}")
                continue
    finally:
        driver.quit()
    logger.info("start to cluster news")
    if len(processed_news)>0:
        clustered_news = vector_engines["user"].clustering_dbscan(processed_news)
    else:
        clustered_news = []
    logger.info(f"clustered news: {clustered_news}")
    for labels in clustered_news:
        try:
            label_news_content = ""
            label_news_titles = ""
            source_list = ""
            if labels == -1:
                for news in clustered_news[labels]:

                    label_summary = news["summary"]
                    news_stack_item = {
                        "title": news["title"],
                        "content": news["summary"],
                        "summary": news["summary"],
                        "tags":news["tags"],
                        "source": news["source_url"],
                        "upload_time": datetime.now().isoformat()
                    }
                    news_for_stack.append(news_stack_item)
            else:
                for news in clustered_news[labels]:
                    label_news_content += news["summary"] + "\n"
                    label_news_titles += news["title"] + "\n"
                    source_list+=news["source_url"] + ","
                label_summary = chat_engine.summarize_news(label_news_content,news_title=label_news_titles)
                label_title = chat_engine.summarize_news(label_news_content,title_mode=True)
                news_stack_item = {
                    "title": label_title,
                    "content": label_news_content,
                    "summary": label_summary,
                    "source": source_list,
                    "upload_time": datetime.now().isoformat()
                }

                news_for_stack.append(news_stack_item)
        except Exception as e:
            logger.error(f"Error processing news item: {str(e)}")
            continue
    # adding the news to vector_db for RAG QA



    
    # Store news items in news_stack table
    if news_for_stack:
        for news_item in news_for_stack:
            file_uuid = uuid4().hex
            date_time = datetime.now().isoformat()
            sql_engine.file_upload_tracker(f"news_processing_{date_time}",file_uuid)
            logger.info("attempting to add news to vector db")
            vector_engines["user"].add_new_doc_from_text(news_item["summary"], news_item, file_uuid)
            logger.info("news added to vector db")
            #sql_engine.file_upload_tracker_update_chroma_id_mapping(file_uuid, news_stack_item["title"])
            logger.info("chroma id mapping updated")
            sql_engine.file_upload_tracker_update(file_uuid, "news_success")


        try:
            success = sql_engine.create_news_stack(news_for_stack)
            if success:
                logger.info(f"Successfully stored {len(news_for_stack)} news items in news_stack table")
            else:
                logger.error("Failed to store news items in news_stack table")
        except Exception as e:
            logger.error(f"Error storing news in stack: {str(e)}")

@api_view(['GET'])
def check_file_status(request):
    # try:
        file_uuid = request.data.get('file_uuid')
        if not file_uuid:
            return Response({
                "code": 400,
                "message": "file_uuid is required"
            }, status=status.HTTP_400_BAD_REQUEST)

        # Get the file status from the database
        file_status = sql_engine.file_upload_tracker_check(file_uuid)
        
        # Get additional file information if needed
        chroma_ids = sql_engine.file_upload_tracker_fetch_chroma_id_mapping(file_uuid)

        response_data = {
            "code": 200,
            "message": "Success",
            "data": {
                "status": file_status,
                "file_uuid": file_uuid,
                "chroma_ids": chroma_ids
            }
        }
        
        return Response(response_data, status=status.HTTP_200_OK)

    # except Exception as e:
    #     return Response({
    #         "code": 500,
    #         "message": f"Error checking file status: {str(e)}"
    #     }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([AllowAny])
def process_news(request):
   
    try:
        # 1. Get the input JSON
        input_data = request.data
        if not input_data or 'data' not in input_data:
            return Response({
                "code": 400,
                "message": "news_list is required"
            }, status=status.HTTP_400_BAD_REQUEST)

        # 2. Filter news using chat_utils


        # extra: clustering news
        
        # 3. Set up Selenium for web scraping

        processed_news = []
        # conveted to async process to save time on wait.

        # Start background processing
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.create_task(process_news_background_task(input_data))
        loop.run_until_complete(asyncio.sleep(0))  # Allow the task to start
        loop.close()

        return Response({
            "code": 200,
            "message": "News processing started in background",
            "data": []
        }, status=status.HTTP_200_OK)

    except Exception as e:
        logger.error(f"Error in process_news: {str(e)}")
        return Response({
            "code": 500,
            "message": f"Error processing news: {str(e)}"
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAdminUser])
def get_admin_news_stack(request):
    """
    Get news entries from news_stack table
    Request: {"index": 5} - returns 5-10 entries starting from index 5
    Response: {"code": 200, "message": "success", "data": [news_entries]}
    """

    logger.info(f"headers:{request.headers.get('Authorization')}")
    logger.info("sendding news to frontend")
    try:
        page_size = request.data.get('pagesize', 10)
        page_number = request.data.get('pagenumber', 1)
        search_keyword = request.data.get('search', None)
        # user_group = request.user.userprofile.user_group
        # print(user_group)
        # Get news entries from database
        news_entries,total = sql_engine.get_news_stack_admin(page_size, page_number, search_keyword)
        
        return Response({
            "code": 200,
            "message": "News entries retrieved successfully",
            "data": news_entries,
            "total": total
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.error(f"Error fetching news stack: {str(e)}")
        return Response({
            "code": 500,
            "message": f"Error fetching news entries: {str(e)}"
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)



@api_view(['POST'])
@permission_classes([IsAdminUser])
def check_user_cache_update(request):
    """
    Get the total number of news entries in the news_stack table
    Request: {"page_size": 10, "page_number": 1}
    Response: {"code": 200, "message": "success", "data": {"total": 100}}
    """
    user_id = request.data.get('user_id', None)
    if not user_id:
        return Response({
            "code": 400,
            "message": "user_id is required"
        }, status=status.HTTP_400_BAD_REQUEST)
    user = User.objects.get(id=user_id)
    if not user:
        return Response({
            "code": 400,
            "message": "user not found",
            "data":[]
        }, status=status.HTTP_400_BAD_REQUEST)
    operation_data = sql_engine.get_operations(user_id)
    if not operation_data:
        return Response({
            "code": 200,
            "message": "No operations found",
            "data":[]
        }, status=status.HTTP_200_OK)
    return Response({
        "code": 200,
        "message": "Operations found",
        "data": operation_data
    }, status=status.HTTP_200_OK)


@api_view(['POST'])
@permission_classes([IsAdminUser])
def save_user_cache_update(request):
    """
    Update the user cache
    Request: {"user_id": "123", "operation": "read"}
    Response: {"code": 200, "message": "success"}
    """
    user_id = request.data.get('user_id', None)
    news_id = request.data.get('news_id', None)
    operation = request.data.get('operation', None)
    summary = request.data.get('summary', None)
    if not user_id or not news_id or not operation or not summary:
        return Response({
            "code": 400,
            "message": "user_id, news_id and operation are required"
        }, status=status.HTTP_400_BAD_REQUEST)
    success = sql_engine.create_operations(user_id, news_id, operation,summary)
    if success:
        return Response({
            "code": 200,
            "message": "success",
            "data": success
        }, status=status.HTTP_200_OK)
    else:
        return Response({
            "code": 500,
            "message": "failed to save user cache update",
            "data":[]
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(["POST"])
@permission_classes([IsAdminUser])
def public_news_changes(request):
    news_item = request.data
    user_id = news_item["user_id"]
    if not user_id:
        return Response({
            "code": 400,
            "message": "user_id is required"
        }, status=status.HTTP_400_BAD_REQUEST)
    else:
        success = sql_engine.publish_news_single(news_item)
        
    if success:
        return Response({
            "code": 200,
            "message": "success",
            "data": success
        }, status=status.HTTP_200_OK)
    else:
        return Response({
            "code": 500,
            "message": "failed to save user cache update",
            "data":[]
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)




@api_view(['POST'])
@permission_classes([AllowAny])
def get_news_stack(request):
    """
    Get news entries from news_stack table
    Request: {"index": 5} - returns 5-10 entries starting from index 5
    Response: {"code": 200, "message": "success", "data": [news_entries]}
    """

    logger.info(f"headers:{request.headers.get('Authorization')}")
    logger.info("sendding news to frontend")
    try:
        start_index = request.data.get('index', 0)
        # user_group = request.user.userprofile.user_group
        # print(user_group)
        count = request.data.get('count', 5)  # Default to 5 entries
        if not request.user.is_authenticated:
            if start_index + count > 50:
                return Response({
                    "code": 200,
                    "message": "User is not authenticated, max_count is 50"
                }, status=status.HTTP_200_OK)
        # Validate input
        if not isinstance(start_index, int) or start_index < 0:
            return Response({
                "code": 400,
                "message": "Invalid index value. Must be a non-negative integer."
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if not isinstance(count, int) or count <= 0 or count > 20:
            return Response({
                "code": 400,
                "message": "Invalid count value. Must be between 1 and 20."
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Get news entries from database
        news_entries = sql_engine.get_news_stack_entries(start_index, count)
        
        return Response({
            "code": 200,
            "message": "News entries retrieved successfully",
            "data": news_entries
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.error(f"Error fetching news stack: {str(e)}")
        return Response({
            "code": 500,
            "message": f"Error fetching news entries: {str(e)}"
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([AllowAny])
def add_news_to_stack(request):
    """
    Add news items to the news_stack table
    Request: {"news_list": [{"title": "...", "content": "...", "source": "..."}]}
    """
    try:
        news_list = request.data.get('news_list', [])
        
        if not news_list or not isinstance(news_list, list):
            return Response({
                "code": 400,
                "message": "news_list is required and must be a list"
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Validate each news item
        for news_item in news_list:
            if not isinstance(news_item, dict):
                return Response({
                    "code": 400,
                    "message": "Each news item must be a dictionary"
                }, status=status.HTTP_400_BAD_REQUEST)
            
            if 'title' not in news_item or 'content' not in news_item or 'source' not in news_item:
                return Response({
                    "code": 400,
                    "message": "Each news item must have title, content, and source fields"
                }, status=status.HTTP_400_BAD_REQUEST)
        
        # Add news to database
        success = sql_engine.create_news_stack(news_list)
        
        if success:
            return Response({
                "code": 200,
                "message": f"Successfully added {len(news_list)} news items to stack",
                "data": {"added_count": len(news_list)}
            }, status=status.HTTP_200_OK)
        else:
            return Response({
                "code": 500,
                "message": "Failed to add news items to stack"
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            
    except Exception as e:
        logger.error(f"Error adding news to stack: {str(e)}")
        return Response({
            "code": 500,
            "message": f"Error adding news to stack: {str(e)}"
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['GET'])
@permission_classes([AllowAny])
def health_check(request):
    """
    Comprehensive health check endpoint that tests actual system functionality
    Returns detailed status of all critical components
    """
    health_status = {
        "status": "healthy",
        "service": "django-dr1-backend",
        "timestamp": datetime.now().isoformat(),
        "checks": {}
    }
    
    # Check 1: Database connectivity
    try:
        # Test database connection by executing a simple query
        with sql_engine.engine.connect() as conn:
            result = conn.execute(text("SELECT 1"))
            result.fetchone()
        
        health_status["checks"]["database_connectivity"] = {
            "status": "passed",
            "message": "Database connection successful"
        }
    except Exception as e:
        health_status["status"] = "unhealthy"
        health_status["checks"]["database_connectivity"] = {
            "status": "failed",
            "error": f"Database connection failed: {str(e)}"
        }
        return Response(health_status, status=status.HTTP_503_SERVICE_UNAVAILABLE)
    
    # Check 2: Chat engine functionality
    try:
        # Test chat engine with a simple query
        test_response = list(chat_engine.get_chat_response(
            user_query="Hello", 
            user_id="health_check", 
            rag_on=False, 
            sql_on=False,
            user_group="guest"
        ))
        
        if test_response:
            health_status["checks"]["chat_engine"] = {
                "status": "passed",
                "message": "Chat engine responding correctly"
            }
        else:
            health_status["status"] = "unhealthy"
            health_status["checks"]["chat_engine"] = {
                "status": "failed",
                "error": "Chat engine returned empty response"
            }
            return Response(health_status, status=status.HTTP_503_SERVICE_UNAVAILABLE)
            
    except Exception as e:
        health_status["status"] = "unhealthy"
        health_status["checks"]["chat_engine"] = {
            "status": "failed",
            "error": f"Chat engine test failed: {str(e)}"
        }
        return Response(health_status, status=status.HTTP_503_SERVICE_UNAVAILABLE)
    
    # Check 3: Vector database engines
    try:
        for engine_name, vector_engine in vector_engines.items():
            # Test if vector engine is properly initialized
            if hasattr(vector_engine, 'db_name') and vector_engine.db_name:
                health_status["checks"][f"vector_engine_{engine_name}"] = {
                    "status": "passed",
                    "message": f"Vector engine {engine_name} initialized"
                }
            else:
                health_status["checks"][f"vector_engine_{engine_name}"] = {
                    "status": "warning",
                    "message": f"Vector engine {engine_name} may not be fully initialized"
                }
    except Exception as e:
        health_status["checks"]["vector_engines"] = {
            "status": "failed",
            "error": f"Vector engines check failed: {str(e)}"
        }
    
    # Check 4: File system access
    try:
        # Test if media directory is writable
        media_dir = settings.MEDIA_ROOT
        test_file_path = os.path.join(media_dir, "health_check_test.txt")
        
        # Try to write a test file
        with open(test_file_path, 'w') as f:
            f.write("health check test")
        
        # Clean up
        os.remove(test_file_path)
        
        health_status["checks"]["file_system"] = {
            "status": "passed",
            "message": "File system is writable"
        }
    except Exception as e:
        health_status["checks"]["file_system"] = {
            "status": "failed",
            "error": f"File system check failed: {str(e)}"
        }
    
    # Check 5: Memory usage (optional)
    try:
        memory_info = psutil.virtual_memory()
        health_status["checks"]["memory_usage"] = {
            "status": "passed",
            "message": "Memory usage normal",
            "memory_percent": memory_info.percent,
            "available_mb": round(memory_info.available / 1024 / 1024, 2)
        }
        
        # Warn if memory usage is high
        if memory_info.percent > 90:
            health_status["checks"]["memory_usage"]["status"] = "warning"
            health_status["checks"]["memory_usage"]["message"] = "High memory usage detected"
            
    except ImportError:
        health_status["checks"]["memory_usage"] = {
            "status": "skipped",
            "message": "psutil not available for memory monitoring"
        }
    except Exception as e:
        health_status["checks"]["memory_usage"] = {
            "status": "failed",
            "error": f"Memory check failed: {str(e)}"
        }
    
    # Check 6: Django settings
    try:
        health_status["checks"]["django_settings"] = {
            "status": "passed",
            "message": "Django settings loaded correctly",
            "debug_mode": settings.DEBUG,
            "database_engine": settings.DATABASES['default']['ENGINE']
        }
    except Exception as e:
        health_status["checks"]["django_settings"] = {
            "status": "failed",
            "error": f"Django settings check failed: {str(e)}"
        }
    
    # Check 7: Authentication system
    try:
        # Test if User model is accessible
        user_count = User.objects.count()
        health_status["checks"]["authentication_system"] = {
            "status": "passed",
            "message": "Authentication system working",
            "total_users": user_count
        }
    except Exception as e:
        health_status["checks"]["authentication_system"] = {
            "status": "failed",
            "error": f"Authentication system check failed: {str(e)}"
        }
    
    # Determine overall status
    failed_checks = [check for check in health_status["checks"].values() 
                    if check.get("status") == "failed"]
    
    if failed_checks:
        health_status["status"] = "unhealthy"
        return Response(health_status, status=status.HTTP_503_SERVICE_UNAVAILABLE)
    
    return Response(health_status, status=status.HTTP_200_OK)







@api_view(['POST'])
@permission_classes([AllowAny])
def get_sql_data_bak(request):
    """
    Get SQL data from the database
    Request: {"sql_table_name": "...", "sql_conditions": "..."}
    sql_conditionss is a array with json as elements: [{"column_name": "value",condtion:"="},{"column_name": "value",condtion:"="}...]
    sql_table_name: the table name to fetch data from
    """
    
    sql_task = request.data.get("sql_task")
    if sql_task not in ["fetch_sql_data","fetch_table_info","fetch_table_names"]:
        return Response({
            "code": 400,
            "message": "Invalid sql task"
        }, status=status.HTTP_400_BAD_REQUEST)
    
    if sql_task == "fetch_sql_data":
        sql_table_name = request.data.get("sql_table_name")
        sql_conditions = request.data.get("sql_conditions")
        sql_data = sql_engine.fetch_sql_data(sql_table_name,sql_conditions)
        if not request.user.is_authenticated:
            if len(sql_data) > 5:
                sql_data = sql_data[:5]
            else:
                sql_data = sql_data[:len(sql_data)//2]
    elif sql_task == "fetch_table_info":
        #sql_table_name = request.data.get("sql_table_name")
        sql_table_name_list = sql_engine.fetch_table_names()
        sql_data = []
        for table_name in sql_table_name_list:
            temp_info = sql_engine.fetch_table_info(table_name)
            sql_data.append({"table_name":table_name,"table_info":temp_info})
    elif sql_task == "fetch_table_names":
        sql_data = sql_engine.fetch_table_names()
    return Response({
        "code": 200,
        "message": "SQL data retrieved successfully",
        "data": sql_data
    }, status=status.HTTP_200_OK)

@api_view(['POST'])
@permission_classes([AllowAny])
def get_sql_data(request):
    f"""
    new version of get_sql_data which does the following :
    1. when data is feachted return table info and table entires at the same time.
    2. the data should be returned in pages, frontend will send page number and page size.
    3. should return total number of entries for the table.
    4. support search keyword but with the same functionality.
    """
    
    sql_task = request.data.get("sql_task")
    if sql_task not in ["fetch_sql_data","fetch_table_info","fetch_table_names"]:
        return Response({
            "code": 400,
            "message": "Invalid sql task"
        }, status=status.HTTP_400_BAD_REQUEST)
    
    if sql_task == "fetch_sql_data":
        sql_table_name = request.data.get("sql_table_name")
        sql_conditions = request.data.get("sql_conditions")
        sql_pagination = request.data.get("pagination")
        page_number = sql_pagination.get("page")
        page_size = sql_pagination.get("pageSize")

        sql_data = sql_engine.fetch_sql_data(sql_table_name,sql_conditions,page_number,page_size)
        if not request.user.is_authenticated:
            if len(sql_data) > page_size:
                sql_data = sql_data[:page_size]
            else:
                sql_data = sql_data[:len(sql_data)//2]

        #sql_table_name = request.data.get("sql_table_name")
        total_records = sql_engine.fetch_total_records(sql_table_name)

        table_structure= sql_engine.fetch_table_info(sql_table_name)
    elif sql_task == "fetch_table_names":
        sql_data = sql_engine.fetch_table_names()
    return Response({
        "code": 200,
        "table_structure": table_structure,
        "total_records": total_records,
        "message": "SQL data retrieved successfully",
        "data": sql_data
    }, status=status.HTTP_200_OK)


@api_view(['POST'])
@permission_classes([AllowAny])
def update_news_summary(request):
    news_id = request.data.get('news_id')
    print(type(news_id))
    print(news_id)
    news_summary = request.data.get('summary')
    success = sql_engine.update_news_stack_item(news_id, news_summary)
    chroma_engine = vector_engines["user"]
    chroma_engine.delete_doc(news_id)
    chroma_engine.add_new_doc_from_text(news_summary, news_id)
    return Response({
        "code": 200,
        "message": "News item updated successfully",
        "data": success
    }, status=status.HTTP_200_OK)

@api_view(["GET"])
@permission_classes([AllowAny])
def get_finance_graph_data(request):
    fin_stat = sql_engine.fetch_finance_stat()
    return Response(fin_stat, status=status.HTTP_200_OK)



@api_view(['GET'])
@permission_classes([AllowAny])
def dataengine(request):
    """
    Get the user cache update
    Request: {"user_id": "123"}
    Response: {"code": 200, "message": "success", "data": {"total": 100}}
    """
    filter_column = sql_engine.fetch_stat_filters()
    data_column = sql_engine.fetch_stat_cols()
    return Response({
        "code": 200,
        "message": "success",
        "data": { "filterColumns": filter_column, "dataColumns": data_column, "detailColumns": [] } 
    }, status=status.HTTP_200_OK)

@api_view(['GET',"POST"])
@permission_classes([AllowAny])
def get_project_graph_data(request):

    graph_data = sql_engine.fetch_project_stat()
    graph_data["code"] = 200
    graph_data["message"] = "success"

    return Response(graph_data, status=status.HTTP_200_OK)


@api_view(['GET',"POST"])
@permission_classes([AllowAny])
def add_news_entry(request):
    sync_date = request.data.get("sync_date")
    if not sync_date:
        i = 1

        while True:

            address = f"http://62.234.14.182/api/articles?page={i}&limit=50&min_score=8"
            headers = {}
            payload = {}
            res = requests.request("GET", address, headers=headers, data=payload)
            news_json = res.json()
            i+=1
            if news_json["items"]:
                news_list += news_json["items"]
            else:
                break
    else:
        return Response({
            "code": 400,
            "message": "sync_date is not supported at the moment"
        }, status=status.HTTP_400_BAD_REQUEST)
    # with open("sync_news_item.json","r",encoding="utf-8") as f:
    #     news_list = json.load(f)
    # news_list = news_list["items"]
    
    logger.info("got news list from api")
    logger.info(f"total news items: {len(news_list)}")
    for i in news_list:
        is_duplicate = sql_engine.check_id_duplicate(i["id"])
        if is_duplicate:
            continue
        news_tags = chat_engine.get_news_tags(i["summary"])
        modified= {
            "news_id": i["id"],
            "summary": i["summary"],
            "content": i["summary"],
            "title": i["title"],
            "author": i["source"],
            "publish_time": i["pub_date"],
            "source_url": i["url"],
            "tags":news_tags
        }
        meta = {
            "news_id": i["id"],
            "summary": i["summary"],
            "content": i["summary"],
            "title": i["title"],
            "author": i["source"],
            "publish_time": i["pub_date"],
            "source_url": i["url"],
        }
        file_uuid = modified["news_id"]
        vector_engines["user"].add_new_doc_from_text(modified["summary"], meta, file_uuid)
        sql_engine.add_news_entry(modified)
        logger.info(f"added news {i['title']} to database")
    return Response({
        "code": 200,
        "message": "success",
        "data": "news items added to database"
    }, status=status.HTTP_200_OK)

@csrf_exempt
@require_POST
def rag_sync_notion_view(request):
    try:
        result = sync_notion_pages(max_pages=20)
        return JsonResponse(result, status=200, json_dumps_params={"ensure_ascii": False})
    except Exception as e:
        return JsonResponse({"error": f"Notion 同步异常: {str(e)}"}, status=500)