from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text
from sqlalchemy.orm import declarative_base, relationship
from pgvector.sqlalchemy import Vector
import datetime

Base = declarative_base()

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    full_name = Column(String)
    hashed_password = Column(String)
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc))

    # A user has many chat sessions
    chats = relationship("ChatSession", back_populates="user", cascade="all, delete-orphan")

class ChatSession(Base):
    __tablename__ = "chat_sessions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    title = Column(String, index=True, default="New Chat")
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc))

    user = relationship("User", back_populates="chats")
    messages = relationship("ChatMessage", back_populates="session", cascade="all, delete-orphan")

class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("chat_sessions.id"))
    sender = Column(String) # 'user' or 'ai' or 'system'
    text = Column(Text)
    citations_json = Column(Text, nullable=True) # JSON dumped citations
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc))

    session = relationship("ChatSession", back_populates="messages")

class QueryLog(Base):
    """
    Telemetry table: Captures every Q&A pair for future model training.
    Stores the raw query, the processed search query, FAISS context,
    the final AI answer, and user feedback (thumbs up/down).
    """
    __tablename__ = "query_logs"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("chat_sessions.id"), nullable=True)
    user_query = Column(Text)          # Original user question
    search_query = Column(Text)        # Query actually sent to FAISS (may be enriched/translated)
    retrieval_mode = Column(String, default="local_rag")  # 'local_rag' or 'web_search'
    retrieved_context = Column(Text)   # Raw context chunks injected into the LLM prompt
    ai_answer = Column(Text)           # Final generated answer
    feedback = Column(Integer, nullable=True)  # NULL=none, 1=thumbs up, 0=thumbs down
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc))

class LegalActSection(Base):
    """
    Holds the complete, verbatim legal text for Acts like BNS, IPC, CrPC, etc.
    """
    __tablename__ = "legal_act_sections"

    id = Column(Integer, primary_key=True, index=True)
    act_short = Column(String, index=True)             # e.g., "BNS", "CRPC"
    act_name = Column(String, index=True)              # e.g., "Bharatiya Nyaya Sanhita, 2023"
    section_number = Column(String, index=True)        # String to support acts like "498A"
    section_title = Column(Text)
    section_text = Column(Text)                        # The complete, verbatim law text
    embedding = Column(Vector(384))                    # AI Semantic Vector (384 dimensions)
    category = Column(String, index=True)              # e.g., "1. Criminal Laws"
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc))
