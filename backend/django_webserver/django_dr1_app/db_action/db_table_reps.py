import os
from sqlalchemy import create_engine, Column, Integer, String, ForeignKey, UniqueConstraint, Table, DateTime, Boolean, text
from sqlalchemy.orm import relationship, sessionmaker, DeclarativeBase
from loguru import logger


class Base(DeclarativeBase):
    pass


user_group = Table("user_groups", Base.metadata,
                   Column("user_id"))


class User(Base):
    __tablename__ = "Users"

    uid = Column(Integer, primary_key=True, autoincrement=True)
    user_name = Column(String(100), unique=True, nullable=False)
    pwd = Column(String(200), unique=False, nullable=False)
    user_email = Column(String(200), unique=True, nullable=False)

    def __repr__(self):
        return f"<User(self.id), username='{self.user_name}')>"


# class Group(Base):
#     __tablename__ = "Groups"
#
#     id = Column(Integer, primary_key=True, autoincrement=True)
#     group_name = Column(String(50), unique=True, nullable=False)
#
#     users = relationship("User", secondary=user_group, back_populates="groups")
#
#     def __repr__(self):
#         return f"<Group(id={self.id},group_name='{self.group_name}'>"


class RAG(Base):
    __tablename__ = "rags"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), unique=True, nullable=False)

    def __repr__(self):
        return f"<RAG(id={self.id}, name='{self.name}')>"


class Mapping(Base):
    __tablename__ = "file_mapping"

    id = Column(Integer, primary_key=True, autoincrement=True)
    rag_id = Column(Integer, ForeignKey("rags.id"), nullable=False)
    file_path = Column(String(255), nullable=False)

    rag = relationship("RAG", backref="file_mappings")
    __table_args__ = (UniqueConstraint('rag_id',
                                       'file_path',
                                       name='_rag_file_uc'),)

    def __repr__(self):
        return f"<Mapping(id={self.id},rag_id={self.rag_id},path='{self.file_path}')>"


class ChatMemory(Base):
    __tablename__ = "chat_memories"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("Users.uid"), nullable=False)
    role = Column(String(50), nullable=False)  # system, user, or assistant
    content = Column(String(4096), nullable=False)
    timestamp = Column(DateTime, server_default=text('CURRENT_TIMESTAMP'))
    conversation_id = Column(String(36), nullable=False)  # UUID to group related messages
    is_important = Column(Boolean, default=False)  # Flag for important conversations

    user = relationship("User", backref="chat_memories")

    def __repr__(self):
        return f"<ChatMemory(user_id={self.user_id}, role='{self.role}', timestamp={self.timestamp})>"


class SqlDBManager:

    def __init__(self, port: str, host: str, db_provider, db_username,
                 db_password, db_name):
        self.db_url = f"{db_provider}://{db_username}:{db_password}@{host}:{port}/{db_name}"
        self.engine = create_engine(self.db_url, echo=True)

        self.session = sessionmaker(bind=self.engine)
        Base.metadata.create_all(self.engine)

    def get_session(self):
        return self.session

    def init_db(self):
        Base.metadata.create_all(self.engine)
        logger.info("Initiated DB and table")
