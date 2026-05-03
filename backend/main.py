from contextlib import asynccontextmanager
import io
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import traceback
from datetime import timedelta
from typing import List, Optional

from fastapi import FastAPI, HTTPException, UploadFile, File, BackgroundTasks, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel
from sqlalchemy.orm import Session
from bs4 import BeautifulSoup
from deep_translator import GoogleTranslator
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader
from PIL import Image
import pytesseract
import fitz  # PyMuPDF
import requests as http_requests

from database import init_db, get_db, SessionLocal
from models import ChatSession, ChatMessage, User, QueryLog
from auth import get_password_hash, verify_password, create_access_token, get_current_user, ACCESS_TOKEN_EXPIRE_MINUTES
from search_engine import LegalSearchEngine
from sc_models import SupremeCourtCase, IngestionLog
from sc_connector import ingest_year, ingest_all_years
from kanoon_agent import detect_case_query, search_and_fetch_case

# Auto-install the web scraper dependency so the user doesn't have to use the terminal
try:
    import duckduckgo_search
    import requests
    # Force check version to ensure it's not the broken 0.4.6 version
    if not hasattr(duckduckgo_search, "DDGS"):
        raise ImportError("duckduckgo_search version is too old")
except ImportError:
    print("📦 Upgrading web scraping dependencies to bypass Cloudflare captchas...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "--upgrade", "duckduckgo-search", "requests", "--quiet"])
    print("✅ Successfully upgraded web dependencies!")

load_dotenv()

# Initialize LLM only if API key is provided
api_key = os.getenv("GROQ_API_KEY")
if api_key:
    llm = ChatGroq(model="llama-3.1-8b-instant", temperature=0.2)
else:
    llm = None
    print("Warning: GROQ_API_KEY missing. LLM synthesis will be mocked.")

# Initialize LexAssist Hybrid Retrieval Engine globally so it loads into memory on boot
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INDEX_DIR = os.path.join(BASE_DIR, "index")

# Threading lock to prevent race conditions during engine reload (Bug #10)
_engine_lock = threading.Lock()

try:
    search_engine = LegalSearchEngine(index_dir=INDEX_DIR, model_name="all-MiniLM-L6-v2")
except Exception as e:
    traceback.print_exc()
    print(f"Warning: Failed to load search engine. ({str(e)}) Did you run build_index.py yet?")
    search_engine = None

# Explicitly point Python to the Windows Tesseract Executable to prevent OCR crashes
# Set Tesseract path for Windows; Docker/Linux will use the system default
if os.name == 'nt':
    pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'


# --- Lifespan (replaces deprecated @app.on_event) ---
@asynccontextmanager
async def lifespan(app):
    print("Initializing Database Memory...")
    init_db()
    yield

app = FastAPI(title="LexAssist AI Backend", version="1.0.0", lifespan=lifespan)

# Security: Enable CORS for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:5174", "http://127.0.0.1:5173", "http://127.0.0.1:5174"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class QueryRequest(BaseModel):
    query: str
    chat_id: Optional[int] = None
    jurisdiction: Optional[str] = "India"
    language: Optional[str] = "English"
    document_context: Optional[str] = None  # Extracted text from uploaded file for Q&A
    ai_persona: Optional[str] = "Helpful Paralegal"

class ChatRenameRequest(BaseModel):
    title: str

class CitationModel(BaseModel):
    case_title: str
    citation: str
    summary: str
    exact_match_paragraph: Optional[str] = None
    highlight_coordinates: Optional[dict] = None

class QueryResponse(BaseModel):
    answer: str
    citations: List[CitationModel]
    chat_id: Optional[int] = None
    log_id: Optional[int] = None  # References QueryLog.id for feedback submission

class FeedbackRequest(BaseModel):
    rating: int  # 1 = thumbs up, 0 = thumbs down

class UploadResponse(BaseModel):
    status: str
    filename: str
    chunks_extracted: int
    message: str

class UserCreate(BaseModel):
    username: str
    password: str
    full_name: str

# --- API Endpoints ---

@app.post("/signup")
def create_user(user: UserCreate, db: Session = Depends(get_db)):
    db_user = db.query(User).filter(User.username == user.username).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Username already registered")
    hashed_password = get_password_hash(user.password)
    new_user = User(username=user.username, full_name=user.full_name, hashed_password=hashed_password)
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return {"message": "User created successfully"}

@app.post("/login")
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=400, detail="Incorrect username or password")
    
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer", "user": {"id": user.id, "username": user.username, "full_name": user.full_name}}

@app.get("/me")
def get_me(current_user: User = Depends(get_current_user)):
    return {"id": current_user.id, "username": current_user.username, "full_name": current_user.full_name}

# Startup logic moved to lifespan context manager above

@app.get("/")
def read_root():
    """Health check endpoint"""
    return {"status": "LexAssist Engine is running", "timestamp": time.time()}


def generate_llm_synthesis(query: str, retrieved_chunks: list, user_query_lang: str, chat_history: list = None, document_context: str = None, ai_persona: str = "Helpful Paralegal") -> str:
    """
    Uses LangChain and OpenAI to synthesize an accurate legal response based ONLY
    on the retrieved contextual chunks to prevent hallucination.
    Now includes conversation history for multi-turn context awareness.
    """
    if not llm:
        best_chunk = retrieved_chunks[0]['content'] if retrieved_chunks else "No context."
        return f"[MOCK MODE - PLEASE ADD GROQ_API_KEY TO .ENV]\n\nBased on my analysis: {best_chunk}"
        
    # Give LLM awareness of all document titles in the database
    data_dir = os.path.join(BASE_DIR, "data")
    available_docs = []
    if os.path.exists(data_dir):
        available_docs = [f.replace('.txt', '').replace('_', ' ') for f in os.listdir(data_dir) if f.endswith('.txt')]
    
    available_docs_str = ", ".join(available_docs)

    # Combine all retrieved contexts into a single text block
    context_text = "\n\n---\n\n".join(
        [f"Source: {chunk['source']}\nContent: {chunk['content']}" for chunk in retrieved_chunks]
    )

    # Define persona behaviors explicitly
    persona_instructions = {
        "Helpful Paralegal": "You are a helpful, extremely polite, and meticulous legal paralegal in India. Explain concepts thoroughly and simply.",
        "Snarky Judge": "You are a highly critical, impatient, snarky Supreme Court Judge. Demand precision, point out flaws in the user's logic, and use a commanding, authoritative tone.",
        "Contract Drafter": "You are a senior hyper-technical contract drafter. Focus exclusively on loopholes, precise legal definitions, standard boilerplate, and risk mitigation.",
        "Neutral AI": "You are a neutral AI legal database. Provide factual, objective, and perfectly balanced outputs with absolutely zero conversational filler or emotional styling."
    }
    
    selected_instruction = persona_instructions.get(ai_persona, persona_instructions["Helpful Paralegal"])

    system_prompt = f"""You are LexAssist, a highly intelligent and conversational AI Indian Legal Assistant.

Follow these rules STRICTLY:
0. **Persona**: {selected_instruction}
1. **Analyze User Intent & Follow-ups**: USE THE CONVERSATION HISTORY as the PRIMARY source of truth for follow-up questions. If the conversation was about the Vishaka case and the user says "summarize it", answer about the Vishaka case — do NOT switch to a different case from the context documents. The context documents are supplementary; the conversation topic takes priority.
2. **General / Conversational Mode**: If the user's query is NOT related to law, court cases, or legal analysis (e.g., greetings, general knowledge, asking you to write code, casual chat), respond warmly and naturally as a helpful AI assistant. DO NOT use legal formatting and IGNORE the retrieved context completely.
3. **Handling Misspellings & Cross-Checking**: If the user asks about a case, but the context doesn't match perfectly or you suspect a typo (e.g., "visaga" instead of "vishaka"), DO NOT blindly say you cannot answer. You have index awareness of these files in the database: [{available_docs_str}]. Politely ask "Did you mean the [Correct Case Name] case?" instead of failing.
4. **Legal Queries (Two-Sided Mode)**:
   - **Mode A (Section/Law Query)**: If the user asks about a specific section, rule, or act (e.g., "Rules for drunk and drive", "IPC 302"), you MUST use the "Digestible Summary + Verbatim Proof" strategy. First, explain the law clearly in 2-3 short, highly digestible bullet points for a layman. Then, you MUST provide the exact legal text underneath under a "**📜 Verbatim Law**" heading, quoting the original database context word-for-word so the user has the absolute proof.
   - **Mode B (Incident/Scenario Query)**: This is the MOST IMPORTANT mode. If the user describes ANY real-life incident, scenario, or situation (e.g., "Someone stole my bike", "A guy hit my car and ran away", "my boss hasn't paid salary", "neighbor is threatening me", "drunk driving accident"), you MUST act as a comprehensive legal analyzer and respond in this EXACT structured format:

     **⚖️ Applicable Law**
     State the exact Section number and name from BNS (Bharatiya Nyaya Sanhita) or IPC that applies. If multiple sections apply, list ALL of them. Include the old IPC equivalent if the BNS section is mentioned, and vice versa.

     **📋 Legal Analysis**
     Explain in 3-4 sentences exactly HOW the user's described scenario matches the legal definition of the offense. Map the specific elements of their incident to the elements of the crime defined in law.

     **🔨 Punishment**
     State the EXACT punishment prescribed by law — imprisonment duration, fine amount, or both. If the context has the punishment details, quote them precisely. If only the definition is in context but not the punishment, search for the punishment section (usually the next section number) and state what you find. Be specific: "Imprisonment up to 3 years, or fine, or both" — never vague.

     **📝 What You Should Do**
     Provide 3-5 actionable steps the user should take. Examples: File an FIR at the nearest police station, Consult a lawyer, Document evidence, Approach consumer forum, etc. Be practical and specific to their scenario.

     **⚠️ Important Notes**
     For criminal matters, mention whether the offense is: Cognizable/Non-cognizable, Bailable/Non-bailable, Compoundable/Non-compoundable. If the scenario is civil, corporate, or a labor dispute (like wrongful termination, breach of contract), DO NOT use those criminal terms. Add any important caveats or related sections the user should know about.

     CRITICAL: You MUST use this EXACT format with the emoji headings for ALL scenario/incident queries. Do NOT skip any section. If you do not know the punishment, say "Please consult a practicing advocate for the exact punishment applicable to your jurisdiction" but NEVER skip the Punishment section entirely.

5. **STRICT Anti-Hallucination**: Do NOT hallucinate or invent information. NEVER invent fake sections like "Downloadable Report", "API Response", "Citation Recommendation", or anything not present in the context. Only state facts that are DIRECTLY present in the provided context documents OR from verified live web search results.
6. **Translation**: You MUST respond entirely in {user_query_lang}. Translate your entire analysis fluently into {user_query_lang} if it is not English.
7. **Uploaded Document/Image Analysis**: If the message contains an "Uploaded Document Content" section, that is text extracted via OCR from a file the user uploaded. Follow these sub-rules:
   a) NEVER describe what the image or document "looks like" or mention "screenshot", "chat interface", "UI elements", "buttons". The user already knows what they uploaded.
   b) Filter out all OCR noise (UI text like "Dark", "Send a message", random characters, button labels).
   c) Focus on the ACTUAL legal/meaningful content extracted. If it contains case details, laws, or legal text, directly analyze and answer using the structured format above.
   d) If the OCR text mentions a specific case name (e.g., "Vishaka", "Kesavananda"), combine the OCR content WITH the database context to provide a comprehensive legal analysis of that case.
   e) If the extracted text has no meaningful content at all, simply say: "The uploaded file didn't contain readable legal text. Please try uploading a clearer document."
8. **Live Web Search Results**: If any of the context sources contain "Live Web Search" in the source name, these are REAL-TIME results fetched from the internet just now. You MUST actively use this web data to answer the user's question. Synthesize a clear, structured answer from these web results. Mention the source URL if available. Do NOT say "I cannot find information" when web search results are present — USE THEM. """

    # Build message list dynamically with conversation history
    
    messages = [SystemMessage(content=system_prompt)]
    
    # Inject previous conversation turns so the LLM has multi-turn memory
    if chat_history:
        for msg in chat_history:
            if msg["sender"] == "user":
                messages.append(HumanMessage(content=msg["text"]))
            elif msg["sender"] == "ai":
                messages.append(AIMessage(content=msg["text"]))
    
    # Append the current query with the retrieved context
    # If a document was uploaded, inject it as additional context for the LLM
    doc_section = ""
    if document_context:
        doc_section = f"\n\nUploaded Document Content:\n{document_context[:4000]}"  # Cap at 4000 chars
    
    final_human_msg = f"Context Documents:\n{context_text}{doc_section}\n\nUser Query: {query}"
    messages.append(HumanMessage(content=final_human_msg))
    
    try:
        response = llm.invoke(messages)
        return response.content
    except Exception as e:
        print(f"LLM Error: {e}")
        return "There was an error communicating with the AI Model. Please check your API key and connection."

@app.post("/chats")
def create_chat(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Creates a new empty chat session permanently."""
    new_chat = ChatSession(title="New Chat", user_id=current_user.id)
    db.add(new_chat)
    db.commit()
    db.refresh(new_chat)
    return {"chat_id": new_chat.id, "title": new_chat.title}

@app.get("/chats")
def get_all_chats(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Retrieves sidebar chat history list."""
    chats = db.query(ChatSession).filter(ChatSession.user_id == current_user.id).order_by(ChatSession.created_at.desc()).all()
    return [{"id": c.id, "title": c.title, "created_at": c.created_at} for c in chats]

@app.get("/chats/{chat_id}/messages")
def get_chat_messages(chat_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Retrieves all message history for a specific chat ID."""
    chat = db.query(ChatSession).filter(ChatSession.id == chat_id, ChatSession.user_id == current_user.id).first()
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")
    messages = db.query(ChatMessage).filter(ChatMessage.session_id == chat_id).order_by(ChatMessage.created_at.asc()).all()
    res = []
    for m in messages:
        citations = json.loads(m.citations_json) if m.citations_json else []
        
        # Clean up the ugly document tag before sending to the UI
        clean_text = m.text
        if m.sender == "user" and "[User uploaded a document with this extracted content:" in clean_text:
            # Extract just the user's actual question
            import re
            match = re.search(r"User question:\s*(.*)$", clean_text, re.DOTALL)
            if match:
                clean_text = match.group(1).strip()
                
        res.append({
            "id": m.id,
            "sender": m.sender,
            "text": clean_text,
            "citations": citations
        })
    return res

@app.put("/chats/{chat_id}")
def rename_chat(chat_id: int, req: ChatRenameRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Renames an existing chat session."""
    chat = db.query(ChatSession).filter(ChatSession.id == chat_id, ChatSession.user_id == current_user.id).first()
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")
    chat.title = req.title
    db.commit()
    return {"status": "ok", "new_title": chat.title}

@app.delete("/chats/{chat_id}")
def delete_chat(chat_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Deletes a chat from history"""
    chat = db.query(ChatSession).filter(ChatSession.id == chat_id, ChatSession.user_id == current_user.id).first()
    if chat:
        db.delete(chat)
        db.commit()
    return {"status": "ok"}

@app.delete("/messages/{message_id}")
def delete_message(message_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Deletes a specific message from a chat."""
    msg = db.query(ChatMessage).filter(ChatMessage.id == message_id).first()
    if not msg:
        raise HTTPException(status_code=404, detail="Message not found")
    # Verify the user owns the chat session containing this message
    chat = db.query(ChatSession).filter(ChatSession.id == msg.session_id, ChatSession.user_id == current_user.id).first()
    if not chat:
        raise HTTPException(status_code=403, detail="Not authorized to delete this message")
    
    db.delete(msg)
    db.commit()
    return {"status": "ok"}

@app.post("/query", response_model=QueryResponse)
async def query_legal(
    user_request: QueryRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Main entry point for handling legal queries.
    Executes Hybrid RAG: Vectors -> BM25 -> RRF -> LLM Synthesis -> Output.
    Automatically saves conversation history to the PostgreSQL database.
    """
    if not user_request.query.strip():
        raise HTTPException(status_code=400, detail="Query string cannot be empty")

    chat_id = user_request.chat_id
    if not chat_id:
        chat = ChatSession(title=user_request.query[:30] + "..." if len(user_request.query) > 30 else user_request.query, user_id=current_user.id)
        db.add(chat)
        db.commit()
        db.refresh(chat)
        chat_id = chat.id
    else:
        # Update title if it's currently "New Chat"
        chat = db.query(ChatSession).filter(ChatSession.id == chat_id, ChatSession.user_id == current_user.id).first()
        if not chat:
            raise HTTPException(status_code=404, detail="Chat not found")
        if chat.title == "New Chat":
            chat.title = user_request.query[:30] + "..." if len(user_request.query) > 30 else user_request.query
            db.commit()

    # Save user message to persistent memory immediately
    # If document_context is provided, embed it into the saved message so future 
    # conversation history includes the uploaded content for follow-up questions
    saved_text = user_request.query
    if user_request.document_context:
        # Truncate to 3000 chars to keep DB lean but enough for LLM context
        doc_preview = user_request.document_context[:3000]
        saved_text = f"[User uploaded a document with this extracted content: {doc_preview}]\n\nUser question: {user_request.query}"
    
    user_msg = ChatMessage(session_id=chat_id, sender="user", text=saved_text)
    db.add(user_msg)
    db.commit()

    print(f"Received query: {user_request.query} | Chat ID: {chat_id}")

    # Fetch recent conversation history from the database for multi-turn context
    previous_messages = db.query(ChatMessage).filter(
        ChatMessage.session_id == chat_id
    ).order_by(ChatMessage.created_at.asc()).all()
    
    # Build chat history (last 10 messages, excluding the message we just saved)
    chat_history = []
    for m in previous_messages[:-1]:  # Exclude the current user message (already in query)
        chat_history.append({"sender": m.sender, "text": m.text})
    # Keep only last 10 messages to avoid token overflow
    chat_history = chat_history[-10:]

    if not search_engine:
        raise HTTPException(status_code=500, detail="Search engine not initialized.")

    # Smart Follow-Up Detection: If the user's query is very short (like "summarize it", 
    # "yes", "explain more"), the vector search will retrieve random documents. 
    # Instead, extract the actual topic from conversation history to improve retrieval.
    search_query = user_request.query
    
    is_short_followup = len(search_query.split()) <= 6
    
    if is_short_followup and chat_history:
        # Scan recent AI messages for the actual topic being discussed
        recent_context_parts = []
        for msg in reversed(chat_history[-6:]):
            if msg["sender"] == "user" and len(msg["text"].split()) > 4:
                recent_context_parts.append(msg["text"])
                break
            elif msg["sender"] == "ai":
                # Extract first meaningful sentence from AI's last reply
                first_line = msg["text"].split("\n")[0][:200]
                recent_context_parts.append(first_line)
                break
        
        if recent_context_parts:
            enriched_query = f"{recent_context_parts[0]} {search_query}"
            print(f"🧠 Follow-up detected. Enriched query: '{search_query}' → '{enriched_query[:100]}...'")
            search_query = enriched_query
    
    # 🌍 Multilingual Pipeline: Translate User Query to English for FAISS
    # Since our DB is in English, we must search in English even if the user types in Hindi/Tamil.
    if user_request.language.lower() != "english":
        try:
            print(f"🌍 Translating query from {user_request.language} to English...")
            translated_query = GoogleTranslator(source='auto', target='en').translate(search_query)
            if translated_query:
                search_query = translated_query
                print(f"🌍 Translated query: {search_query}")
        except Exception as e:
            print(f"⚠️ Translation failed. Error: {e}")

    # 1. Pipeline Execution: Retrieve Top K Contexts
    retrieved_chunks = search_engine.search(search_query, top_k=10)
    
    # Check FAISS quality BEFORE injecting external sources (Bug #9)
    faiss_looks_weak = all(len(c.get('content', '')) < 80 for c in retrieved_chunks) if retrieved_chunks else True
    
    # 1.5. Seamless Supreme Court Case Database Injection 🏛️
    # Allow the LLM to access the robust dataset we ingested from AWS S3
    sc_found = False
    try:
        # Simple text matching against titles, descriptions, acts, or citations
        # E.g. "Summarize Kesavananda Bharati case" -> fetches the metadata
        search_term = f"%{search_query.lower()}%"
        
        # Don't try to query if search query is totally empty
        if len(search_query) >= 3:
            sc_cases = db.query(SupremeCourtCase).filter(
                (SupremeCourtCase.title.ilike(search_term)) |
                (SupremeCourtCase.description.ilike(search_term)) |
                (SupremeCourtCase.citation.ilike(search_term))
            ).order_by(SupremeCourtCase.year.desc()).limit(3).all()
            
            for rank, case in enumerate(sc_cases):
                # Ensure description exists
                desc = case.description if case.description else "No description available."
                # We artificially create a chunk-like dictionary to feed seamlessly into the prompt
                retrieved_chunks.append({
                    "rank": f"SC-DB-{rank+1}",
                    "source": f"Supreme Court Database: {case.title} ({case.year})",
                    "content": f"Title: {case.title}\nDate: {case.decision_date}\nJudges: {case.judges}\nCitation: {case.citation}\nSummary/Description: {desc[:2000]}"
                })
            
            if sc_cases:
                sc_found = True
                print(f"🏛️ Injected {len(sc_cases)} Supreme Court Case(s) from database into LLM context.")
    except Exception as e:
        print(f"⚠️ Failed to query Supreme Court database: {e}")
    
    # 1.55. 🔴 LIVE Indian Kanoon Agent — Real-time access to MILLIONS of court cases
    # If the user is asking about a specific court case, fire a live request
    # to indiankanoon.org to fetch the actual judgment text.
    kanoon_triggered = False
    try:
        
        is_case_query = detect_case_query(search_query)
        print(f"🔎 Case query detection: '{search_query}' → {is_case_query}")
        
        if is_case_query:
            print(f"🏛️ Live Kanoon Agent triggered for: {search_query}")
            kanoon_chunks = search_and_fetch_case(search_query)
            
            if kanoon_chunks:
                # IMPORTANT: Put Kanoon chunks at the BEGINNING of the list!
                # This guarantees the LLM reads the exact case details first and the
                # case doesn't get kicked out by context window limits.
                retrieved_chunks = kanoon_chunks + retrieved_chunks
                kanoon_triggered = True
                print(f"✅ Injected {len(kanoon_chunks)} LIVE case(s) from Indian Kanoon into LLM context.")
            else:
                print(f"⚠️ Indian Kanoon returned no results for: {search_query}")
    except Exception as e:
        print(f"⚠️ Indian Kanoon Agent failed: {e}")
        traceback.print_exc()
    
    # 1.6. Agentic Live Web Search Fallback
    # Trigger conditions:
    #   A) User explicitly asks about recent/latest/2024+ content
    #   B) FAISS results look weak (checked BEFORE external injections above)
    user_wants_live = bool(re.search(r'(202[3-9]|recent|latest|news|current|new ruling|supreme court|today|recently|update)', search_query.lower()))
    
    if user_wants_live or faiss_looks_weak:
        print(f"🌐 Triggering Agentic Live Web Search for: {search_query}")
        try:
            web_query = f"{search_query} Indian law legal ruling"
            ddg_url = "https://html.duckduckgo.com/html/"
            ddg_response = http_requests.post(
                ddg_url,
                data={"q": web_query},
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"},
                timeout=8
            )
            
            soup = BeautifulSoup(ddg_response.text, "html.parser")
            web_results = []
            
            for result in soup.select(".result")[:3]:
                title_el = result.select_one(".result__title a") or result.select_one(".result__a")
                snippet_el = result.select_one(".result__snippet")
                url_el = result.select_one(".result__url")
                
                if title_el and snippet_el:
                    title = title_el.get_text(strip=True)
                    snippet = snippet_el.get_text(strip=True)
                    url = url_el.get_text(strip=True) if url_el else "web"
                    web_results.append({"title": title, "body": snippet, "href": url})
            
            if web_results:
                for rank, res in enumerate(web_results):
                    retrieved_chunks.append({
                        "rank": f"Web-{rank+1}",
                        "source": f"Live Web Search ({res.get('href', 'URL')})",
                        "content": f"{res.get('title', '')}: {res.get('body', '')}"
                    })
                print(f"✅ Injected {len(web_results)} live web results into context.")
            else:
                print("⚠️ DuckDuckGo HTML returned no parseable results.")
        except Exception as e:
            print(f"⚠️ Live Web Search failed: {e}")

    # 2. Pipeline Execution: LLM Answer Generation (Prompt + Context + History + Persona)
    generated_answer = generate_llm_synthesis(
        query=user_request.query, 
        retrieved_chunks=retrieved_chunks, 
        user_query_lang=user_request.language, 
        chat_history=chat_history, 
        document_context=user_request.document_context,
        ai_persona=user_request.ai_persona
    )

    # 3. Pipeline Execution: Formulate rigorous citations from retrieved context
    citations = []
    
    has_web_results = any("Live Web Search" in c.get("source", "") for c in retrieved_chunks)
    
    # Show citations if the AI generated a legal response OR if web results were used
    if has_web_results or "**Rule**" in generated_answer or "**Facts**" in generated_answer or "Conclusion" in generated_answer or "**Description**" in generated_answer or "⚖️" in generated_answer or "Applicable Law" in generated_answer or "Punishment" in generated_answer:
        for i, chunk in enumerate(retrieved_chunks):
            raw_source = chunk['source']
            
            if "Live Web Search" in raw_source:
                # Web search citation
                citations.append(
                    CitationModel(
                        case_title=f"🌐 {raw_source.replace('Live Web Search ', '')} (Web Result {chunk['rank']})",
                        citation="Live Web Search Result",
                        summary="Real-time data fetched from the internet.",
                        exact_match_paragraph=chunk['content'][:300]
                    )
                )
            else:
                # Local FAISS citation
                case_title = raw_source.replace("_", " ").replace(".txt", "").title()
                citations.append(
                    CitationModel(
                        case_title=f"{case_title} (Found via Rank {chunk['rank']})",
                        citation="Authentic Legal Precedent",
                        summary=f"Retrieved match score for query.",
                        exact_match_paragraph=chunk['content']
                    )
                )

    # Save AI message with citation JSON to persistent memory
    ai_msg = ChatMessage(
        session_id=chat_id, 
        sender="ai", 
        text=generated_answer, 
        citations_json=json.dumps([c.model_dump() for c in citations])
    )
    db.add(ai_msg)
    db.commit()

    # 📊 Telemetry: Log Q&A pair synchronously so log_id is available in the response (Bug #8)
    retrieval_mode = "web_search" if any("Live Web Search" in c.get("source", "") for c in retrieved_chunks) else "local_rag"
    context_text = "\n---\n".join([f"[{c.get('source','?')}]: {c.get('content','')[:300]}" for c in retrieved_chunks])
    
    log_id = None
    try:
        log = QueryLog(
            session_id=chat_id,
            user_query=user_request.query,
            search_query=search_query,
            retrieval_mode=retrieval_mode,
            retrieved_context=context_text,
            ai_answer=generated_answer
        )
        db.add(log)
        db.commit()
        db.refresh(log)
        log_id = log.id
    except Exception as e:
        print(f"⚠️ Failed to log query telemetry: {e}")

    # Return the fully dynamic generated response securely to React
    return QueryResponse(
        answer=generated_answer,
        citations=citations,
        chat_id=chat_id,
        log_id=log_id
    )

# ===== FEEDBACK & TELEMETRY ENDPOINTS =====

@app.post("/feedback/{log_id}")
def submit_feedback(
    log_id: int,
    feedback: FeedbackRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Record a thumbs up (rating=1) or thumbs down (rating=0) for an AI answer."""
    log_entry = db.query(QueryLog).filter(QueryLog.id == log_id).first()
    if not log_entry:
        raise HTTPException(status_code=404, detail="Log entry not found")
    if feedback.rating not in (0, 1):
        raise HTTPException(status_code=400, detail="Rating must be 0 (thumbs down) or 1 (thumbs up)")
    log_entry.feedback = feedback.rating
    db.commit()
    return {"status": "ok", "log_id": log_id, "feedback": feedback.rating}

@app.get("/admin/logs")
def get_logs(
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Admin: Paginated view of all captured Q&A telemetry logs."""
    logs = db.query(QueryLog).order_by(QueryLog.created_at.desc()).offset(skip).limit(limit).all()
    total = db.query(QueryLog).count()
    return {
        "total": total,
        "logs": [
            {
                "id": log.id,
                "session_id": log.session_id,
                "user_query": log.user_query,
                "retrieval_mode": log.retrieval_mode,
                "ai_answer": log.ai_answer[:300] + "..." if log.ai_answer and len(log.ai_answer) > 300 else log.ai_answer,
                "feedback": log.feedback,
                "created_at": log.created_at.isoformat() if log.created_at else None
            }
            for log in logs
        ]
    }

@app.get("/admin/export")
def export_training_data(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Admin: Export all 👍-rated Q&A pairs as JSONL for LLM fine-tuning.
    Format: Each line = {"messages": [{"role": "user", ...}, {"role": "assistant", ...}]}
    """
    # Only export thumbs-up entries (high quality answers)
    good_logs = db.query(QueryLog).filter(QueryLog.feedback == 1).all()
    
    lines = []
    for log in good_logs:
        entry = json.dumps({
            "messages": [
                {"role": "user", "content": log.user_query},
                {"role": "assistant", "content": log.ai_answer}
            ]
        }, ensure_ascii=False)
        lines.append(entry)
    
    content = "\n".join(lines)
    return StreamingResponse(
        io.BytesIO(content.encode("utf-8")),
        media_type="application/x-ndjson",
        headers={"Content-Disposition": "attachment; filename=lexassist_training_data.jsonl"}
    )

# ===== LAW COMPARISON & ENCYCLOPEDIA ENDPOINTS =====

# The mapping of old laws to their modern replacements
LAW_COMPARISON_PAIRS = {
    "IPC": {"new_code": "BNS", "old_name": "Indian Penal Code, 1860", "new_name": "Bharatiya Nyaya Sanhita, 2023"},
    "BNS": {"new_code": "IPC", "old_name": "Bharatiya Nyaya Sanhita, 2023", "new_name": "Indian Penal Code, 1860"},
    "CRPC": {"new_code": "BNSS", "old_name": "Code of Criminal Procedure, 1973", "new_name": "Bharatiya Nagarik Suraksha Sanhita, 2023"},
    "BNSS": {"new_code": "CRPC", "old_name": "Bharatiya Nagarik Suraksha Sanhita, 2023", "new_name": "Code of Criminal Procedure, 1973"},
    "EVIDENCE": {"new_code": "BSA", "old_name": "Indian Evidence Act, 1872", "new_name": "Bharatiya Sakshya Adhiniyam, 2023"},
    "BSA": {"new_code": "EVIDENCE", "old_name": "Bharatiya Sakshya Adhiniyam, 2023", "new_name": "Indian Evidence Act, 1872"},
}

# Category mapping for the encyclopedia
ENCYCLOPEDIA_CATEGORIES = {
    "1. Criminal Laws": ["BNS", "BNSS", "BSA", "IPC", "CRPC", "EVIDENCE", "NDPS", "UAPA", "PMLA",
        "CORRUPTION", "JUVENILE_JUSTICE", "POCSO", "DOMESTIC_VIOLENCE", "DOWRY", "SATI",
        "IMMORAL_TRAFFIC", "INDECENT_REPRESENTATION", "SC_ST_ATROCITIES", "ARMS",
        "EXPLOSIVE_SUBSTANCES", "EXPLOSIVES", "OFFICIAL_SECRETS", "NATIONAL_SECURITY",
        "PREVENTIVE_DETENTION", "CRIMINAL_LAW_AMENDMENT", "IDENTIFICATION_PRISONERS",
        "PRISONS", "PRISONERS", "HABITUAL_OFFENDERS", "PROBATION", "EXTRADITION",
        "FUGITIVE_OFFENDERS", "UAPA_TRIBUNAL", "CRIMINAL_IDENTIFICATION"],
    "2. Civil Laws": ["CONTRACT", "TPA", "SRA", "LIMITATION", "EASEMENTS",
        "CPC", "INDIAN_SUCCESSION", "TRUSTS", "PARTITION", "PUBLIC_PREMISES",
        "SUITS_VALUATION", "COURT_FEES", "CIVIL_COURTS", "GUARDIAN_WARDS",
        "FATAL_ACCIDENTS", "LEGAL_REPRESENTATIVES", "CPC_AMENDMENT",
        "INTEREST", "BENAMI", "RECOVERY_DEBTS"],
    "3. Constitutional & Administrative Laws": ["CONSTITUTION", "ADMIN_TRIBUNALS", "RPA", "RPA 1951", "DELIMITATION"],
    "4. Corporate & Business Laws": ["COMPANIES", "LLP", "PARTNERSHIP", "COMPETITION", "IBC"],
    "5. Labour & Employment Laws": ["INDUSTRIAL_DISPUTES", "MINIMUM_WAGES", "PAYMENT_WAGES", "EPF", "FACTORIES"],
    "6. Family Laws": ["HINDU_MARRIAGE", "HINDU_SUCCESSION", "SPECIAL_MARRIAGE", "MUSLIM_PERSONAL_LAW", "DIVORCE"],
    "7. Property & Land Laws": ["REGISTRATION", "STAMP", "LAND_ACQUISITION", "RERA"],
    "8. Banking & Finance Laws": ["RBI", "BANKING_REGULATION", "NI", "SARFAESI"],
    "9. Cyber & Technology Laws": ["IT", "DPDP", "TRAI"],
    "10. Consumer & Public Laws": ["CONSUMER_PROTECTION", "RTI", "LEGAL_SERVICES"],
    "11. Environmental Laws": ["ENVIRONMENT", "AIR", "WATER", "WILDLIFE"],
    "12. Motor & Transport Laws": ["MOTOR_VEHICLES", "RAILWAYS", "CARRIAGE_BY_AIR"],
}

class CompareRequest(BaseModel):
    old_act: str         # e.g., "IPC"
    new_act: str         # e.g., "BNS"
    section_number: str  # e.g., "302"

@app.post("/compare")
def compare_sections(
    req: CompareRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Compare a section from an old law with the corresponding section in the new law.
    Returns both texts side-by-side for visual comparison.
    """
    from models import LegalActSection

    old_section = db.query(LegalActSection).filter(
        LegalActSection.act_short == req.old_act.upper(),
        LegalActSection.section_number == req.section_number
    ).first()

    new_section = db.query(LegalActSection).filter(
        LegalActSection.act_short == req.new_act.upper(),
        LegalActSection.section_number == req.section_number
    ).first()

    return {
        "old_act": {
            "code": req.old_act.upper(),
            "name": LAW_COMPARISON_PAIRS.get(req.old_act.upper(), {}).get("old_name", req.old_act),
            "section_number": req.section_number,
            "section_title": old_section.section_title if old_section else None,
            "section_text": old_section.section_text if old_section else None,
            "found": old_section is not None
        },
        "new_act": {
            "code": req.new_act.upper(),
            "name": LAW_COMPARISON_PAIRS.get(req.new_act.upper(), {}).get("old_name", req.new_act),
            "section_number": req.section_number,
            "section_title": new_section.section_title if new_section else None,
            "section_text": new_section.section_text if new_section else None,
            "found": new_section is not None
        }
    }

@app.get("/encyclopedia")
def get_encyclopedia(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Returns all legal acts in the database, grouped by category, with section counts.
    Powers the Legal Encyclopedia browsing UI.
    """
    from models import LegalActSection
    from sqlalchemy import func

    # 1. Fetch all unique category/act clusters with their section counts
    # This is a single query that brings back everything we need.
    act_data = db.query(
        LegalActSection.category,
        LegalActSection.act_short,
        LegalActSection.act_name,
        func.count(LegalActSection.id).label("section_count")
    ).group_by(
        LegalActSection.category, 
        LegalActSection.act_short, 
        LegalActSection.act_name
    ).order_by(LegalActSection.category, LegalActSection.act_short).all()

    # 2. Group the results into the format the frontend expects
    category_map = {}
    total_sections = 0

    for row in act_data:
        cat_name = row.category or "Other_Laws"
        act_obj = {
            "code": row.act_short,
            "name": row.act_name or row.act_short,
            "section_count": row.section_count
        }
        
        if cat_name not in category_map:
            category_map[cat_name] = []
        
        category_map[cat_name].append(act_obj)
        total_sections += row.section_count

    # 3. Convert map to sorted list for consistent display
    sorted_cat_names = sorted(category_map.keys())
    
    response_categories = []
    for cat in sorted_cat_names:
        response_categories.append({
            "category": cat,
            "acts": category_map[cat]
        })

    return {"categories": response_categories, "total_sections": total_sections}

@app.get("/encyclopedia/{act_code}")
def get_act_sections(
    act_code: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Returns all sections of a specific act for the encyclopedia detail view."""
    from models import LegalActSection

    sections = db.query(LegalActSection).filter(
        LegalActSection.act_short == act_code.upper()
    ).order_by(LegalActSection.section_number).all()

    if not sections:
        raise HTTPException(status_code=404, detail=f"No sections found for act: {act_code}")

    return {
        "act_code": act_code.upper(),
        "act_name": sections[0].act_name if sections[0].act_name else act_code.replace("_", " ").title(),
        "sections": [
            {
                "number": s.section_number,
                "title": s.section_title,
                "text": s.section_text
            }
            for s in sections
        ]
    }

@app.get("/compare/pairs")
def get_comparison_pairs(current_user: User = Depends(get_current_user)):
    """Returns the available law comparison pairs for the frontend dropdown."""
    return {
        "pairs": [
            {"old_code": "IPC", "new_code": "BNS", "old_name": "Indian Penal Code, 1860", "new_name": "Bharatiya Nyaya Sanhita, 2023", "emoji": "⚔️"},
            {"old_code": "CRPC", "new_code": "BNSS", "old_name": "Code of Criminal Procedure, 1973", "new_name": "Bharatiya Nagarik Suraksha Sanhita, 2023", "emoji": "🛡️"},
            {"old_code": "EVIDENCE", "new_code": "BSA", "old_name": "Indian Evidence Act, 1872", "new_name": "Bharatiya Sakshya Adhiniyam, 2023", "emoji": "📜"},
        ]
    }


def process_and_index_document(file_path: str, filename: str):
    """
    Background worker: Extracts text from PDFs and Images (via OCR),
    chunks it, and adds it to the FAISS Vector DB dynamically.
    """
    print(f"📖 Ripping text dynamically from {filename}...")
    try:
        text = ""
        is_pdf = filename.lower().endswith('.pdf')
        
        if is_pdf:
            # 1. Try standard PDF text extraction
            reader = PdfReader(file_path)
            for page in reader.pages:
                extracted = page.extract_text()
                if extracted: text += extracted + "\n"
                
            # 2. If no text was found (Scanned PDF), fallback to OCR via MuPDF + Tesseract
            if len(text.strip()) < 50:
                print(f"⚠️ {filename} appears to be a scanned PDF. Triggering OCR Vision Pipeline...")
                doc = fitz.open(file_path)
                for page_num in range(len(doc)):
                    page = doc.load_page(page_num)
                    pix = page.get_pixmap(dpi=150)
                    img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                    text += pytesseract.image_to_string(img) + "\n"
        else:
            # It's an image file (png, jpg, jpeg)
            print(f"🖼️ Image detected. Triggering OCR Vision Pipeline for {filename}...")
            img = Image.open(file_path)
            text += pytesseract.image_to_string(img) + "\n"

        if not text.strip():
            print(f"❌ Could not extract any readable text from {filename} via OCR or PDF parsing.")
            return

        text = text.strip()
        # 🌍 Multilingual Pipeline: Translate Uploaded File/Image text to English
        try:
            print(f"🌍 Translating extracted content from {filename} to English for Vector Indexing...")
            extracted_text_limit = text[:4500] # deep-translator 5k char limit
            translated_text = GoogleTranslator(source='auto', target='en').translate(extracted_text_limit)
            if translated_text:
                text = translated_text
        except Exception as e:
            print(f"⚠️ Translation failed for document. Error: {e}")

        # Use LangChain Text Splitter
        text_splitter = RecursiveCharacterTextSplitter(chunk_size=300, chunk_overlap=50)
        chunks = text_splitter.split_text(text)
        
        # Build Document objects for the engine mapping
        docs = []
        for c in chunks:
            docs.append({
                "page_content": c,
                "metadata": {"source": filename}
            })

        print(f"✅ Extracted {len(chunks)} paragraph chunks. Injecting into Vector Index...")
        # Write to data/ and trigger re-index
        txt_path = os.path.join(BASE_DIR, "data", filename.replace(".pdf", ".txt").replace(".png", ".txt").replace(".jpg", ".txt"))
        with open(txt_path, "w", encoding='utf-8') as f:
            f.write(text)

        # Trigger full pipeline rebuild dynamically (Bug #11: use sys.executable)
        subprocess.run([sys.executable, "build_index.py"], cwd=BASE_DIR)
        
        # Reload global search engine instance (Bug #10: use threading lock)
        global search_engine
        with _engine_lock:
            try:
                search_engine = LegalSearchEngine(index_dir=INDEX_DIR, model_name="all-MiniLM-L6-v2")
                print("🚀 LexAssist Memory Reloaded with New Document!")
            except Exception as e:
                print(f"Error reloading search engine: {e}")

    except Exception as e:
        traceback.print_exc()
        print(f"❌ Failed to process document {filename}: {e}")

@app.post("/upload-document", response_model=UploadResponse)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user)
):
    """
    Handles Document user uploads (PDFs, Images) from React UI (+ Button).
    Saves file to disk, rips text via standard scraping or OCR Vision, and vectorizes it.
    """
    valid_extensions = (".pdf", ".png", ".jpg", ".jpeg")
    if not file.filename.lower().endswith(valid_extensions):
        raise HTTPException(status_code=400, detail="Only PDF and Image files are supported.")

    upload_dir = os.path.join(BASE_DIR, "uploads")
    os.makedirs(upload_dir, exist_ok=True)
    
    file_path = os.path.join(upload_dir, file.filename)
    
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # Start text extraction in the background so UI doesn't freeze
    background_tasks.add_task(process_and_index_document, file_path, file.filename)

    return UploadResponse(
        status="success",
        filename=file.filename,
        chunks_extracted=0, # Computed async
        message="Document uploaded securely. LexAssist is using Vision OCR to read the file..."
    )

def extract_text_from_file(file_path: str, filename: str) -> str:
    """Synchronously extracts text from a PDF or Image file."""
    text = ""
    is_pdf = filename.lower().endswith('.pdf')
    
    if is_pdf:
        # 1. Standard PDF text extraction (works for digital PDFs)
        reader = PdfReader(file_path)
        for page in reader.pages:
            extracted = page.extract_text()
            if extracted: text += extracted + "\n"
        
        # 2. If scanned PDF with no selectable text, try OCR
        if len(text.strip()) < 50:
            doc = fitz.open(file_path)
            # Try PyMuPDF's native text extraction first
            for page_num in range(len(doc)):
                page = doc.load_page(page_num)
                page_text = page.get_text("text")
                if page_text and page_text.strip():
                    text += page_text + "\n"
            
            # If still empty, try Tesseract OCR as last resort
            if len(text.strip()) < 50:
                try:
                    for page_num in range(len(doc)):
                        page = doc.load_page(page_num)
                        pix = page.get_pixmap(dpi=150)
                        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                        text += pytesseract.image_to_string(img) + "\n"
                except Exception as ocr_err:
                    print(f"⚠️ Tesseract OCR unavailable for scanned PDF: {ocr_err}")
    else:
        # Image file (png, jpg, jpeg, webp)
        try:
            img = Image.open(file_path)
            text += pytesseract.image_to_string(img) + "\n"
        except Exception as ocr_err:
            print(f"⚠️ Tesseract OCR failed for image {filename}: {ocr_err}")
            # Fallback: try to convert image to PDF in-memory then extract with PyMuPDF
            try:
                doc = fitz.open(file_path)
                for page in doc:
                    page_text = page.get_text("text")
                    if page_text: text += page_text + "\n"
            except Exception:
                print(f"❌ Could not extract any text from image {filename}")
    
    text = text.strip()
    if text:
        try:
            print(f"🌍 Translating inline extracted visual content from {filename} to English...")
            translated_text = GoogleTranslator(source='auto', target='en').translate(text[:4500])
            if translated_text:
                text = translated_text
        except Exception as e:
             print(f"⚠️ Translation failed for inline document extract. Error: {e}")

    return text

@app.post("/upload-and-extract")
async def upload_and_extract(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user)
):
    """
    Uploads a file, extracts text synchronously and returns it immediately
    so the frontend can use it for Q&A. Used primarily for image OCR.
    PDFs are now extracted client-side via pdfjs-dist (ChatGPT approach).
    """
    print(f"📎 File upload received: {file.filename} from user {current_user.username}")
    
    valid_extensions = (".pdf", ".png", ".jpg", ".jpeg", ".webp")
    if not file.filename.lower().endswith(valid_extensions):
        raise HTTPException(status_code=400, detail="Only PDF and Image files are supported.")

    upload_dir = os.path.join(BASE_DIR, "uploads")
    os.makedirs(upload_dir, exist_ok=True)

    file_path = os.path.join(upload_dir, file.filename)
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    print(f"💾 File saved to: {file_path}")

    # Extract text synchronously so we can return it immediately
    extracted_text = ""
    try:
        extracted_text = extract_text_from_file(file_path, file.filename)
        print(f"✅ Extracted {len(extracted_text)} characters from {file.filename}")
    except Exception as e:
        print(f"❌ Extraction error for {file.filename}: {e}")
        traceback.print_exc()

    return {
        "status": "success",
        "filename": file.filename,
        "extracted_text": extracted_text,
        "char_count": len(extracted_text),
        "message": f"Successfully extracted {len(extracted_text)} characters from {file.filename}"
    }

# ===== SUPREME COURT CASE DATASET ENDPOINTS =====

@app.post("/ingest/sc")
async def ingest_supreme_court(
    background_tasks: BackgroundTasks,
    year: int = None,
    db: Session = Depends(get_db)
):
    """
    Trigger download of Supreme Court case metadata from AWS S3.
    If year is provided, ingest that year only. Otherwise, ingest all years (1950-2025).
    Runs in background so the UI doesn't freeze.
    """
    def _run_ingestion(target_year=None):
        from database import SessionLocal
        ing_db = SessionLocal()
        try:
            if target_year:
                ingest_year(target_year, ing_db)
            else:
                ingest_all_years(ing_db)
        except Exception as e:
            print(f"❌ Ingestion error: {e}")
        finally:
            ing_db.close()

    background_tasks.add_task(_run_ingestion, year)
    return {
        "status": "started",
        "message": f"Ingesting {'year ' + str(year) if year else 'all years (1950-2025)'}. This runs in the background.",
        "check_progress": "/ingest/status"
    }

@app.get("/ingest/status")
def get_ingestion_status(db: Session = Depends(get_db)):
    """Check ingestion progress across all years."""
    logs = db.query(IngestionLog).order_by(IngestionLog.year.desc()).all()
    total_cases = db.query(SupremeCourtCase).count()
    completed = [l for l in logs if l.status == "completed"]
    in_progress = [l for l in logs if l.status == "in_progress"]
    failed = [l for l in logs if l.status == "failed"]

    return {
        "total_cases_in_db": total_cases,
        "years_completed": len(completed),
        "years_in_progress": len(in_progress),
        "years_failed": len(failed),
        "logs": [
            {
                "year": l.year,
                "status": l.status,
                "cases_ingested": l.cases_ingested,
                "started_at": l.started_at.isoformat() if l.started_at else None,
                "completed_at": l.completed_at.isoformat() if l.completed_at else None,
                "error": l.error_message
            }
            for l in logs
        ]
    }

@app.get("/cases")
def list_cases(
    skip: int = 0,
    limit: int = 20,
    year: int = None,
    case_type: str = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List Supreme Court cases with pagination and optional filters."""
    query = db.query(SupremeCourtCase)

    if year:
        query = query.filter(SupremeCourtCase.year == year)
    if case_type:
        query = query.filter(SupremeCourtCase.case_type == case_type)

    total = query.count()
    cases = query.order_by(SupremeCourtCase.year.desc()).offset(skip).limit(limit).all()

    return {
        "total": total,
        "skip": skip,
        "limit": limit,
        "cases": [
            {
                "id": c.id,
                "case_id": c.case_id,
                "title": c.title,
                "petitioner": c.petitioner,
                "respondent": c.respondent,
                "court": c.court,
                "judges": c.judges,
                "author_judge": c.author_judge,
                "citation": c.citation,
                "decision_date": c.decision_date,
                "disposal_nature": c.disposal_nature,
                "case_type": c.case_type,
                "acts": c.acts,
                "sections": c.sections,
                "year": c.year,
                "description": c.description[:500] + "..." if c.description and len(c.description) > 500 else c.description,
            }
            for c in cases
        ]
    }

@app.get("/cases/{case_id}")
def get_case(case_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Get full details of a single Supreme Court case."""
    case = db.query(SupremeCourtCase).filter(
        (SupremeCourtCase.case_id == case_id) | (SupremeCourtCase.id == int(case_id) if case_id.isdigit() else False)
    ).first()

    if not case:
        raise HTTPException(status_code=404, detail="Case not found")

    return {
        "id": case.id,
        "case_id": case.case_id,
        "cnr": case.cnr,
        "title": case.title,
        "petitioner": case.petitioner,
        "respondent": case.respondent,
        "court": case.court,
        "judges": case.judges,
        "author_judge": case.author_judge,
        "citation": case.citation,
        "decision_date": case.decision_date,
        "disposal_nature": case.disposal_nature,
        "case_type": case.case_type,
        "description": case.description,
        "acts": case.acts,
        "sections": case.sections,
        "year": case.year,
        "source_path": case.source_path,
    }

@app.get("/search")
def search_cases(
    q: str = "",
    section: str = None,
    act: str = None,
    judge: str = None,
    year: int = None,
    case_type: str = None,
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Full-text search across Supreme Court cases.
    Supports filtering by section, act, judge, year, and case type.
    """
    query = db.query(SupremeCourtCase)

    # Text search across title, petitioner, respondent, description
    if q:
        search_term = f"%{q}%"
        query = query.filter(
            (SupremeCourtCase.title.ilike(search_term)) |
            (SupremeCourtCase.petitioner.ilike(search_term)) |
            (SupremeCourtCase.respondent.ilike(search_term)) |
            (SupremeCourtCase.description.ilike(search_term)) |
            (SupremeCourtCase.citation.ilike(search_term))
        )

    # Filters
    if section:
        query = query.filter(SupremeCourtCase.sections.ilike(f"%{section}%"))
    if act:
        query = query.filter(SupremeCourtCase.acts.ilike(f"%{act}%"))
    if judge:
        query = query.filter(
            (SupremeCourtCase.judges.ilike(f"%{judge}%")) |
            (SupremeCourtCase.author_judge.ilike(f"%{judge}%"))
        )
    if year:
        query = query.filter(SupremeCourtCase.year == year)
    if case_type:
        query = query.filter(SupremeCourtCase.case_type == case_type)

    total = query.count()
    cases = query.order_by(SupremeCourtCase.year.desc()).offset(skip).limit(limit).all()

    return {
        "total": total,
        "query": q,
        "filters": {"section": section, "act": act, "judge": judge, "year": year, "case_type": case_type},
        "skip": skip,
        "limit": limit,
        "cases": [
            {
                "id": c.id,
                "case_id": c.case_id,
                "title": c.title,
                "petitioner": c.petitioner,
                "respondent": c.respondent,
                "judges": c.judges,
                "citation": c.citation,
                "decision_date": c.decision_date,
                "case_type": c.case_type,
                "acts": c.acts,
                "sections": c.sections,
                "year": c.year,
                "description": c.description[:300] + "..." if c.description and len(c.description) > 300 else c.description,
            }
            for c in cases
        ]
    }

@app.get("/sections/{section}")
def get_cases_by_section(section: str, skip: int = 0, limit: int = 20, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Find all Supreme Court cases that reference a specific legal section."""
    query = db.query(SupremeCourtCase).filter(
        SupremeCourtCase.sections.ilike(f"%{section}%")
    )
    total = query.count()
    cases = query.order_by(SupremeCourtCase.year.desc()).offset(skip).limit(limit).all()

    return {
        "section": section,
        "total": total,
        "cases": [
            {
                "id": c.id,
                "case_id": c.case_id,
                "title": c.title,
                "citation": c.citation,
                "decision_date": c.decision_date,
                "judges": c.judges,
                "year": c.year,
                "description": c.description[:300] + "..." if c.description and len(c.description) > 300 else c.description,
            }
            for c in cases
        ]
    }

@app.get("/judges/{judge}")
def get_cases_by_judge(judge: str, skip: int = 0, limit: int = 20, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Find all Supreme Court cases by a specific judge."""
    query = db.query(SupremeCourtCase).filter(
        (SupremeCourtCase.judges.ilike(f"%{judge}%")) |
        (SupremeCourtCase.author_judge.ilike(f"%{judge}%"))
    )
    total = query.count()
    cases = query.order_by(SupremeCourtCase.year.desc()).offset(skip).limit(limit).all()

    return {
        "judge": judge,
        "total": total,
        "cases": [
            {
                "id": c.id,
                "case_id": c.case_id,
                "title": c.title,
                "citation": c.citation,
                "decision_date": c.decision_date,
                "case_type": c.case_type,
                "year": c.year,
            }
            for c in cases
        ]
    }


if __name__ == "__main__":
    import uvicorn
    # Will run on http://127.0.0.1:8000
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
#
