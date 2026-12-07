from openai import OpenAI
from django_dr1_app.db_action.vector_db_engine import VectorDataHandle
from django_dr1_app.db_action.alchemy_engine import SqlUtils
from django_dr1_app.memory_manager import UserMemoryManager
from loguru import logger
import toml
import json
import os
import pandas as pd
import uuid
import re
import json
import os
from django.conf import settings
from langchain_openai import ChatOpenAI

def get_llm_client(provider="deepseek"):
    """
    根据前端传来的 provider 动态获取大模型实例。
    可选值: 'local_vllm', 'deepseek', 'kimi'
    """
    # 读取你刚才修改的 cloud_api_config.json
    config_path = os.path.join(settings.BASE_DIR, 'django_dr1_app', 'cloud_api_config.json')
    with open(config_path, "r", encoding="utf-8") as f:
        configs = json.load(f)
        
    # 获取对应模型的配置，如果传入未知的 provider，默认使用 deepseek
    config = configs.get(provider, configs.get("deepseek"))
    
    # 统一使用 ChatOpenAI 类，通过替换 base_url 兼容所有模型
    llm = ChatOpenAI(
        model_name=config["model_name"],
        openai_api_key=config["api_key"],
        openai_api_base=config["base_url"],
        streaming=True,  # 确保流式输出开启
        temperature=0.7
    )
    return llm

class ChatUtils:

    def __init__(self,config_file_path):
        self.configs = self.load_config(config_file_path)
        self.engine_group = {"admin":VectorDataHandle(db_name="admin",embedding_model="cloud_api",store_dir="./admin"),
                  "user":VectorDataHandle(db_name="user",embedding_model="cloud_api",store_dir="./user")}
        # self.engine = VectorDataHandle(db_name=self.configs["db_name"],
        #                                embedding_model=self.configs["rag_model_path"],
        #                                store_dir="./")
        self.client = OpenAI(api_key=self.configs["api_key"],
                             base_url=self.configs["chat_api_url"])
        # 接入支持多模型的 LangChain 客户端（暂时先写死 deepseek 用于测试）
        self.llm = get_llm_client(provider="deepseek")
        self.sql_prompt_mapper = self.configs["sql_chat_mapping"]
        self.sql_engine = SqlUtils()
        self.table_col_info_dict = self.static_column_info()

        self.memory_manager = UserMemoryManager()
        self.long_term_memory = self.memory_manager.long_term_memory
        self.short_term_memory = self.memory_manager.short_term_memory
        
        if os.path.exists("sql_table_sum.txt"):
            with open("sql_table_sum.txt","r",encoding="utf8") as sum_file:
                self.sql_grand_summery = sum_file.read()
        else:
            self.sql_grand_summery = self.sum_tables()

    @staticmethod
    def load_config(config_file_path):
        if config_file_path.endswith(".toml"):
            conf = toml.load(config_file_path)
        else:
            with open(config_file_path,"r",encoding="utf8") as j_file:
                conf = json.load(j_file)
        return conf

    # def update_memory(self,new_entry):
    #     self.memory += new_entry


    def static_column_info(self):
        # 获取当前 chat_utils.py 所在的文件夹路径
        current_dir = os.path.dirname(os.path.abspath(__file__))
        file_path = os.path.join(current_dir, "table_col_info.xlsx")
        table_col_info = pd.read_excel(file_path)
        table_col_info = table_col_info.to_dict(orient="records")
        table_col_info_dict = {}
        for rows in table_col_info:
            table_name = rows["目标表"]
            col_name = rows["目标字段"]
            col_desc = rows["备注"]
            if table_name not in table_col_info_dict:
                table_col_info_dict[table_name] = {}
            table_col_info_dict[table_name][col_name] = col_desc
        return table_col_info_dict



    def determine_query_type(self, user_query, max_retries=3):
        """
        Determine if the query needs RAG and/or SQL based on content analysis
        Returns: tuple (needs_rag, needs_sql)
        """
        system_prompt = "你是一个分析问题类型的助手。你需要判断这个问题是否需要：1. 查询文档(RAG) 2. 查询数据库(SQL)。回答格式必须是一个JSON字符串，包含两个布尔值：{\"needs_rag\": true/false, \"needs_sql\": true/false}"
        user_prompt = f"问题：{user_query}"
        
        retry_count = 0
        last_response = None
        last_error = None
        
        while retry_count < max_retries:
            messages = [
                {"role": "system", "content": system_prompt}
            ]
            
            # If this is a retry, add context about the previous failure
            if last_response and last_error:
                error_context = (
                    f"你之前的回答是: {last_response}\n"
                    f"这个回答导致了以下错误: {last_error}\n"
                    "请直接提供一个正确格式的JSON字符串，不要加任何额外的文字。"
                )
                messages.append({"role": "user", "content": error_context})
            
            messages.append({"role": "user", "content": user_prompt})
            
            try:
                response = self.client.chat.completions.create(
                    model=self.configs["api_model_choice"],
                    messages=messages,
                    temperature=0.1,
                    max_tokens=1024,
                    stream=False
                ).choices[0].message.content
                response = self.remove_think_process(response)
                logger.info(f"llm_query_type_response: {response}")
                # Try to clean up common formatting issues
                response = response.strip()
                # Remove any leading text before the actual JSON
                if "{" in response:
                    response = response[response.find("{"):]
                # Remove any trailing text after the JSON
                if "}" in response:
                    response = response[:response.rfind("}") + 1]
                
                result = json.loads(response)
                
                # Validate the expected keys exist
                if "needs_rag" not in result or "needs_sql" not in result:
                    raise ValueError("Missing required keys in JSON response")
                
                return result["needs_rag"], result["needs_sql"]
                
            except Exception as e:
                last_response = response
                last_error = str(e)
                logger.error(f"Attempt {retry_count + 1} failed: {str(e)}")
                retry_count += 1
        
        logger.error(f"Failed to determine query type after {max_retries} attempts")
        return False, False

    def get_chat_response(self,user_query: str,user_id="test_user_mock_id", rag_on=False, sql_on=False,user_group="user"):
        # Get user's memory
        #logger.info(f"short_term_memory: {self.short_term_memory}")
        if user_id in self.short_term_memory:   
            messages = self.short_term_memory[user_id]
        else:
            messages = []
        if user_id not in self.long_term_memory:
            self.long_term_memory[user_id] = ""
        sql_uuid = ""
        news_list = []
        
        # Add system message if not present
        if not messages or messages[0]["role"] != "system":
            messages.insert(0, {"role": "system", "content": "你是一个问答AI助手，逻辑清晰的回答问题,以下是一些用户的重要信息："+self.long_term_memory[user_id]})
        
        # Determine query type
        #should_use_rag, should_use_sql = self.determine_query_type(user_query)
        #should_use_rag = should_use_rag and rag_on
        #should_use_sql = should_use_sql and sql_on
        #changed this part cuz right now we are using frontend to control the rag and sql, so we can skip the llm check
        should_use_rag = rag_on
        should_use_sql = sql_on
        logger.info(f"should_use_rag: {should_use_rag}, should_use_sql: {should_use_sql}")
        user_message = ""
        if should_use_rag or should_use_sql:
            user_message += self.configs["re-phrase"]["system_prompt"]
            
        if should_use_rag:
            news_content,news_list = self.get_rag_result(user_query,user_group)
            doc_content = "这里是从文件中查到的信息:\n" + news_content
            user_message += doc_content

        if should_use_sql:
            logger.info("running sql check....")
            selected_tables = self.sql_table_name_chat(user_query)
            if selected_tables:
                logger.info(f"Selected tables: {selected_tables}")

                #queries = self.sql_query_chat(user_query, selected_tables)
                #queries = self.sql_query_chat_with_cols(user_query, selected_tables)

                
                all_results = []
                #for table_name, condition in queries:
                web_sql_form_data = []
                # for query in queries:
                try_count = 0
                success = False
                query_res = ""
                while not success and try_count < 3:
                    try:
                        #query_res = self.sql_engine.select_runner(table_name, "*", condition)
                        #query_res, query_res_list = self.sql_engine.select_runner(table_name, column_names, condition)
                        if try_count == 0:
                            queries = self.sql_query_chat_json_output(user_query, selected_tables)
                        else:
                            queries = self.sql_query_chat_json_output(user_query+f"\n你之前执行的query是{queries},出现错误:\n"+error_message, selected_tables)
                        logger.info(f"Generated queries: {queries}")
                        logger.info(f"executing query:{queries} with orm json runner")
                        query_res ,col_info= self.sql_engine.orm_json_select_runner(queries)
                        logger.info(f"query_res: {query_res}")
                        #logger.info(f"col_info: {col_info}")
                        formated_col_info = {}
                        for col in col_info:
                            formated_col_info[col["name"]] = col["type"]
                        query_res_list = [{"table_name":queries["table_name"],"content":query_res,"cols_type":formated_col_info}]
                        #logger.info(f"query_res_list: {query_res_list}")
                        
                        web_sql_form_data.append(query_res_list)

                        success = True
                    except Exception as e:
                        logger.error(f"Query execution failed: {str(e)}")
                        error_message = str(e)
                        try_count += 1
                if success:
                    res_table_name = ",".join(selected_tables)
                    all_results.append((res_table_name, query_res))
                #logger.info("all_results: "+str(all_results))
                if all_results:
                    sql_content = "这里是从sql数据库中查到的信息:\n"
                    sql_uuid = uuid.uuid4()
                    #logger.info("generated sql_uuid: "+str(sql_uuid))
                    #logger.info("sql_uuid: "+str(web_sql_form_data))
                    self.sql_engine.create_sql_result(sql_uuid, web_sql_form_data)
                    for table_name, result in all_results:
                        sql_content += f"\n{table_name}表的查询结果:\n{str(result)}\n"
                    user_message += sql_content

        user_message += f"提问:{user_query}"
        
        # Add user message to memory
        try:
            self.memory_manager.add_message(user_id, "user", user_message)
            self.short_term_memory[user_id].append({"role": "user", "content": user_message})
        except:
            logger.error(f"Error adding message to memory: {str(e)}")
        
        # Get updated memory
        messages = self.short_term_memory[user_id]
        
        # Generate response
        logger.info(f"____________________________________________________________")
        logger.info(f"messages: {messages}")
        logger.info(f"api_model_choice: {self.configs['api_model_choice']}")
        logger.info(f"____________________________________________________________")
        response = self.client.chat.completions.create(
            model=self.configs["api_model_choice"],
            messages=messages,
            temperature=0.7,
            max_tokens=1024,
            stream=False
        )
        response = self.remove_think_process(response.choices[0].message.content)
            # Collect and yield response
        ai_message = ""
        logger.info(f"final_response: {response}")
        #logger.info("yeilding sql_uuid: "+str(sql_uuid))

        # under the current design, there should be no chance that both sql and news being yeilded at the same time.
        # but just incase in the future we need to, then we should be more careful on this part, maybe add unique identifier to 
        # distinguish them, maybe should distinguish them anyways in the future, for broader use case.
        if sql_uuid and should_use_sql:
            response = {"reference_list":query_res_list[0],"agent_message":response}
            logger.info(f"returning:{response}")
        elif news_list and should_use_rag:
            logger.info(f"news_list_item_count: {len(news_list)}")
            response = {"reference_list":news_list,"agent_message":response}
            logger.info(f"returning:{response}")
        else:
            response = {"reference_list":[],"agent_message":response}
            logger.info(f"returning:{response}")


        
        # Add assistant response to memory
        self.memory_manager.add_message(user_id, "assistant", ai_message)
        self.short_term_memory[user_id].append({"role": "assistant", "content": ai_message})

        return response

    def get_rag_result(self,user_query, user_group):
        doc_content = ""
        #vector_search_result = self.engine_group[user_group].sim_vector_search(query=user_query, return_count=10)
        logger.info(f"running vector search with score for user_query: {user_query}")
        vector_search_result = self.engine_group[user_group].smi_with_score(query=user_query, return_count=20,score_thresh_hold=0.4)
        #vector_search_result = self.engine_group[user_group].sim_vector_search(query=user_query, return_count=20)
       #print(vector_search_result)
        # here gets complicated, need to add news result to data base, but we only need title, sourse, summary, and they need to be unique
        already_hashed = []

        news_list = []
        news_uuid = uuid.uuid4().hex
        logger.info(f"vector_search_result: {vector_search_result}")
        for docs in vector_search_result:
            documents = docs[0]
            doc_content += documents.page_content + "/n"
            #if documents.metadata["title"] not in already_hashed:
            already_hashed.append(documents.metadata["title"])
            #news_list.append({"title":documents.metadata["title"],"source_url":documents.metadata["source"],"summary":documents.metadata["summary"]})
            news_list.append(documents.metadata) 
            #print(doc_content)
        self.sql_engine.create_news_result(news_uuid,news_list)
        return doc_content, news_list

    def sql_table_name_chat(self, user_question):
        table_selector_prompt = self.sql_prompt_mapper["chose_table"]["system_prompt"]
        table_names = self.sql_engine.fetch_table_names()
        table_selector_prompt += "表名：\n" + str(table_names) + "表的信息概述:\n" + f"{self.sql_grand_summery}\n"
        table_selector_prompt += "请分析问题并选择需要查询的表。如果认为问题与多个表格有关，可以选择多个表。回复格式必须是JSON数组，例如: [\"table1\", \"table2\"]"

        messages = [
            {"role": "system", "content": f"{table_selector_prompt}"},
            {"role": "user", "content": f"{user_question}"}
        ]

        #logger.info(f"sql_table_chat: {messages}")
        try_count = 0
        success = False
        selected_tables = []
        
        while try_count < 3 and not success:
            try:
                response = self.client.chat.completions.create(
                    model=self.configs["api_model_choice"],
                    messages=messages,
                    temperature=0.1,
                    max_tokens=1024,
                    stream=False).choices[0].message.content
                response = self.remove_think_process(response)
                logger.info(f"sql_table_name_chat_response: {response}")
                # Clean up response to handle potential text around JSON
                if "[" in response:
                    response = response[response.find("["):response.rfind("]") + 1]
                
                selected_tables = json.loads(response)
                if isinstance(selected_tables, list) and all(table in table_names for table in selected_tables):
                    success = True
                else:
                    raise ValueError("Invalid table selection")
                    
            except Exception as e:
                logger.error(f"Table selection attempt {try_count + 1} failed: {str(e)}")
                try_count += 1

        # self.memory_manager.add_message(user_id, "user", user_question)
        # self.memory_manager.add_message(user_id, "assistant", str(selected_tables))

        return selected_tables
    def sql_query_chat_json_output(self, user_question, table_names):
        system_prompt = self.sql_prompt_mapper["chose_condition"]["system_prompt_json"]
        table_info = ""
        for table in table_names:
            col_sample = self.sql_engine.sample_row(table)
            col_desc = self.sum_cols(table)
            table_info += f"\n表 {table} 的示例数据:\n{col_sample}\n字段描述:\n{col_desc}\n"
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"问题: {user_question}\n可用表的信息: {table_info}"}
        ]
        
        try_count = 0
        success = False
        queries = []
        #logger.info(f"sql_query_chat: 组合的生成sql查询的prompt:{messages}")

        while try_count < 3 and not success:
            try:
                response = self.client.chat.completions.create(
                    model=self.configs["api_model_choice"],
                    messages=messages,
                    temperature=0.1,
                    max_tokens=1024,
                    stream=False
                ).choices[0].message.content
                #logger.info(f"sql_query_generation_result: {response}")
                response = self.remove_think_process(response)
                logger.info(f"sql_query_generation_result_after_think: {response}")
                # Clean up response， there might be some prolbem here !!!!
                # if "[" in response:
                #     response = response[response.find("["):response.rfind("]") + 1]
                #clear the reponse make sure only json is left
                response = response.split("```json")[1].split("```")[0]
                query_list = json.loads(response)
                success = True
            except Exception as e:
                logger.error(f"Query generation attempt {try_count + 1} failed: {str(e)}")
                try_count += 1

        return query_list


    def sql_query_chat_with_cols(self, user_question, table_names):
        """
        Generate SQL queries for multiple tables
        Returns: list of tuples (table_name, condition, column_names)
        """
        system_prompt = self.sql_prompt_mapper["chose_condition"]["system_prompt_2"]
        table_info = ""
        for table in table_names:
            col_sample = self.sql_engine.sample_row(table)
            col_desc = self.sum_cols(table)
            table_info += f"\n表 {table} 的示例数据:\n{col_sample}\n字段描述:\n{col_desc}\n"
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"问题: {user_question}\n可用表的信息: {table_info}"}
        ]
        
        try_count = 0
        success = False
        queries = []
        logger.info(f"sql_query_chat: 组合的生成sql查询的prompt:{messages}")

        while try_count < 3 and not success:
            try:
                response = self.client.chat.completions.create(
                    model=self.configs["api_model_choice"],
                    messages=messages,
                    temperature=0.1,
                    max_tokens=1024,
                    stream=False
                ).choices[0].message.content
                logger.info(f"sql_query_generation_result: {response}")
                response = self.remove_think_process(response)
                logger.info(f"sql_query_generation_result_after_think: {response}")
                # Clean up response
                if "[" in response:
                    response = response[response.find("["):response.rfind("]") + 1]

                query_list = json.loads(response)
                if (isinstance(query_list, list) and 
                    all(isinstance(q, dict) and 'table_name' in q and 'condition' in q and 'column_names' in q for q in query_list) and
                    all(q['table_name'] in table_names for q in query_list)):
                    queries = [(q['table_name'], q['condition'], q['column_names']) for q in query_list]
                    success = True
                else:
                    raise ValueError("Invalid query format")
                    
            except Exception as e:
                logger.error(f"Query generation attempt {try_count + 1} failed: {str(e)}")
                try_count += 1
        
        return queries if queries else [(table, "", "") for table in table_names]

    def sql_query_chat(self, user_question, table_names):
        """
        Generate SQL queries for multiple tables
        Returns: list of tuples (table_name, condition)
        """
        sys_prompt = self.sql_prompt_mapper["chose_condition"]["system_prompt"]
        
        table_info = ""
        for table in table_names:
            col_sample = self.sql_engine.sample_row(table)
            col_desc = self.sum_cols(table)
            table_info += f"\n表 {table} 的示例数据:\n{col_sample}\n字段描述:\n{col_desc}\n"
        
        messages = [
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": f"问题: {user_question}\n可用表的信息: {table_info}"}
        ]

        try_count = 0
        success = False
        queries = []
        
        #logger.info(f"sql_query_chat: 组合的生成sql查询的prompt:{messages}")
        
        while try_count < 3 and not success:
            try:
                response = self.client.chat.completions.create(
                    model=self.configs["api_model_choice"],
                    messages=messages,
                    temperature=0.1,
                    max_tokens=1024,
                    stream=False
                ).choices[0].message.content
                #logger.info(f"sql_query_generation_result: {response}")
                response = self.remove_think_process(response)
                logger.info(f"sql_query_generation_result_after_think: {response}")
                # Clean up response
                if "[" in response:
                    response = response[response.find("["):response.rfind("]") + 1]
                
                query_list = json.loads(response)
                if (isinstance(query_list, list) and 
                    all(isinstance(q, dict) and 'table_name' in q and 'condition' in q for q in query_list) and
                    all(q['table_name'] in table_names for q in query_list)):
                    queries = [(q['table_name'], q['condition']) for q in query_list]
                    success = True
                else:
                    raise ValueError("Invalid query format")
                    
            except Exception as e:
                logger.error(f"Query generation attempt {try_count + 1} failed: {str(e)}")
                try_count += 1
        
        return queries if queries else [(table, "") for table in table_names]


    def sum_tables(self):
        """
        根据数据库中的表结构和列名称以及示例数据，生成表的总结，并保存到sql_table_sum.txt文件中
        """
        sys_prompt = self.sql_prompt_mapper["dynamic_choice"]["system_prompt"]
        sql_table_names = self.sql_engine.fetch_table_names()
        grand_summery = self.sql_prompt_mapper["dynamic_choice"]["grand_summery_prompt"]
        for i in sql_table_names:
            prompt_p1 = self.sql_prompt_mapper["dynamic_choice"]["table_name"]+i
            sample_row = self.sql_engine.sample_row(i)
            print(self.sql_prompt_mapper["dynamic_choice"]["sample_desc"])
            prompt_p2 = self.sql_prompt_mapper["dynamic_choice"]["sample_desc"]+str(sample_row)
            query = prompt_p1+"\n"+prompt_p2+"回答要简短，仅给出一句话总结风格的答案。"

            messages =[
                {"role": "system", "content": f"{sys_prompt}"},
                {"role": "user", "content": f"{query}"}
            ]

            #logger.info(f"sql_grand_summery_chat: {messages}")


            response = self.client.chat.completions.create(
                model=self.configs["api_model_choice"],
                messages=messages,
                temperature=0.1,
                max_tokens=1024,
                stream=False
            ).choices[0].message.content
            response = self.remove_think_process(response)
            logger.info(f"sql_grand_summery_chat_response: {response}")
            grand_summery+= f"以下是{i}表格的内容总结"+response+"\n"
        with open("sql_table_sum.txt","w",encoding="utf8") as sql_sum:
            sql_sum.write(grand_summery)

        return grand_summery

    def sum_cols(self,table_name):
        if table_name not in self.table_col_info_dict:
            sys_prompt = self.sql_prompt_mapper["dynamic_choice"]["system_prompt"]
            table_name_pre = self.sql_prompt_mapper["dynamic_choice"]["table_name"]
            line_info = self.sql_engine.sample_row(table_name)
            select_pick = self.sql_prompt_mapper["dynamic_choice"]["select_pick"]
            query = table_name_pre+table_name+select_pick+str(line_info)
            messages = [
                {"role": "system", "content": f"{sys_prompt}"},
                {"role": "user", "content": f"{query}"}
            ]
            #logger.info(f"sql_grand_summery_chat: {messages}")

            response = self.client.chat.completions.create(
                model=self.configs["api_model_choice"],
                messages=messages,
                temperature=0.1,
                max_tokens=1024,
                stream=False
            ).choices[0].message.content
            response = self.remove_think_process(response)
            logger.info(f"sum_cols_response: {response}")
        else:
            response = ""
            temp = self.table_col_info_dict[table_name]
            for i in temp:
                response += f"{i}:{temp[i]}\n"
            
        return response

    

    def get_sql_form_data(self, query_result):
        """
        Generate SQL form data based on the user query.
        Returns a dictionary containing the necessary form data for SQL operations.
        """
        # First determine which tables are relevant for the query
        table_name = query_result["table_name"]
        cols_type = query_result["cols_type"]
        content = query_result["content"]
        combined_result = {"table_name":table_name,"cols_type":cols_type,"content":content}
        return combined_result


    def select_news(self,news_list):
        system_prompt = self.configs["news_select"]["system_prompt"]
        user_prompt = self.configs["news_select"]["user_prompt"]
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"{user_prompt}\n{news_list}"}
        ]
        response = self.client.chat.completions.create(
            model=self.configs["api_model_choice"],
            messages=messages,
            temperature=0.1,
            max_tokens=1024,
            stream=False
        ).choices[0].message.content
        response = self.remove_think_process(response)
       # logger.info(f"select_news_response_after_think: {response}")
        # Try to find JSON in the response
        #logger.info(f"select_news_response: {response}")
        json_match = re.search(r'\{.*\}', response, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group())
            except json.JSONDecodeError:
                logger.error(f"Failed to parse JSON from response: {response}")
                return {"data": []}
        else:
            logger.error(f"No JSON found in response: {response}")
            return {"data": []}
    
    def summarize_news(self,news_content,title_mode=False,news_title=""):
        """
        summarize the news content, and return the summary
        :param news_content: news content string
        :param title_mode: if True, provide a title for the news content instead of short summary
        :return: summary string
        """
        if title_mode:
            system_prompt = self.configs["news_title"]["system_prompt"]
            user_prompt = self.configs["news_title"]["user_prompt"]
        else:
            system_prompt = self.configs["news_summarize"]["system_prompt"]
            user_prompt = f"现在有一串新闻标题:{news_title}\n" + self.configs["news_summarize"]["user_prompt"]
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"{user_prompt}\n{news_content}"}
        ]
        response = self.client.chat.completions.create(
            model=self.configs["api_model_choice"],
            messages=messages,
            temperature=0.1,
            max_tokens=1024,
            stream=False
        ).choices[0].message.content
        logger.info(f"summarize_news_response_after_think: {response}")
        return self.remove_think_process(response)



    def remove_think_process(self,response):
        """
        remove the think process from the response
        """
        #logger.info(f"remove_think_process: {response}")
        response = response.split("</think>")[-1]
        #logger.info(f"remove_think_process_after_think: {response}")
        return response

    def get_news_tags(self,news_content):
        system_prompt = "你是一个新闻标签助手，请根据新闻内容，生成新闻标签，标签要尽量简洁明了，不要包含任何其他信息。结果以python list的形式返回，每一个tag是列表中的一项字符串"
        user_prompt = f"新闻内容是：{news_content}"
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"{user_prompt}"}
        ]
        response = self.client.chat.completions.create(
            model=self.configs["api_model_choice"],
            messages=messages,
            temperature=0.1,
            max_tokens=1024,
            stream=False
        ).choices[0].message.content
        response = self.remove_think_process(response)
        # parse the response to a python list
        try:
            response = json.loads(response)
        except json.JSONDecodeError:
            logger.error(f"Failed to parse JSON from response: {response}")
            return []
        logger.info(f"get_news_tags_response_after_think: {response}")
        return response



if __name__ == "__main__":
    # 先实例化 ChatUtils (传入你本地的配置文件名)
    chat = ChatUtils(config_file_path="chat_config.json") 
    
    # 准备测试的上下文和问题
    context = ("中国目前是世界上发展最快的国家，这得力于改革开放以及其带来的巨大发展空间\n\n"
               "目前来讲从科技方面的发展来看，中国在软件应用方面已经取得了很大的成果，但是在硬件制造方面"
               "仍然整体处于落后趋势，尤其是在光刻芯片生产领域，存在技术缺陷，目前所生产的低纳米级芯片良品率很低。"
               "是需要重点突破的项目。")
    query = "目前中国在科技方面的发展主要成果在哪些方面？"
    
    # 调用实例方法并打印结果
    res = chat.get_chat_response(user_query=query)
    print("模型返回结果:", res)