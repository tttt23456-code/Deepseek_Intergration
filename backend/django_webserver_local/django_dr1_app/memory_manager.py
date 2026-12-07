from collections import defaultdict
import uuid
from datetime import datetime
from typing import List, Dict, Any
from .db_action.db_table_reps import ChatMemory, SqlDBManager
from .db_action.alchemy_engine import SqlUtils
import json
from loguru import logger

class UserMemoryManager:
    """
    主要是用来添加记忆，与alchemy engine交互
    读取存储记忆在alchemy engine中直接进行，因为是每次启动自动获取不需要频繁交互所以没有在这个类中体现
    """
    def __init__(self):
        self.db_manager = SqlUtils()
        self.temp_memory = self.db_manager.fetch_short_term_memory()
        if self.temp_memory is not None:
            self.short_term_memory = self.temp_memory
        else:
            self.short_term_memory = {}
        self.temp_memory = self.db_manager.fetch_long_term_memory()
        if self.temp_memory is not None:
            self.long_term_memory = self.temp_memory
        else:
            self.long_term_memory = {}
        self.max_short_term_messages = 5
        
    def add_message(self, user_id, role: str, content: str, is_long_term: bool = False):
        # Add to short-term memory
        message = {"role": role, "content": content}
        if len(message["content"]) > 1000:
            message["content"] = message["content"][:1000]
            logger.warning(f"Message content is too long, truncated to 1000 characters: {message['content']}")
        if user_id not in self.short_term_memory:
            self.short_term_memory[user_id] = []
        if is_long_term:
            self.long_term_memory[user_id].append(message)
            self.db_manager.update_single_long_term_memory(user_id,message)
        else:
            self.short_term_memory[user_id].append(message)
            
            # Trim short-term memory if needed
            if len(self.short_term_memory[user_id]) > self.max_short_term_messages:
                self.short_term_memory[user_id] = self.short_term_memory[user_id][-self.max_short_term_messages:]
            json_value = json.dumps({"0":self.short_term_memory[user_id]},ensure_ascii=False)
            #logger.info(f"json_value: {json_value}")
            self.db_manager.update_single_short_term_memory(user_id,json_value)

    
    def alter_long_term_memory(self, user_id: int, updated_memory: dict):
        self.long_term_memory[user_id] = updated_memory
        self.db_manager.update_single_long_term_memory(user_id,updated_memory)
    
    def clear_short_term_memory(self, user_id: int):
        if user_id in self.short_term_memory:
            del self.short_term_memory[user_id]