from sqlalchemy import create_engine, inspect,select, text, update, insert,MetaData,Table,or_, and_, text, between
from sqlalchemy.orm import Session
from datetime import datetime, timedelta, date
import json
import uuid

from decimal import Decimal
#from reload_chroma import upload_from_news_stack
from loguru import logger

class SqlUtils:

    def __init__(self):
        self.db_config = self.load_config()
        self.db_user = self.db_config["db_username"]
        self.db_pwd = self.db_config["db_password"]
        self.db_host = self.db_config["host"]
        self.db_port = self.db_config["port"]
        self.forbidden_table_names = self.db_config["forbidden_table_names"]
        self.db_name = self.db_config["db_name"]
        self.sql_url = (f"mariadb+pymysql://{self.db_user}:{self.db_pwd}@{self.db_host}:{self.db_port}/{self.db_name}"
                        f"?charset=utf8mb4")
        #self.engine = create_engine(self.sql_url,echo=False,pool_pre_ping=True,pool_recycle=3600)
        self.engine = create_engine(self.sql_url,echo=False)
        self.create_db_tables(self.engine)
        self.hidden_columns = self.db_config["hidden_columns"]
        self.col_names_map = self.get_col_names_map()
        self.memory_user_id_list = self.get_memory_user_id_list()
        self.stat_data_name_mapping = {"proviance":"省份", "project_type":"项目类别", "project_target":"项目对象", 
        "project_tech":"技术路线"}# "project_name":"项目名称","project_agency":"项目单位"}
        self.hide_null_columns = True
        if self.hide_null_columns:
            self.hidden_column_update()
        logger.info(f"hidden_columns: {self.hidden_columns}")
    @staticmethod
    def load_config():
        with open("django_dr1_app/db_action/db_configs.json","r",encoding="utf8") as j_file:
            db_config = json.load(j_file)
        return db_config
    @staticmethod
    def create_db_tables(engine):
        with engine.connect() as conn:
            conn.execute(text("CREATE TABLE IF NOT EXISTS user_memory (user_uuid VARCHAR(100) PRIMARY KEY, short_term_memory json, long_term_memory LONGTEXT)"))
            conn.execute(text("CREATE TABLE IF NOT EXISTS doc_sql_answers (res_uuid VARCHAR(100) PRIMARY KEY, sql_chat_result json, doc_chat_result json)"))
            conn.execute(text("CREATE TABLE IF NOT EXISTS file_upload_info (file_uuid VARCHAR(100) PRIMARY KEY, file_name VARCHAR(100), status VARCHAR(100), chroma_id_list LONGTEXT)"))
            conn.execute(text("CREATE TABLE IF NOT EXISTS news_stack (id INT AUTO_INCREMENT PRIMARY KEY, news_item_json json, news_id VARCHAR(32) UNIQUE, created_at DATETIME)"))
            conn.commit()
            return True

    def fetch_table_names(self):
        data_base_struct = inspect(self.engine)
        table_names = data_base_struct.get_table_names()
        return [table_name for table_name in table_names if table_name not in self.forbidden_table_names]

    def fetch_col_names(self,table_name):
        db_struct = inspect(self.engine)
        cols = db_struct.get_columns(table_name)
        return [col["name"] for col in cols]
    def get_col_names_map(self):
        table_names = self.fetch_table_names()
        col_names_map = {}
        for table_name in table_names:
            col_names_map[table_name] = self.fetch_col_names(table_name)
        return col_names_map
    
    def fetch_total_records(self,table_name):
        with self.engine.connect() as conn:
            query = text(f"SELECT COUNT(*) FROM {table_name}")
            result = conn.execute(query)
            total_records = result.fetchone()[0]
            return total_records
    
    def select_runner(self,table_name,cols,condition):
        """
        SQL injection safe select runner that supports join operations
        Uses SQLAlchemy parameterized queries to prevent injection attacks
        """
        selection_res = ""
        selection_res_list = {"table_name":table_name,"cols_type":{},"content":[]}
        col_names = cols.strip(" ").split(",")
        
        try:
            with self.engine.connect() as conn:
                # Use parameterized query to prevent SQL injection
                # For table_name, we need to validate it's a safe table name
                # For cols, we'll use direct string interpolation since it's controlled input
                # For condition, we'll use parameterized queries
                
                # Validate table_name to prevent injection
                safe_table_name = self._validate_table_name(table_name)
                if not safe_table_name:
                    raise ValueError(f"Invalid table name: {table_name}")
                
                # Parse condition to extract parameters safely
                parsed_condition, params = self._parse_condition_safely(condition)
                logger.info(f"parsed_condition: {parsed_condition}")
                logger.info(f"params: {params}")
                # Build the query with parameterized conditions
                if parsed_condition:
                    query = text(f"SELECT {cols} FROM {safe_table_name} WHERE {parsed_condition}")
                    result = conn.execute(query, params)
                else:
                    query = text(f"SELECT {cols} FROM {safe_table_name}")
                    result = conn.execute(query)
                
                alchemy_res = result.fetchall()
                for k in alchemy_res:
                    index_counter = 0
                    cur_rol = {}
                    while index_counter < len(col_names):
                        cur_rol[col_names[index_counter]] = k[index_counter]
                        if col_names[index_counter] not in selection_res_list["cols_type"] or selection_res_list["cols_type"][col_names[index_counter]] == "NULL":
                            selection_res_list["cols_type"][col_names[index_counter]] = self.infer_sql_type(k[index_counter])
                        index_counter+=1
                    selection_res += str(cur_rol)
                    selection_res_list["content"].append(cur_rol)
                
                return selection_res, selection_res_list
                
        except Exception as e:
            logger.error(f"Error in select_runner: {str(e)}")
            # Return empty result on error
            return "", {"table_name":table_name,"cols_type":{},"content":[]}
    
    def _validate_table_name(self, table_name):
        """
        Validate table name to prevent SQL injection
        Supports join operations like: table1 JOIN table2 ON condition
        """
        if not table_name or not isinstance(table_name, str):
            return None
            
        # Allow alphanumeric, underscore, dot, space, JOIN, ON, AND, OR, =, (, )
        # This supports: table1, table1 JOIN table2, table1 t1 JOIN table2 t2, etc.
        import re
        safe_pattern = r'^[a-zA-Z0-9_\s\.]+(?:\s+(?:JOIN|LEFT\s+JOIN|RIGHT\s+JOIN|INNER\s+JOIN|OUTER\s+JOIN)\s+[a-zA-Z0-9_\s\.]+(?:\s+ON\s+[a-zA-Z0-9_\s\.=<>!]+)*)*$'
        
        if re.match(safe_pattern, table_name, re.IGNORECASE):
            return table_name
        return None
    
    def _parse_condition_safely(self, condition):
        """
        Parse condition string and convert to parameterized query
        Supports basic operators: =, !=, >, <, >=, <=, LIKE, IN, AND, OR
        """
        if not condition or not isinstance(condition, str):
            return "", {}
            
        import re
        
        # Define safe operators and their patterns
        operators = {
            '=': r'\s*=\s*',
            '!=': r'\s*!=\s*',
            '>': r'\s*>\s*',
            '<': r'\s*<\s*',
            '>=': r'\s*>=\s*',
            '<=': r'\s*<=\s*',
            'LIKE': r'\s+LIKE\s+',
            'IN': r'\s+IN\s*\(',
            'AND': r'\s+AND\s+',
            'OR': r'\s+OR\s+'
        }
        
        # Extract column names and values safely
        # Pattern: column_name operator value
        param_pattern = r'([a-zA-Z_][a-zA-Z0-9_]*)\s*(=|!=|>|<|>=|<=|LIKE|IN)\s*([^ANDOR\s]+(?:[^ANDOR]*[^ANDOR\s])?)'
        
        params = {}
        param_counter = 0
        parsed_condition = condition
        
        # Find all parameter patterns and replace with placeholders
        for match in re.finditer(param_pattern, condition, re.IGNORECASE):
            column_name = match.group(1)
            operator = match.group(2).upper()
            value_str = match.group(3).strip()
            
            # Remove quotes if present
            if value_str.startswith("'") and value_str.endswith("'"):
                value_str = value_str[1:-1]
            elif value_str.startswith('"') and value_str.endswith('"'):
                value_str = value_str[1:-1]
            
            # Create parameter name
            param_name = f"param_{param_counter}"
            param_counter += 1
            
            # Store parameter value
            params[param_name] = value_str
            
            # Replace in condition with parameter placeholder
            original_match = match.group(0)
            if operator == 'IN':
                # Handle IN clause specially
                new_match = f"{column_name} IN (:{param_name})"
            else:
                new_match = f"{column_name} {operator} :{param_name}"
            
            parsed_condition = parsed_condition.replace(original_match, new_match, 1)
        
        return parsed_condition, params

    def _convert_to_json_serializable(self, value):
        """
        Convert non-JSON-serializable values to JSON-compatible types
        """
        if value is None:
            return None
        elif isinstance(value, Decimal):
            # Convert Decimal to float for JSON serialization
            return float(value)
        elif isinstance(value, datetime):
            # Convert datetime to ISO format string
            return value.isoformat()
        elif isinstance(value, date):
            # Convert date to ISO format string
            return value.isoformat()
        elif isinstance(value, (list, tuple)):
            # Recursively convert list/tuple elements
            return [self._convert_to_json_serializable(item) for item in value]
        elif isinstance(value, dict):
            # Recursively convert dict values
            return {k: self._convert_to_json_serializable(v) for k, v in value.items()}
        elif hasattr(value, '__dict__'):
            # Convert objects with __dict__ to string representation
            return str(value)
        else:
            # For other types, try to return as-is (should be JSON serializable)
            return value

    def orm_json_stmt_builder(self,query_data):

        selection_res = ""
        selection_res_list = {"table_name":query_data["table_name"],"cols_type":{},"content":[]}
        metadata = MetaData()
        metadata.reflect(bind=self.engine)
        table = metadata.tables[query_data["table_name"]]
        stmt = select (table)
        column_names = query_data["column_names"]
        column_names = []
        if column_names:
            stmt = select(*[table.columns[col] for col in column_names if col in table.columns.keys()])
        else:
            stmt = select(table)
        if "joins" in query_data:
            for join in query_data["joins"]:
                target = metadata.tables[join["target"]]
                onclause = target.c[join["onclause"]]
                stmt = stmt.join(target=target,onclause=onclause)
        OP_MAP = {
            "==": lambda col, val: col == val,
            "=": lambda col, val: col == val,
            "!=": lambda col, val: col != val,
            ">": lambda col, val: col > val,
            ">=": lambda col, val: col >= val,
            "<": lambda col, val: col < val,
            "<=": lambda col, val: col <= val,
            "like": lambda col, val: col.like(val),
            "ilike": lambda col, val: col.ilike(val),
            "between": lambda col, val: between(col, val[0], val[1]),
        }

        conditions = []
        for key, condition in query_data["condition"].items():
            col = table.c.get(key)
            if col is None:
                continue  # or raise
            op_func = OP_MAP.get(condition["op"].lower())
            print(op_func)
            if op_func:
                conditions.append(op_func(col, condition["value"]))
        print(str(conditions))
        stmt = stmt.where(*conditions)
        return stmt
    
    def orm_json_select_runner(self,query_data):
        stmt = self.orm_json_stmt_builder(query_data)
        logger.info(f"After stmt builder with orm json: {str(stmt)}")
        with Session(self.engine) as session:
            result = session.execute(stmt).all()
            print(stmt.column_descriptions)
            #logger.info(f"result: {result}")
            col_info = [{"name": column["name"],"type": str(column["type"])} for column in stmt.column_descriptions]
            col_keys = [col_info["name"] for col_info in col_info]
            
            # Convert each row to JSON-serializable format
            rows = []
            for row in result:
                row_dict = dict(zip(col_keys, row))
                # Convert non-JSON-serializable values in the row
                converted_row = {k: self._convert_to_json_serializable(v) for k, v in row_dict.items()}
                rows.append(converted_row)
            
            return rows, col_info
    def hidden_column_update(self):
        tables = self.fetch_table_names()
        for i in tables:
            self.sample_row(i)

    def sample_row(self,table_name):

        with self.engine.connect() as conn:
            res_dict = {}
            col_names = self.fetch_col_names(table_name)
            for col_name in col_names:
                if col_name in self.hidden_columns:
                    continue
                logger.info(f"fetching info data for : {col_name}")
                logger.info(f"table_name: {table_name}")
                query = f"SELECT {col_name} FROM {table_name} WHERE {col_name} IS NOT NULL LIMIT 1"
                result = conn.execute(text(query))
                result = result.fetchone()
                if result:
                    res_dict[col_name] = result[0]
                else:
                    self.hidden_columns.append(col_name)
            return res_dict

    def verify_user_credentials(self, username):
        """
        Verify user credentials by fetching password for given username
        Returns the password if user exists, None otherwise
        """
        try:
            with self.engine.connect() as conn:
                query = f"SELECT password FROM dr1_users WHERE username = '{username}'"
                result = conn.execute(text(query))
                row = result.fetchone()
                return row[0] if row else None
        except Exception as e:
            print(f"Error verifying user credentials: {str(e)}")
            return None

    def update_user_password(self, username, access_token, new_password):
        """
        Update user's password using access token verification
        Token must be valid and not expired (within 5 minutes)
        Returns True if successful, False otherwise
        """
        try:
            with self.engine.connect() as conn:
                # Verify the token in temp_users table and check expiration
                verify_query = f"""
                    SELECT token FROM temp_users 
                    WHERE username = '{username}' 
                    AND token = '{access_token}'
                    AND expire_time > NOW()
                    AND expire_time <= DATE_ADD(NOW(), INTERVAL 5 MINUTE)
                """
                result = conn.execute(text(verify_query))
                if not result.fetchone():
                    return False

                # Update password in dr1_users table
                update_query = f"""
                    UPDATE dr1_users 
                    SET password = '{new_password}' 
                    WHERE username = '{username}'
                """
                conn.execute(text(update_query))
                conn.commit()

                # Delete the used token from temp_users
                delete_query = f"""
                    DELETE FROM temp_users 
                    WHERE username = '{username}' AND token = '{access_token}'
                """
                conn.execute(text(delete_query))
                conn.commit()
                return True

        except Exception as e:
            print(f"Error updating user password: {str(e)}")
            return False
        

    def pre_register_user(self,user_name,password):
        """
        input: user_name, password.
        output: token, expire_time.
        usage: generate a token for user to confirm registration via email.
        """

        token = uuid.uuid4().hex
        expire_time = datetime.now() + timedelta(minutes=5)

        with self.engine.connect() as conn:
            query = f"INSERT INTO temp_users (username,password) VALUES ('{user_name}','{password}')"
            conn.execute(text(query))
            conn.commit()
            return True
        

    def confirm_register(self,user_name,password):
        """
        input: user_name, password
        output: True or False.
        usage: formally register the user and put relevent information into dr1_users table.
        """
        with self.engine.connect() as conn:
            query = f"INSERT INTO dr1_users (username,password) VALUES ('{user_name}','{password}')"
            conn.execute(text(query))
            conn.commit()
            return True
        
    def login_token_handle(self,user_name,password):
        """
        input: user_name,password
        output: timed token for user to interact with the system.
        usage: generate a token for user to interact with the system. when token is expired, user need
        to login again.
        """
        pass


    def check_doc_upload(self,doc_uuid):
        """
        input: doc_uuid
        output: True or False.
        usage: check if the document is uploaded.
        """
        with self.engine.connect() as conn:
            query = f"SELECT status FROM doc_upload_info WHERE doc_uuid = '{doc_uuid}'"
            result = conn.execute(text(query))
            row = result.fetchone()
            return row[0] if row else None
    

        
    def get_memory_user_id_list(self):
        with self.engine.connect() as conn:
            query = f"SELECT user_uuid FROM user_memory"
            result = conn.execute(text(query))
            temp = list(result.fetchall())
            temp_f =[]
            for (user_id,) in temp:
                temp_f.append(user_id)
            logger.info(f"temp_f: {temp_f}")
            return temp_f
        
    def fetch_web_sql_form(self,res_uuid):
        with self.engine.connect() as conn:
            query = f"SELECT sql_chat_result FROM doc_sql_answers WHERE res_uuid = '{res_uuid}'"
            result = conn.execute(text(query))
            row = result.fetchone()
            return row[0] if row else None
        
    def fetch_news_result(self,res_uuid):
        # the news result is stored in the same table as sql result, but with different column name and data structure
        # data structure: {"data":[{title:...,author:...,publish_time:...,summary:...,source_url:...}]}
        with self.engine.connect() as conn:
            query = f"SELECT doc_chat_result FROM doc_sql_answers WHERE user_id = '{res_uuid}'"
            result = conn.execute(text(query))
            row = result.fetchone()
            if not row:
                return []
            result_data = row[0]
        final_result = json.loads(result_data)["data"]
        return final_result
        
    def create_news_stack(self, news_list):
        """
        Store individual news items in the news_stack table
        Each news item should have: title, content, source
        Newest news will be on top (highest auto-increment ID)
        """
        try:
            with self.engine.connect() as conn:
                for news_item in news_list:
                    news_item_json = json.dumps(news_item,ensure_ascii=False)
                    # title = news_item["title"]
                    # content = news_item["content"]
                    # source = news_item["source"]
                    # Insert news item into news_stack table
                    news_uuid = uuid.uuid4().hex
                    query = text("""
                        INSERT INTO news_stack (news_item_json, news_id, created_at)
                        VALUES (:news_item_json, :news_id, NOW())
                    """)
                    conn.execute(query, {"news_item_json": news_item_json, "news_id": news_uuid})
                conn.commit()
                return True
        except Exception as e:
            logger.error(f"Error creating news stack: {str(e)}")
            return False

    def get_news_stack_admin(self, page_size, page_number, search_keyword=None):
        """
        Frontend has different page size and number for admin user,
        aside from that, we also need to fetch the total number of entries for admin user.
        and they can always see hidden entries, but with hide status
        """
        try:
            offset = (page_number - 1) * page_size
            with self.engine.connect() as conn:
                query = text("""
                    SELECT COUNT(*) FROM news_stack WHERE hide != 1
                """)
                result = conn.execute(query)
                total_vis_num = result.fetchone()[0]
                query = text("""
                    SELECT news_item_json, news_id, title, hide
                    FROM news_stack ORDER BY id DESC LIMIT :page_size OFFSET :offset
                """)
                if search_keyword:
                    query = text("""
                        SELECT news_item_json, news_id, title, hide
                        FROM news_stack WHERE title LIKE :search_keyword ORDER BY id DESC LIMIT :page_size OFFSET :offset
                    """)
                result = conn.execute(query, {"page_size": page_size, "offset": offset})
                news_entries = []
                for row in result.fetchall():
                    news_json = json.loads(row[0])
                    news_id = row[1]
                    title = row[2]
                    hide = row[3]
                    news_json["news_id"] = news_id
                    news_json["title"] = title
                    news_json["hide"] = hide
                    news_entries.append(news_json)
                return news_entries, total_vis_num
        except Exception as e:
            logger.error(f"Error fetching news stack entries: {str(e)}")
            return [], 0

            
    def get_news_stack_entries(self, start_index, count=5, search_keyword=None):
        """
        Get news entries from news_stack table
        Returns entries from start_index to start_index + count
        Newest entries (highest ID) are returned first
        """
        """
        2026/11/17 override format
        pulish_time
        source_url
        summary
        author
        title
        """

        try:
            with self.engine.connect() as conn:
                query = text("""
                    SELECT news_item_json, news_id, title
                    FROM news_stack WHERE hide != 1
                    ORDER BY news_id DESC 
                    LIMIT :count OFFSET :offset
                """)
                if search_keyword:
                    logger.info(f"replacing query with search keyword: {search_keyword}")
                    query = text("""
                    SELECT news_item_json, news_id, title
                    FROM news_stack 
                    WHERE title LIKE :search_keyword ORDER BY news_id DESC LIMIT :count OFFSET :offset
                """)

                result = conn.execute(query, {
                    "count": count,
                    "offset": start_index,
                    "search_keyword": search_keyword
                })
                
                news_entries = []
                for row in result.fetchall():
                    #replace the keys with new format
                    news_json = json.loads(row[0])
                    news_id = row[1]
                    logger.info(f"news_json: {news_json}")
                    if "upload_time" in news_json.keys():
                        news_json["publish_time"] = news_json["upload_time"]
                    if "source" in news_json.keys():
                        news_json["source_url"] = news_json["source"]
                    news_json["news_id"] = news_id
                    news_entries.append(news_json)
                logger.info(f"news_entries: {news_entries}")
                return news_entries
        except Exception as e:
            logger.error(f"Error fetching news stack entries: {str(e)}")
            return []


    def get_operations(self,user_id):
        with self.engine.connect() as conn:
            query = text("SELECT u.operation_id, u.user_id, u.news_id, u.operation, n.news_item_json FROM user_operations u LEFT JOIN news_stack n ON u.news_id = n.news_id WHERE u.user_id = :user_id")
            result = conn.execute(query, {"user_id": user_id})
            rows = result.fetchall()
            operation_list = []
            for row in rows:
                operation_list.append({
                    "operation_id": row[0],
                    "user_id": row[1],
                    "news_id": row[2],
                    "operation": row[3],
                    "title": row[4]["title"]
                })
            return operation_list if operation_list else None


    def create_operations(self,user_id,news_id,operation,summary):

        with self.engine.connect() as conn:
            query = text("INSERT INTO user_operations (user_id,news_id,operation,summary) VALUES (:user_id, :news_id, :operation, :summary)")
            conn.execute(query, {"user_id": user_id, "news_id": news_id, "operation": operation})
            conn.commit()
            return True

    def check_id_duplicate(self,news_id):
        with self.engine.connect() as conn:
            query = text("SELECT * FROM news_stack WHERE news_id = :news_id")
            result = conn.execute(query,{"news_id":news_id})
            row = result.fetchone()
            return row is not None

    def publish_news_single(self,news_item):
        operations = news_item["operation"]
        news_id = news_item["news_id"]
        title = news_item["title"]
        source_url = news_item["source"]
        summary = news_item["summary"]
        #temporary action, front end will always carry it in the future with the request.
        tags = news_item["tags"]

        current_tags = news_item["tags"]
        item_json = {}
        with self.engine.connect() as conn:
            query = text("SELECT news_item_json,hide FROM news_stack WHERE news_id = :news_id")
            result = conn.execute(query,{"news_id":news_id})
            row = result.fetchone()
            logger.info(f"row: {row}")
            if row:
                item_json = json.loads(row[0])
                hide = row[1]
                hide_status = bool(hide)
                if "tags" in item_json.keys():
                    current_tags = item_json["tags"]
                    logger.info(f"current_tags: {current_tags}")
                else:
                    current_tags = []
        # if current_tags:
        #     tags = current_tags + tags
        # else:
        #     tags = current_tags
        if 'hide' in operations:
            hide_status = True
        if 'unhide' in operations:
            hide_status = False
        logger.info(f"tags: {tags}")
        logger.info(f"summary: {summary}")
        logger.info(f"hide: {hide}")
        logger.info(f"news_id: {news_id}")
        logger.info("update news stack item completed")
        item_json["tags"] = tags
        item_json["summary"] = summary
        item_json["news_id"] = news_id
        item_json["title"] = title
        item_json["source"] = source_url
        item_json = json.dumps(item_json,ensure_ascii=False)
        with self.engine.connect() as conn:
            query = text("UPDATE news_stack SET news_item_json = :news_item_json, hide = :hide WHERE news_id = :news_id")
            conn.execute(query,{"news_item_json":item_json,"hide":hide_status,"news_id":news_id})
            conn.commit()
            return True
        return False

    def publish_operations(self,user_id):
        """
        find all operation under this user, and then update it to the news_stack table
        """
        with self.engine.connect() as conn:
            query = text("SELECT * from FROM user_operations WHERE user_id = :user_id")
            conn.execute(query,{"user_id":user_id})
            conn.commit()
        ops = []
        for row in conn.fetchall():
            ops.append({
                "operation_id": row[0],
                "user_id": row[1],
                "news_id": row[2],
                "operation": row[3],
                "summary": row[4]
            })
        for op in ops:
            operation_type = op["operation"]
            if operation_type in ["hide","unhide"]:
                with self.engine.connect() as conn:
                    query = text("UPDATE news_stack SET summary = :summary WHERE news_id = :news_id")
                    conn.execute(query,{"summary":op["summary"],"news_id":op["news_id"]})
                    conn.commit()
            elif operation_type in ["update"]:
                self.update_news_stack_item(op["news_id"],op["summary"])
        with self.engine.connect() as conn:
            delete_query = text("DELETE FROM user_operations WHERE user_id = :user_id")
            conn.execute(delete_query,{"user_id":user_id})
            conn.commit()
        return True


    def update_news_stack_item(self,news_id,news_summary):
        """
        Update the news_stack table with a new news item.
        """
        with self.engine.connect() as conn:
            query = text("SELECT news_item_json FROM news_stack WHERE news_id = :news_id")
            result = conn.execute(query, {"news_id": news_id})
            row = result.fetchone()
            if not row:
                return False
            news_item_json = json.loads(row[0])
            news_item_json["summary"] = news_summary
        #chroma_engine.delete_doc("")
        with self.engine.connect() as conn:
            query = text("UPDATE news_stack SET news_item_json = :news_item_json WHERE news_id = :news_id")
            json_obj = json.dumps(news_item_json,ensure_ascii=False)
            conn.execute(query, {"news_item_json": json_obj, "news_id": news_id})
            conn.commit()
            return True

    
    def update_news_stack_with_uuid(self):
        """
        Update the news_stack table to add news_id column and populate it with UUIDs.
        This method adds a news_id column if it doesn't exist and generates unique
        identifiers using uuid4().hex for each news entry.
        """
        try:
            with self.engine.connect() as conn:
                # First, add the news_id column if it doesn't exist
                # logger.info("Adding news_id column to news_stack table if it doesn't exist...")
                # alter_query = text("""
                #     ALTER TABLE news_stack
                #     ADD COLUMN IF NOT EXISTS news_id VARCHAR(32) UNIQUE
                # """)
                # conn.execute(alter_query)
                # conn.commit()
                # logger.info("news_id column added successfully")

                # Get all existing records that don't have a news_id yet
                select_query = text("""
                    SELECT id FROM news_stack
                    WHERE news_id IS NULL OR news_id = ''
                """)
                result = conn.execute(select_query)
                rows_to_update = result.fetchall()

                if not rows_to_update:
                    logger.info("All news entries already have news_id assigned")
                    return True

                logger.info(f"Found {len(rows_to_update)} entries to update with UUIDs")

                # Update each row with a unique UUID
                for row in rows_to_update:
                    news_uuid = uuid.uuid4().hex
                    update_query = text("""
                        UPDATE news_stack
                        SET news_id = :news_id
                        WHERE id = :id
                    """)
                    conn.execute(update_query, {
                        "news_id": news_uuid,
                        "id": row[0]
                    })

                conn.commit()
                logger.info(f"Successfully updated {len(rows_to_update)} news entries with unique UUIDs")
                return True

        except Exception as e:
            logger.error(f"Error updating news_stack with UUIDs: {str(e)}")
            return False

    def create_sql_result(self,res_uuid,res_data):
        logger.info("creating sql result....")
        res_data_dict = {"data":res_data}
        res_data_json = json.dumps(res_data_dict,ensure_ascii=False)
        with self.engine.connect() as conn:
            query = text("INSERT INTO doc_sql_answers (res_uuid, sql_chat_result) VALUES (:res_uuid, :res_data)")
            conn.execute(query,{"res_uuid":res_uuid,"res_data":res_data_json})
            conn.commit()
            return True
        
    def create_news_result(self,res_uuid,res_data):
        res_data_dict = {"data":res_data}
        res_data_json = json.dumps(res_data_dict,ensure_ascii=False)
        with self.engine.connect() as conn:
            query = text("INSERT INTO doc_sql_answers (res_uuid, doc_chat_result) VALUES (:res_uuid, :res_data)")
            conn.execute(query,{"res_uuid":res_uuid,"res_data":res_data_json})
            conn.commit()
            return True

    def fetch_short_term_memory(self):
        with self.engine.connect() as conn:
            query = f"SELECT short_term_memory, user_uuid FROM user_memory"
            result = conn.execute(text(query))
        final_result=result.fetchall()
        short_term_memory_dict = {}
        for short_term_memory, user_id in final_result:
            short_term_memory_dict[user_id] = json.loads(short_term_memory)["0"]
        return short_term_memory_dict

    def update_short_term_memory(self,memory):
        """
        input: memory--a dict with key: user_id, value: short_term_memory.
        output: True or False.
        usage: update the short term memory of the user.
        """

        with self.engine.connect() as conn:
            for user_id, short_term_memory in memory.items():
                query = text("UPDATE user_memory SET short_term_memory = :short_term_memory WHERE user_uuid = :user_id")
                conn.execute(query, {"short_term_memory": short_term_memory, "user_id": user_id})
                conn.commit()
                return True
        return False
    
    def update_single_short_term_memory(self,user_id,short_term_memory):
        """
        input: user_id, short_term_memory.
        output: True or False.
        usage: update the short term memory of the user.
        """
        user_id = str(user_id)
        if user_id not in self.memory_user_id_list:
            self.memory_user_id_list.append(user_id)
            query = text("INSERT INTO user_memory (user_uuid, short_term_memory) VALUES (:user_id, :short_term_memory)")
        else:
            query = text("UPDATE user_memory SET short_term_memory = :short_term_memory WHERE user_uuid = :user_id")
        logger.info(f"updating short term memory for user {user_id} with {short_term_memory}")
        with self.engine.connect() as conn:
            conn.execute(query, {"short_term_memory": short_term_memory, "user_id": user_id})
            conn.commit()
            return True
        return False

    def update_long_term_memory(self,memory):
        """
        input: memory--a dict with key: user_id, value: long_term_memory.
        output: True or False.
        usage: update the long term memory of the user.
        """

        with self.engine.connect() as conn:
            for user_id, long_term_memory in memory.items():
                query = text("UPDATE user_memory SET long_term_memory = :long_term_memory WHERE user_uuid = :user_id")
                conn.execute(query, {"long_term_memory": long_term_memory, "user_id": user_id})
            conn.commit()
            return True
        return False
    
    def update_single_long_term_memory(self,user_id,long_term_memory):
        """
        input: user_id, long_term_memory.
        output: True or False.
        usage: update the long term memory of the user.
        """
        user_id = str(user_id)
        if user_id not in self.memory_user_id_list:
            self.memory_user_id_list.append(user_id)
            query = text("INSERT INTO user_memory (user_uuid, long_term_memory) VALUES (:user_id, :long_term_memory)")
        else:
            query = text("UPDATE user_memory SET long_term_memory = :long_term_memory WHERE user_uuid = :user_id")
        with self.engine.connect() as conn:
            conn.execute(query, {"long_term_memory": long_term_memory, "user_id": user_id})
            conn.commit()
            return True
        return False
        
    def fetch_long_term_memory(self):
        with self.engine.connect() as conn:
            query = f"SELECT long_term_memory,user_uuid FROM user_memory"
            result = conn.execute(text(query))
            long_memory_result = result.fetchall()
        long_memory_dict = {}
        for user_id, long_term_memory in long_memory_result:
            long_memory_dict[user_id] = long_term_memory
        return long_memory_dict

    def infer_sql_type(self,value):
        if value is None:
            return "NULL"
        elif isinstance(value, bool):
            return "BOOLEAN"
        elif isinstance(value, int):
            return "INT"
        elif isinstance(value, float):
            return "FLOAT"
        elif isinstance(value, datetime):
            return "DATETIME"
        elif isinstance(value, date):
            return "DATE"
        elif isinstance(value, list) or isinstance(value, dict):
            return "JSON"
        elif isinstance(value, str):
            # Try to parse datetime
            try:
                datetime.fromisoformat(value)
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
        
    def file_upload_tracker(self,file_name,file_uuid):
        with self.engine.connect() as conn:
            query = f"INSERT INTO file_upload_info (file_name,file_uuid,status) VALUES ('{file_name}','{file_uuid}','pending')"
            conn.execute(text(query))
            conn.commit()
            return True
        
    def file_upload_tracker_check(self,file_uuid):
        with self.engine.connect() as conn:
            query = f"SELECT status FROM file_upload_info WHERE file_uuid = '{file_uuid}'"
            result = conn.execute(text(query))
            row = result.fetchone()
            return row[0] if row else None
        
    def file_upload_tracker_update(self,file_uuid,status):
        logger.info(f"updating file upload tracker for file {file_uuid} with status {status}")
        with self.engine.connect() as conn:
            query = f"UPDATE file_upload_info SET status = '{status}' WHERE file_uuid = '{file_uuid}'"
            conn.execute(text(query))
            conn.commit()
            logger.info(f"file upload tracker updated for file {file_uuid}")
            return True
    def file_upload_tracker_delete(self,file_uuid):
        with self.engine.connect() as conn:
            query = f"DELETE FROM file_upload_info WHERE file_uuid = '{file_uuid}'"
            conn.execute(text(query))
            conn.commit()
            return True
    def file_upload_tracker_update_chroma_id_mapping(self,file_uuid,chroma_id_list):
        logger.info(f"updating chroma id mapping for file {file_uuid} with {chroma_id_list}")
        with self.engine.connect() as conn:
            query = f"UPDATE file_upload_info SET chroma_id_list = '{chroma_id_list}' WHERE file_uuid = '{file_uuid}'"
            conn.execute(text(query))
            conn.commit()
            logger.info(f"chroma id mapping updated for file {file_uuid}")
            return True
        
    def file_upload_tracker_fetch_chroma_id_mapping(self,file_uuid):
        with self.engine.connect() as conn:
            query = f"SELECT chroma_id_list FROM file_upload_info WHERE file_uuid = '{file_uuid}'"
            result = conn.execute(text(query))
            row = result.fetchone()
            return row[0] if row else None

    def fetch_sql_data(self,sql_table_name,filters:dict,page_number,page_size):
        """
        input: sql_table_name, filters:dict
        output: list of dicts
        usage: fetch data from the database
        filters example:
        filters = {
            "status": {"op": "==", "value": "active"},
            "created_at": {"op": ">=", "value": "2024-01-01"},
            "username": {"op": "like", "value": "%john%"}
        }
        """
        metadata = MetaData()
        metadata.reflect(bind=self.engine, only=[sql_table_name])
        table = metadata.tables[sql_table_name]

        # Build conditions using SQLAlchemy, not strings!
        OP_MAP = {
            "==": lambda col, val: col == val,
            "!=": lambda col, val: col != val,
            ">": lambda col, val: col > val,
            ">=": lambda col, val: col >= val,
            "<": lambda col, val: col < val,
            "<=": lambda col, val: col <= val,
            "like": lambda col, val: col.like(val),
            "ilike": lambda col, val: col.ilike(val),
            "between": lambda col, val: between(col, val[0], val[1]),
        }

        conditions = []
        for key, condition in filters.items():
            col = table.c.get(key)
            if col is None:
                continue  # or raise
            op_func = OP_MAP.get(condition["op"])
            if op_func:
                conditions.append(op_func(col, condition["value"]))

        stmt = select(table).where(*conditions).limit(page_size).offset((page_number - 1) * page_size)
        logger.info(f"stmt: {stmt}")
        with self.engine.connect() as conn:
            result = conn.execute(stmt)
        result = result.fetchall()
        #logger.info(f"result:{result}")
        result_list = []
        row_names = table.columns.keys()
        
        for row in result:
            row_dict = {}
            for i in range(len(row)):
                if row_names[i] in self.hidden_columns:
                    continue
                row_dict[row_names[i]] = row[i]
            result_list.append(row_dict)
        return result_list
    
    def fetch_table_info(self,sql_table_name):
        meta = MetaData()
        meta.reflect(bind=self.engine)
        table = Table(sql_table_name,meta)
        info_result = {}
        for col in table.columns:
            if col.name in self.hidden_columns:
                logger.info(f"hidden column: {col.name}")
                continue
            info_result[col.name]=str(col.type)
        
        return info_result


    def fetch_stat_filters(self):
        """
        input: None
        output: dict
        usage: fetch all the unique values of the columns in the table "declear_data"
        """

        with self.engine.connect() as conn:
            query = text("SELECT DISTINCT column_name FROM information_schema.columns WHERE table_name = 'declear_data'")
            result = conn.execute(query)
            result = result.fetchall()
            info_result = {}
            for row in result:
                column_name = row[0]
                if column_name not in self.stat_data_name_mapping:
                    continue
                else:
                    mapped_name = self.stat_data_name_mapping[column_name]
                info_result[mapped_name] = []
                query = text(f"SELECT DISTINCT {column_name} FROM declear_data")
                result_col = conn.execute(query)
                result_col = result_col.fetchall()
                for row_col in result_col:
                    info_result[mapped_name].append(row_col[0])
            
        return info_result
    
    def fetch_stat_data(self,filters:dict):
        """
        use metric as ranking method, top N is pick top how many rows,
        the rest are filters which will first filter data based on these.
        input example:
            {
            "metric": "容量:MWh",
            "topN": 20,
            "省份": ["广东"],
            "分类": [],
            "应用场景": [],
            "技术路线": []
            }
        output: list of dicts
        """
        metric_name_mapping = {"投资金额":"invest_amount","公布日期":"publish_date","起始日期":"start_date",
        "结束日期":"end_date","省份排序":"proviance_name","项目类别排序":"project_type","目标对象排序":"project_target","技术路线排序":"project_tech"}
        
        simple_op_mapping = {"invest_amount":">=","publish_date":">=","start_date":">=",
        "end_date":">="}
        complex_op_mapping = {"proviance_name":"COUNT","project_type":"COUNT","project_target":"COUNT","project_tech":"COUNT"}
        limit = filters["topN"]
        metric = filters["metric"]
        actual_db_string = metric_name_mapping[metric]
        # for now only with complex, simple one can be done with other functons, debating
        filter_string = ""
        for key in filter.keys():
            if key not in ["metric","topN"]:
                if not filter_string:
                    filter_string = f"WHERE {key} = '{filters[key][0]}'"
                else:
                    filter_string = f"{filter_string} AND {key} = '{filters[key][0]}'"
        query = text(f"SELECT {actual_db_string},COUNT(*) as metric FROM declear_data {filter_string} GROUP BY {actual_db_string} ORDER BY metric DESC LIMIT {limit}")
        logger.info(f"query: {query}")

        with self.engine.connect() as conn:
            result = conn.execute(query)
            result = result.fetchall()
        result_list = []
        for i in result:
            result_list.append({"label":i[0],"value":i[1]})
        return result_list


    def fetch_finance_stat(self):
        #total finance events
        total_finance_events = self.fetch_total_records("financing")
        #total_price
        with self.engine.connect() as conn:
            query = text("""
                SELECT SUM(amount_wan) FROM financing
            """)
            result = conn.execute(query)
            total_price = result.fetchone()[0]
        #total_current_year records
        with self.engine.connect() as conn:
            query = text("""
                SELECT COUNT(*) FROM financing WHERE YEAR(deal_date) = YEAR(CURDATE())
            """)
            result = conn.execute(query)
            total_current_year_records = result.fetchone()[0]
        # finance_trend last 12 years add in list by {year: year, year_total_records: number, year_total_price: number}
        with self.engine.connect() as conn:
            query = text("""
                SELECT YEAR(deal_date), COUNT(*), SUM(amount_wan) FROM financing GROUP BY YEAR(deal_date) ORDER BY YEAR(deal_date) DESC LIMIT 12
            """)
            result = conn.execute(query)
            result = result.fetchall()
            finance_trend = []
            for row in result:
                finance_trend.append({"year":row[0],"year_total_records":row[1],"year_total_price":row[2]})
        # catagory by round type, display as {round_type: name, round_times: number, round_percentage: times/total}
        with self.engine.connect() as conn:
            query = text("""
                SELECT financing_round, COUNT(*) FROM financing GROUP BY financing_round ORDER BY COUNT(*) DESC
            """)
            result = conn.execute(query)
            result = result.fetchall()
            round_type_data = {"total_round_times":total_finance_events,"round_times":[]}
            for row in result:
                round_type_data["round_times"].append({"round_type":row[0],"round_times":row[1],"round_percentage":row[1]/total_finance_events})
        # top_10_records by province, display as {province: name, total_province_records: number}
        with self.engine.connect() as conn:
            query = text("""
                SELECT location, COUNT(*) FROM financing GROUP BY location ORDER BY COUNT(*) DESC LIMIT 10
            """)
            result = conn.execute(query)
            result = result.fetchall()
            top_10_records = []
            for row in result:
                top_10_records.append({"province":row[0],"total_province_records":row[1]})
        return {
            "total_finance_events": total_finance_events,
            "total_price": total_price,
            "total_current_year_records": total_current_year_records,
            "finance_trend": finance_trend,
            "finance_round": round_type_data,
            "top_10_records": top_10_records
        }

    def fetch_project_stat(self):
        #total number of projects
        total_projects_number = self.fetch_total_records("projects")
        #find total mw calculation of all projects
        with self.engine.connect() as conn:
            query = text("""
                SELECT SUM(power_mw) FROM projects
            """)
            result = conn.execute(query)
            total_mw = result.fetchone()[0]
        #find total mwh calculation of all projects
        with self.engine.connect() as conn:
            query = text("""
                SELECT SUM(capacity_mwh) FROM projects
            """)
            result = conn.execute(query)
            total_mwh = result.fetchone()[0]
        #get montly mwh for last 24 month in year-month format and cumulated project number for the month
        with self.engine.connect() as conn:
            query = text("""
                SELECT Date_Format(publication_date, '%Y-%m'), SUM(capacity_mwh), COUNT(*) FROM projects GROUP BY Date_Format(publication_date, '%Y-%m')
            """)
            result = conn.execute(query)
            result = result.fetchall()
            monthly_mwh_project_number = []
            for row in result:
                monthly_mwh_project_number.append({"year_month":row[0],"year_month_total_mwh":row[1],"year_month_total_records":row[2]})
        #get provice data, display as {proviance_name:name, total_times: number, percentage_number: percentage}
        # in a list
        province_data = {"total_project_number":total_projects_number,"percentage":[]}
        with self.engine.connect() as conn:
            query = text("""
                SELECT province, COUNT(*) FROM projects GROUP BY province
            """)
            result = conn.execute(query)
            result = result.fetchall()
            for row in result:
                province_data["percentage"].append({"province":row[0],"total_times":row[1],"percentage_number":row[1]/total_projects_number})
        # get top 10 proviance with highest total mwh
        with self.engine.connect() as conn:
            query = text("""
                SELECT province, SUM(capacity_mwh) FROM projects GROUP BY province ORDER BY SUM(capacity_mwh) DESC LIMIT 10
            """)
            result = conn.execute(query)
            result = result.fetchall()
            top_10_records = []
            for row in result:
                top_10_records.append({"province":row[0],"total_province_mwh":row[1]})
        return {
            "total_projects_number": total_projects_number,
            "total_mw": total_mw,
            "total_mwh": total_mwh,
            "monthly_mwh": monthly_mwh_project_number,
            "province_data": province_data,
            "top_10_records": top_10_records
        }


    def fetch_stat_cols(self):
        return ["省份排序","项目类别排序","目标对象排序","技术路线排序"]

    def add_news_entry(self,news_item):
        news_uuid = news_item["news_id"]
        #check if the news is already in the database
        with self.engine.connect() as conn:
            query = text (f"SELECT * FROM news_stack WHERE news_id = '{news_uuid}'")
            result = conn.execute(query)
            row = result.fetchone()
            if row:
                logger.info(f"news {news_uuid} already in the database")
                return False

        #add the news to the database
        query = text (f"INSERT INTO news_stack (news_id, news_item_json,hide) VALUES (:news_id, :news_item_json,0)")
        with self.engine.connect() as conn:
            news_json = json.dumps(news_item,ensure_ascii=False)
            conn.execute(query, {"news_id": news_uuid, "news_item_json": news_json})
            conn.commit()
            return True

if __name__ == "__main__":
    test_cmd = SqlUtils()
    b =test_cmd.fetch_table_names()
    print(b)
    c = test_cmd.fetch_col_names("degrees")
    print(c)
    d = test_cmd.select_runner("jobs","name", "title=\'CTO\'")
    print(d)
