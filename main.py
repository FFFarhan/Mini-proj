

# All imports at the top
from fastapi import FastAPI, Body, Depends, HTTPException, UploadFile, File, Form, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from database import get_db, engine
from models import Base
from models import User, StudySet, Flashcard, UploadedFile
from auth import create_access_token, verify_token, get_password_hash, verify_password
from ai_processor import generate_flashcards_from_text
from typing import List, Optional, Dict, Any
import uuid
import time
import requests
import PyPDF2
import os
from dotenv import load_dotenv
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from google.auth.transport.requests import Request as GoogleRequest

# Load environment variables
load_dotenv()

# TEMPORARY: Skip database setup for testing
SKIP_DATABASE = True  # Set to False when you want to use database again

# TEMPORARY: Show test mode warnings
SHOW_TEST_WARNINGS = False  # Set to False to hide all test mode warnings

# Temporary storage for test mode
test_mode_files = {}  # Store uploaded files in memory for test mode
current_quiz = None  # Store current quiz data for answer comparison
starred_messages = {}  # Store starred messages in test mode
test_mode_flashcards = {}  # Store flashcards in memory for test mode
google_credentials = None  # Store Google OAuth credentials
# OAuth states will be stored in session instead of global variables

if not SKIP_DATABASE:
    # Create database tables
    try:
        Base.metadata.create_all(bind=engine)
        print("Database tables created successfully")
    except Exception as e:
        print(f"Database setup error: {e}")

app = FastAPI(title="TalktoYourNotes API")
security = HTTPBearer(auto_error=False)  # Make auth optional for testing
templates = Jinja2Templates(directory="templates")

# Add SessionMiddleware for Google OAuth
from starlette.middleware.sessions import SessionMiddleware
app.add_middleware(SessionMiddleware, secret_key="your-secret-key-here")  # Change this to a secure key in production

app.mount("/static", StaticFiles(directory="static"), name="static")

# Serve static HTML files
@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    if SKIP_DATABASE:
        # Serve test mode homepage
        with open("static/test_home.html", "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    else:
        # Serve normal homepage
        with open("static/index.html", "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())

@app.get("/test-home", response_class=HTMLResponse)
async def test_home_page(request: Request):
    with open("static/test_home.html", "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())

@app.get("/chat", response_class=HTMLResponse)
async def chat_page(request: Request):
    with open("static/chat.html", "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())

@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard_page(request: Request):
    with open("static/dashboard.html", "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())

@app.get("/upload", response_class=HTMLResponse)
async def upload_page(request: Request):
    with open("static/upload.html", "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())

@app.get("/test-flashcards", response_class=HTMLResponse)
async def test_flashcards_page(request: Request):
    with open("static/test_flashcards.html", "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())

@app.get("/quiz", response_class=HTMLResponse)
async def quiz_page(request: Request):
    with open("static/quiz.html", "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())

@app.get("/starred", response_class=HTMLResponse)
async def starred_page(request: Request):
    with open("static/starred.html", "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())

@app.get("/test-files")
async def get_test_files():
    """Get list of uploaded files in test mode"""
    if SKIP_DATABASE:
        files = []
        for file_id, file_data in test_mode_files.items():
            files.append({
                'id': file_id,
                'filename': file_data['filename'],
                'uploaded_at': file_data['uploaded_at']
            })
        return {"files": files}
    else:
        raise HTTPException(status_code=404, detail="This endpoint is only available in test mode")

@app.delete("/test-files")
async def clear_test_files():
    """Clear all uploaded files in test mode"""
    if SKIP_DATABASE:
        global test_mode_files
        test_mode_files.clear()
        return {"message": "All uploaded files cleared"}
    else:
        raise HTTPException(status_code=404, detail="This endpoint is only available in test mode")

@app.get("/api/test-flashcards")
async def get_test_flashcards():
    """Get all flashcards stored in test mode"""
    if SKIP_DATABASE:
        global test_mode_flashcards
        print(f"DEBUG: API called. Current test_mode_flashcards keys: {list(test_mode_flashcards.keys())}")
        print(f"DEBUG: test_mode_flashcards content: {test_mode_flashcards}")
        
        flashcards_list = []
        for study_set_id, study_set in test_mode_flashcards.items():
            flashcards_list.append({
                'id': study_set_id,
                'title': study_set['title'],
                'description': study_set['description'],
                'flashcards_count': len(study_set['flashcards']),
                'created_at': study_set['created_at'],
                'flashcards': study_set['flashcards']
            })
        # Sort by creation time (newest first)
        flashcards_list.sort(key=lambda x: x['created_at'], reverse=True)
        print(f"DEBUG: Returning {len(flashcards_list)} study sets")
        return {"study_sets": flashcards_list}
    else:
        raise HTTPException(status_code=404, detail="This endpoint is only available in test mode")

@app.get("/debug-flashcards")
async def debug_flashcards():
    """Debug endpoint to check flashcard storage"""
    if SKIP_DATABASE:
        global test_mode_flashcards
        return {
            "total_study_sets": len(test_mode_flashcards),
            "study_sets": list(test_mode_flashcards.keys()),
            "flashcards_data": test_mode_flashcards
        }
    else:
        return {"message": "Not in test mode"}

@app.get("/api/test-mode-config")
async def get_test_mode_config():
    """Get test mode configuration"""
    return {
        "skip_database": SKIP_DATABASE,
        "show_warnings": SHOW_TEST_WARNINGS
    }

@app.delete("/api/test-flashcards")
async def clear_test_flashcards():
    """Clear all flashcards stored in test mode"""
    if SKIP_DATABASE:
        global test_mode_flashcards
        test_mode_flashcards.clear()
        return {"message": "All flashcards cleared successfully"}
    else:
        raise HTTPException(status_code=404, detail="This endpoint is only available in test mode")

# Starred messages endpoints will be added after get_current_user function

# Quiz endpoints will be moved here after get_current_user function


 # Authentication dependency
async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_db)):
    if SKIP_DATABASE:
        # Return a mock user for testing
        class MockUser:
            def __init__(self):
                self.id = "test-user-id"
                self.email = "test@example.com"
                self.display_name = "Test User"
        return MockUser()
    
    if not credentials:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    
    token = credentials.credentials
    payload = verify_token(token)
    if payload is None:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    user = db.query(User).filter(User.id == payload["sub"]).first()
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")
    return user


# Quiz endpoints
@app.post("/generate-quiz")
async def generate_quiz(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Generate a quiz based on uploaded documents"""
    print("=== Quiz generation endpoint called ===", flush=True)
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return {"error": "Quiz feature is not configured. Please contact the administrator to set up the Gemini API key."}
    
    # Get user's uploaded notes as context
    if SKIP_DATABASE:
        # Use stored files from memory
        context_texts = []
        for file_data in test_mode_files.values():
            if file_data['content']:
                context_texts.append(f"File: {file_data['filename']}\n{file_data['content']}")
        
        context = "\n\n".join(context_texts)
    else:
        uploaded_files = db.query(UploadedFile).filter(UploadedFile.user_id == current_user.id).order_by(UploadedFile.created_at.desc()).all()
        context_texts = []
        for file in uploaded_files:
            if file.content is not None:
                context_texts.append(file.content)
        
        context = "\n\n".join(context_texts)
    
    if not context.strip():
        return {"error": "No documents uploaded. Please upload some documents first to generate a quiz."}
    
    # Generate quiz using Gemini API
    quiz_data = await generate_quiz_with_gemini(api_key, context)
    if quiz_data:
        # Store quiz data for answer comparison
        global current_quiz
        current_quiz = quiz_data
        return quiz_data
    else:
        return {"error": "Failed to generate quiz. Please try again."}

async def generate_quiz_with_gemini(api_key: str, context: str) -> Optional[Dict[str, Any]]:
    """Generate quiz questions using Gemini API"""
    try:
        # Limit context to avoid token limits
        if len(context) > 3000:
            context = context[:3000] + "..."
        
        prompt_text = f"""Generate a quiz with 5 multiple-choice questions based on the following uploaded documents.

Context from uploaded documents:
{context}

Instructions:
1. Create 5 questions that test understanding of the key concepts
2. Each question should have 4 options (A, B, C, D)
3. Only one option should be correct
4. Make the questions challenging but fair
5. Return the response in this exact JSON format:

{{
    "quiz": [
        {{
            "question": "What is the main concept discussed in the document?",
            "options": {{
                "A": "Option A text",
                "B": "Option B text", 
                "C": "Option C text",
                "D": "Option D text"
            }},
            "correct_answer": "A",
            "explanation": "Brief explanation of why this is correct"
        }}
    ]
}}

Make sure the JSON is valid and properly formatted."""

        url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
        headers = {
            "x-goog-api-key": api_key,
            "Content-Type": "application/json"
        }
        prompt = {
            "contents": [{
                "parts": [{"text": prompt_text}]
            }]
        }
        
        response = requests.post(url, headers=headers, json=prompt, timeout=30)
        
        if response.status_code == 200:
            data = response.json()
            for candidate in data.get("candidates", []):
                for part in candidate.get("content", {}).get("parts", []):
                    reply = part.get("text")
                    if reply and reply.strip():
                        # Try to extract JSON from the response
                        import json as pyjson
                        try:
                            # Look for JSON in the response
                            start_idx = reply.find("{")
                            end_idx = reply.rfind("}") + 1
                            if start_idx != -1 and end_idx > start_idx:
                                json_str = reply[start_idx:end_idx]
                                quiz_data = pyjson.loads(json_str)
                                
                                # Validate quiz structure
                                if "quiz" in quiz_data and isinstance(quiz_data["quiz"], list):
                                    return quiz_data
                        except Exception as e:
                            print(f"JSON parsing error: {e}", flush=True)
                            continue
        
        return None
        
    except Exception as e:
        print(f"Quiz generation error: {e}", flush=True)
        return None

@app.post("/submit-quiz")
async def submit_quiz(
    answers: dict = Body(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Submit quiz answers and get results"""
    try:
        global current_quiz
        
        if not current_quiz or "quiz" not in current_quiz:
            return {"error": "No active quiz found. Please generate a new quiz first."}
        
        quiz_questions = current_quiz["quiz"]
        total_questions = len(quiz_questions)
        correct_answers = 0
        detailed_results = []
        
        for i in range(total_questions):
            question = quiz_questions[i]
            user_answer = answers.get(str(i), "")
            correct_answer = question.get("correct_answer", "")
            
            is_correct = user_answer == correct_answer
            if is_correct:
                correct_answers += 1
            
            detailed_results.append({
                "question": question["question"],
                "user_answer": user_answer,
                "correct_answer": correct_answer,
                "is_correct": is_correct,
                "explanation": question.get("explanation", "")
            })
        
        score_percentage = (correct_answers / total_questions) * 100 if total_questions > 0 else 0
        
        return {
            "total_questions": total_questions,
            "correct_answers": correct_answers,
            "score_percentage": round(score_percentage, 1),
            "accuracy": f"{correct_answers}/{total_questions}",
            "feedback": get_score_feedback(score_percentage),
            "detailed_results": detailed_results
        }
        
    except Exception as e:
        return {"error": f"Error processing quiz results: {str(e)}"}

def get_score_feedback(score_percentage: float) -> str:
    """Get feedback based on score percentage"""
    if score_percentage >= 90:
        return "Excellent! You have a strong understanding of the material."
    elif score_percentage >= 80:
        return "Great job! You understand most of the concepts well."
    elif score_percentage >= 70:
        return "Good work! You have a solid grasp of the material."
    elif score_percentage >= 60:
        return "Not bad! Review the material to improve your understanding."
    else:
        return "Keep studying! Review the documents and try the quiz again."


# Starred messages endpoints
@app.post("/star-message")
async def star_message(
    message_data: dict = Body(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Star a message for later reference"""
    print(f"=== Star message endpoint called ===", flush=True)
    print(f"Message data: {message_data}", flush=True)
    print(f"Current user: {current_user.id}", flush=True)
    
    if SKIP_DATABASE:
        global starred_messages
        message_id = str(uuid.uuid4())
        starred_messages[message_id] = {
            'id': message_id,
            'user_id': current_user.id,
            'message': message_data.get('message', ''),
            'ai_response': message_data.get('ai_response', ''),
            'timestamp': time.time(),
            'context': message_data.get('context', '')
        }
        print(f"Starred message stored with ID: {message_id}", flush=True)
        print(f"Total starred messages: {len(starred_messages)}", flush=True)
        return {"message": "Message starred successfully", "message_id": message_id}
    else:
        # TODO: Implement database storage for starred messages
        return {"message": "Starred messages feature coming soon in full mode"}

@app.get("/starred-messages")
async def get_starred_messages(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all starred messages for the user"""
    if SKIP_DATABASE:
        global starred_messages
        user_messages = [
            msg for msg in starred_messages.values() 
            if msg['user_id'] == current_user.id
        ]
        # Sort by timestamp (newest first)
        user_messages.sort(key=lambda x: x['timestamp'], reverse=True)
        return {"starred_messages": user_messages}
    else:
        # TODO: Implement database retrieval for starred messages
        return {"starred_messages": []}

@app.delete("/starred-messages/{message_id}")
async def unstar_message(
    message_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Remove a starred message"""
    if SKIP_DATABASE:
        global starred_messages
        if message_id in starred_messages:
            if starred_messages[message_id]['user_id'] == current_user.id:
                del starred_messages[message_id]
                return {"message": "Message unstarred successfully"}
            else:
                raise HTTPException(status_code=403, detail="Not authorized to unstar this message")
        else:
            raise HTTPException(status_code=404, detail="Message not found")
    else:
        # TODO: Implement database deletion for starred messages
        return {"message": "Unstar feature coming soon in full mode"}


# Gemini chatbot endpoint
@app.post("/chat")
async def chat(
    message: str = Body(..., embed=True),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    print("=== Gemini /chat endpoint called ===", flush=True)
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return {"reply": "Chat feature is not configured. Please contact the administrator to set up the Gemini API key."}
    
    # Get user's uploaded notes as context
    if SKIP_DATABASE:
        # Use stored files from memory
        context_texts = []
        for file_data in test_mode_files.values():
            if file_data['content']:
                context_texts.append(f"File: {file_data['filename']}\n{file_data['content']}")
        
        context = "\n\n".join(context_texts)
    else:
        uploaded_files = db.query(UploadedFile).filter(UploadedFile.user_id == current_user.id).order_by(UploadedFile.created_at.desc()).all()
        context_texts = []
        for file in uploaded_files:
            # Use actual file content
            if file.content is not None:
                context_texts.append(file.content)
        
        context = "\n\n".join(context_texts)
    
    # Determine if we should use context or general knowledge
    use_context = bool(context.strip())
    
    if use_context:
        # Try context-aware response first
        context_response = await try_context_response(api_key, context, message)
        if context_response:
            return {"reply": context_response, "mode": "context"}
    
    # Fall back to general knowledge response
    general_response = await try_general_response(api_key, message)
    if general_response:
        mode_indicator = "general" if use_context else "general"
        return {"reply": general_response, "mode": mode_indicator}
    
    return {"reply": "I'm having trouble generating a response. Please try again.", "mode": "error"}

async def try_context_response(api_key: str, context: str, message: str) -> str:
    """Try to generate a context-aware response"""
    try:
        # Limit context to avoid token limits
        if len(context) > 2000:
            context = context[:2000] + "..."
        
        prompt_text = f"""You are an AI study assistant. Use the following uploaded documents as context to answer the user's question.

Context from uploaded documents:
{context}

User question: {message}

Instructions:
1. If the question is directly related to the uploaded documents, answer using that context
2. If the question is not related to the uploaded documents, respond with: "This question doesn't seem to be related to your uploaded documents. Let me answer using my general knowledge instead."
3. Be helpful and educational in your responses
4. Keep responses concise but informative"""

        url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
        headers = {
            "x-goog-api-key": api_key,
            "Content-Type": "application/json"
        }
        prompt = {
            "contents": [{
                "parts": [{"text": prompt_text}]
            }]
        }
        
        response = requests.post(url, headers=headers, json=prompt, timeout=30)
        
        if response.status_code == 200:
            data = response.json()
            for candidate in data.get("candidates", []):
                for part in candidate.get("content", {}).get("parts", []):
                    reply = part.get("text")
                    if reply and reply.strip():
                        return reply.strip()
        
        return None
        
    except Exception as e:
        print(f"Context response error: {e}", flush=True)
        return None

async def try_general_response(api_key: str, message: str) -> str:
    """Generate a general knowledge response"""
    try:
        prompt_text = f"""You are an AI study assistant. Answer the user's question using your general knowledge.

User question: {message}

Instructions:
1. Provide a helpful and educational response
2. If this is a study-related question, give detailed explanations
3. Be concise but informative
4. If you're not sure about something, say so honestly"""

        url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
        headers = {
            "x-goog-api-key": api_key,
            "Content-Type": "application/json"
        }
        prompt = {
            "contents": [{
                "parts": [{"text": prompt_text}]
            }]
        }
        
        response = requests.post(url, headers=headers, json=prompt, timeout=30)
        
        if response.status_code == 200:
            data = response.json()
            for candidate in data.get("candidates", []):
                for part in candidate.get("content", {}).get("parts", []):
                    reply = part.get("text")
                    if reply and reply.strip():
                        return reply.strip()
        
        return None
        
    except Exception as e:
        print(f"General response error: {e}", flush=True)
        return None

# GET route to show signup form  
@app.get("/auth/signup", response_class=HTMLResponse)  
async def show_signup(request: Request):  
    return templates.TemplateResponse("signup.html", {"request": request})  
  
# POST route for signup  
@app.post("/auth/signup")  
async def signup(  
    email: str = Form(...),  
    password: str = Form(...),  
    display_name: str = Form(...),  
    db: Session = Depends(get_db)  
):  
    if db.query(User).filter(User.email == email).first():  
        raise HTTPException(status_code=400, detail="Email already registered")  
      
    hashed_password = get_password_hash(password)  
    user = User(  
        id=str(uuid.uuid4()),  
        email=email,  
        display_name=display_name,  
        hashed_password=hashed_password  
    )  
    db.add(user)  
    db.commit()  
    db.refresh(user)  
      
    access_token = create_access_token(data={"sub": str(user.id)})  
    return {"access_token": access_token, "token_type": "bearer", "user": {"id": user.id, "email": user.email}}  
  
# GET route to show login form  
@app.get("/auth/login", response_class=HTMLResponse)  
async def show_login(request: Request):  
    return templates.TemplateResponse("login.html", {"request": request})  
  
# POST route for login  
@app.post("/auth/login")  
async def login(  
    email: str = Form(...),  
    password: str = Form(...),  
    db: Session = Depends(get_db)  
):  
    user = db.query(User).filter(User.email == email).first()  
    if not user or not verify_password(password, user.hashed_password):  
        raise HTTPException(status_code=401, detail="Invalid credentials")  
      
    access_token = create_access_token(data={"sub": str(user.id)})  
    return {"access_token": access_token, "token_type": "bearer", "user": {"id": user.id, "email": user.email}}  

# Helper function to get the correct redirect URI based on environment
def get_redirect_uri(request: Request) -> str:
    """Get the appropriate redirect URI based on the current environment"""
    # Check if we're in a local development environment
    host = request.headers.get("host", "")
    if "localhost" in host or "127.0.0.1" in host:
        return "http://localhost:8000/auth/google/callback"
    else:
        # For production, use the actual host from the request
        scheme = "https" if request.headers.get("x-forwarded-proto") == "https" else request.url.scheme
        return f"{scheme}://{host}/auth/google/callback"

# Google OAuth endpoints
@app.get("/auth/google/login")
async def google_login(request: Request):
    """Initiate Google OAuth flow"""
    client_id = os.getenv("GOOGLE_CLIENT_ID")
    client_secret = os.getenv("GOOGLE_CLIENT_SECRET")
    redirect_uri = get_redirect_uri(request)
    
    if not all([client_id, client_secret, redirect_uri]):
        raise HTTPException(status_code=500, detail="Google API credentials not configured")
    
    # Create OAuth flow
    flow = Flow.from_client_config(
        {
            "web": {
                "client_id": client_id,
                "client_secret": client_secret,
                "redirect_uris": [redirect_uri],
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token"
            }
        },
        scopes=[
            "https://www.googleapis.com/auth/drive.readonly",
            "https://www.googleapis.com/auth/documents.readonly"
        ],
        redirect_uri=redirect_uri
    )
    
    authorization_url, state = flow.authorization_url(
        access_type='offline',
        include_granted_scopes='true',
        prompt='consent'
    )
    
    # Store state in session for cloud deployment compatibility
    request.session['oauth_state'] = {
        'state': state,
        'timestamp': time.time(),
        'used': False
    }
    
    return {"authorization_url": authorization_url}

@app.get("/auth/google/callback")
async def google_callback(request: Request, code: str, state: str):
    """Handle Google OAuth callback"""
    client_id = os.getenv("GOOGLE_CLIENT_ID")
    client_secret = os.getenv("GOOGLE_CLIENT_SECRET")
    redirect_uri = get_redirect_uri(request)
    
    if not all([client_id, client_secret, redirect_uri]):
        raise HTTPException(status_code=500, detail="Google API credentials not configured")
    
    # Verify state using session storage
    session_oauth = request.session.get('oauth_state')
    if not session_oauth or session_oauth.get('state') != state or session_oauth.get('used', False):
        raise HTTPException(status_code=400, detail="Invalid OAuth state")
    
    # Check if state is too old (older than 10 minutes)
    current_time = time.time()
    if current_time - session_oauth['timestamp'] > 600:
        raise HTTPException(status_code=400, detail="OAuth state expired")
    
    # Mark state as used
    request.session['oauth_state']['used'] = True
    
    # Create OAuth flow
    flow = Flow.from_client_config(
        {
            "web": {
                "client_id": client_id,
                "client_secret": client_secret,
                "redirect_uris": [redirect_uri],
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token"
            }
        },
        scopes=[
            "https://www.googleapis.com/auth/drive.readonly",
            "https://www.googleapis.com/auth/documents.readonly"
        ],
        redirect_uri=redirect_uri
    )
    
    # Exchange code for tokens
    flow.fetch_token(code=code)
    credentials = flow.credentials
    
    # Store credentials in session for cloud deployment compatibility
    request.session['google_credentials'] = {
        'token': credentials.token,
        'refresh_token': credentials.refresh_token,
        'token_uri': credentials.token_uri,
        'client_id': credentials.client_id,
        'client_secret': credentials.client_secret,
        'scopes': credentials.scopes
    }
    
    # Redirect to upload page after successful authentication
    return RedirectResponse(url="/upload", status_code=302)

@app.get("/api/google/docs")
async def list_google_docs(request: Request):
    """List user's Google Docs"""
    google_credentials = request.session.get('google_credentials')
    
    if not google_credentials:
        raise HTTPException(status_code=401, detail="Not authenticated with Google. Please connect your Google Drive first.")
    
    try:
        # Create credentials object
        creds = Credentials(
            token=google_credentials['token'],
            refresh_token=google_credentials['refresh_token'],
            token_uri=google_credentials['token_uri'],
            client_id=google_credentials['client_id'],
            client_secret=google_credentials['client_secret'],
            scopes=google_credentials['scopes']
        )
        
        # Refresh token if needed
        if creds.expired and creds.refresh_token:
            try:
                creds.refresh(GoogleRequest())
                # Update stored credentials in session
                request.session['google_credentials']['token'] = creds.token
            except Exception as refresh_error:
                # Clear invalid credentials from session
                request.session.pop('google_credentials', None)
                raise HTTPException(status_code=401, detail="Google authentication expired. Please reconnect your Google Drive.")
        
        # Build Drive API service
        drive_service = build('drive', 'v3', credentials=creds)
        
        # List Google Docs
        results = drive_service.files().list(
            q="mimeType='application/vnd.google-apps.document'",
            pageSize=20,
            fields="nextPageToken, files(id, name, modifiedTime, size)",
            orderBy="modifiedTime desc"
        ).execute()
        
        files = results.get('files', [])
        
        return {
            "docs": [
                {
                    "id": file['id'],
                    "name": file['name'],
                    "modifiedTime": file['modifiedTime'],
                    "size": file.get('size', 0)
                }
                for file in files
            ]
        }
        
    except Exception as e:
        print(f"Google Drive API error: {e}", flush=True)
        if "access_denied" in str(e).lower() or "invalid_grant" in str(e).lower():
            # Clear invalid credentials from session
            request.session.pop('google_credentials', None)
            raise HTTPException(status_code=401, detail="Google authentication failed. Please reconnect your Google Drive.")
        raise HTTPException(status_code=500, detail=f"Failed to access Google Drive: {str(e)}")

@app.get("/api/google/docs/{doc_id}")
async def get_google_doc(doc_id: str, request: Request):
    """Retrieve content from a Google Doc"""
    google_credentials = request.session.get('google_credentials')
    
    if not google_credentials:
        raise HTTPException(status_code=401, detail="Not authenticated with Google. Please connect your Google Drive first.")
    
    try:
        # Create credentials object
        creds = Credentials(
            token=google_credentials['token'],
            refresh_token=google_credentials['refresh_token'],
            token_uri=google_credentials['token_uri'],
            client_id=google_credentials['client_id'],
            client_secret=google_credentials['client_secret'],
            scopes=google_credentials['scopes']
        )
        
        # Refresh token if needed
        if creds.expired and creds.refresh_token:
            try:
                creds.refresh(GoogleRequest())
                # Update stored credentials in session
                request.session['google_credentials']['token'] = creds.token
            except Exception as refresh_error:
                # Clear invalid credentials from session
                request.session.pop('google_credentials', None)
                raise HTTPException(status_code=401, detail="Google authentication expired. Please reconnect your Google Drive.")
        
        # Build Docs API service
        docs_service = build('docs', 'v1', credentials=creds)
        
        # Get document content
        document = docs_service.documents().get(documentId=doc_id).execute()
        
        # Convert document to plain text
        text_content = extract_text_from_google_doc(document)
        
        if not text_content.strip():
            raise HTTPException(status_code=400, detail="The selected Google Doc appears to be empty or contains no extractable text.")
        
        return {
            "id": doc_id,
            "title": document.get('title', 'Untitled'),
            "content": text_content
        }
        
    except Exception as e:
        print(f"Google Docs API error: {e}", flush=True)
        if "access_denied" in str(e).lower() or "invalid_grant" in str(e).lower():
            # Clear invalid credentials from session
            request.session.pop('google_credentials', None)
            raise HTTPException(status_code=401, detail="Google authentication failed. Please reconnect your Google Drive.")
        elif "not_found" in str(e).lower() or "404" in str(e):
            raise HTTPException(status_code=404, detail="Google Doc not found. It may have been deleted or you may not have access to it.")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve Google Doc content: {str(e)}")

@app.post("/dashboard/upload/google-doc")
async def upload_google_doc(
    request: Request,
    doc_id: str = Form(...),
    title: str = Form(""),
    description: str = Form(""),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Process a Google Doc for flashcard generation"""
    print("=== Google Doc upload endpoint called ===", flush=True)
    
    # Get document content
    doc_response = await get_google_doc(doc_id, request)
    text_content = doc_response['content']
    doc_title = doc_response['title']
    
    if not text_content.strip():
        raise HTTPException(status_code=400, detail="No extractable text found in the Google Doc.")
    
    # Generate flashcards
    flashcards_data = generate_flashcards_with_gemini(text_content)
    if not flashcards_data:
        # fallback to local NLP if Gemini fails
        flashcards_data = generate_flashcards_from_text(text_content)

    if not flashcards_data:
        raise HTTPException(status_code=500, detail="Failed to generate flashcards from the Google Doc.")

    if SKIP_DATABASE:
        # Store file content in memory for chat access
        file_id = str(uuid.uuid4())
        test_mode_files[file_id] = {
            'filename': f"{doc_title}.gdoc",
            'content': text_content,
            'uploaded_at': time.time()
        }
        
        # Store flashcards in memory
        study_set_id = str(uuid.uuid4())
        test_mode_flashcards[study_set_id] = {
            'id': study_set_id,
            'title': title or doc_title,
            'description': description or f"Generated from Google Doc: {doc_title}",
            'flashcards': flashcards_data,
            'created_at': time.time()
        }
        
        print(f"DEBUG: Stored Google Doc flashcards in memory. Study set ID: {study_set_id}, Flashcards count: {len(flashcards_data)}")
        
        # Return flashcards with temp_flashcards for localStorage
        return {
            "study_set_id": study_set_id,
            "flashcards_count": len(flashcards_data),
            "flashcards": flashcards_data,
            "message": "Google Doc processed and flashcards generated successfully!",
            "file_id": file_id,
            "temp_flashcards": flashcards_data
        }

    # Create study set (database mode)
    study_set = StudySet(
        id=str(uuid.uuid4()),
        user_id=current_user.id,
        title=title or doc_title,
        description=description or f"Generated from Google Doc: {doc_title}",
        is_public=False
    )
    db.add(study_set)
    db.commit()
    db.refresh(study_set)

    # Create flashcards
    for card_data in flashcards_data:
        flashcard = Flashcard(
            id=str(uuid.uuid4()),
            study_set_id=study_set.id,
            front_text=card_data['front'],
            back_text=card_data['back']
        )
        db.add(flashcard)

    # Record file upload with actual content
    uploaded_file = UploadedFile(
        id=str(uuid.uuid4()),
        user_id=current_user.id,
        filename=f"{doc_title}.gdoc",
        file_url=f"google-doc-{doc_id}",
        file_type="application/vnd.google-apps.document",
        file_size=len(text_content.encode('utf-8')),
        processed=True,
        content=text_content
    )
    db.add(uploaded_file)

    db.commit()

    return {"study_set_id": study_set.id, "flashcards_count": len(flashcards_data)}

def extract_text_from_google_doc(document):
    """Extract plain text from Google Docs JSON structure"""
    text_content = []
    
    def process_element(element):
        """Recursively process document elements"""
        if 'paragraph' in element:
            for paragraph_element in element['paragraph']['elements']:
                if 'textRun' in paragraph_element:
                    text = paragraph_element['textRun']['content']
                    text_content.append(text)
        elif 'table' in element:
            # Process table content
            for row in element['table']['tableRows']:
                for cell in row['tableCells']:
                    for cell_element in cell['content']:
                        process_element(cell_element)
        # Add other element types as needed (lists, etc.)
    
    # Process all document content
    body = document.get('body', {})
    for content in body.get('content', []):
        process_element(content)
    
    # Join all text with proper spacing
    full_text = ''.join(text_content)
    
    # Clean up extra whitespace
    import re
    full_text = re.sub(r'\n\s*\n', '\n\n', full_text)  # Multiple newlines to double newline
    full_text = re.sub(r'[ \t]+', ' ', full_text)  # Multiple spaces to single space
    
    return full_text.strip()

@app.get("/dashboard")  
async def dashboard(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):  
    if SKIP_DATABASE:
        return {
            "study_sets": [],
            "message": "Database mode is disabled. No study sets available."
        }
    study_sets = db.query(StudySet).filter(StudySet.user_id == current_user.id).all()  
    return {"study_sets": study_sets}  
  
@app.post("/dashboard/upload", status_code=201)
async def upload_file(
    file: UploadFile = File(...),
    title: str = Form(""),
    description: str = Form(""),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    print("=== Gemini /dashboard/upload endpoint called ===", flush=True)
    # Validate file size (10MB limit)
    MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
    content = await file.read(MAX_FILE_SIZE + 1)
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="File too large. Maximum size is 10MB.")

    # Rewind the file read pointer after reading for size validation
    await file.seek(0)
    content = await file.read() # Read the entire content again

    text_content = None
    if file.filename and file.filename.lower().endswith('.pdf') or (file.content_type and 'pdf' in file.content_type):
        # Extract text from PDF
        try:
            from io import BytesIO
            with BytesIO(content) as pdf_stream:
                reader = PyPDF2.PdfReader(pdf_stream)
                text_content = "\n".join(page.extract_text() or "" for page in reader.pages)
                if not text_content.strip():
                    raise HTTPException(status_code=400, detail="No extractable text found in PDF.")
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"PDF extraction failed: {str(e)}")
    else:
        try:
            text_content = content.decode('utf-8')
        except UnicodeDecodeError:
            try:
                # Try other common encodings
                for encoding in ['latin1', 'cp1252', 'iso-8859-1']:
                    try:
                        text_content = content.decode(encoding)
                        break
                    except UnicodeDecodeError:
                        continue
                if text_content is None:
                    raise HTTPException(status_code=400, detail="Could not decode file content with any supported encoding.")
            except Exception as e:
                raise HTTPException(status_code=400, detail=f"File encoding error: {str(e)}")

    flashcards_data = generate_flashcards_with_gemini(text_content)
    if not flashcards_data:
        # fallback to local NLP if Gemini fails
        flashcards_data = generate_flashcards_from_text(text_content)

    if not flashcards_data:
        raise HTTPException(status_code=500, detail="Failed to generate flashcards from your document.")

    if SKIP_DATABASE:
        # Store file content in memory for chat access
        file_id = str(uuid.uuid4())
        test_mode_files[file_id] = {
            'filename': file.filename or 'unknown',
            'content': text_content,
            'uploaded_at': time.time()
        }
        
        # Store flashcards in memory
        study_set_id = str(uuid.uuid4())
        test_mode_flashcards[study_set_id] = {
            'id': study_set_id,
            'title': file.filename.rsplit('.', 1)[0] if file.filename else "Untitled",
            'description': f"Generated from {file.filename or 'unknown file'}",
            'flashcards': flashcards_data,
            'created_at': time.time()
        }
        
        print(f"DEBUG: Stored flashcards in memory. Study set ID: {study_set_id}, Flashcards count: {len(flashcards_data)}")
        print(f"DEBUG: Current test_mode_flashcards keys: {list(test_mode_flashcards.keys())}")
        
        # Return flashcards with temp_flashcards for localStorage
        return {
            "study_set_id": study_set_id,
            "flashcards_count": len(flashcards_data),
            "flashcards": flashcards_data,
            "message": "File uploaded and flashcards generated successfully!",
            "file_id": file_id,  # Return file ID for chat access
            "temp_flashcards": flashcards_data  # For localStorage compatibility
        }

    # Create study set
    study_set = StudySet(
        id=str(uuid.uuid4()),
        user_id=current_user.id,
        title=title or (file.filename.rsplit('.', 1)[0] if file.filename else "Untitled"),
        description=description or f"Generated from {file.filename or 'unknown file'}",
        is_public=False
    )
    db.add(study_set)
    db.commit()
    db.refresh(study_set)

    # Create flashcards
    for card_data in flashcards_data:
        flashcard = Flashcard(
            id=str(uuid.uuid4()),
            study_set_id=study_set.id,
            front_text=card_data['front'],
            back_text=card_data['back']
        )
        db.add(flashcard)

    # Record file upload with actual content
    uploaded_file = UploadedFile(
        id=str(uuid.uuid4()),
        user_id=current_user.id,
        filename=file.filename,
        file_url=f"processed-{int(time.time())}",
        file_type=file.content_type or "text/plain",
        file_size=len(content),
        processed=True,
        content=text_content
    )
    db.add(uploaded_file)

    db.commit()

    return {"study_set_id": study_set.id, "flashcards_count": len(flashcards_data)}

# Generate flashcards using Gemini API
def generate_flashcards_with_gemini(text):
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("Gemini API key not configured, falling back to local generation", flush=True)
        return None

    url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
    headers = {
        "x-goog-api-key": api_key,
        "Content-Type": "application/json"
    }
    
    # Create a proper prompt for flashcard generation
    prompt_text = f"""Generate 10 flashcards from the following study material. 
    Return ONLY a JSON array with objects containing 'front' and 'back' keys.
    The front should be a question and the back should be the answer.
    
    Study material:
    {text[:3000]}  # Limit text to avoid token limits
    
    Example format:
    [
        {{"front": "What is photosynthesis?", "back": "The process by which plants convert sunlight into energy"}},
        {{"front": "What are the main components of a cell?", "back": "Nucleus, cytoplasm, cell membrane, and organelles"}}
    ]"""
    
    prompt = {
        "contents": [{
            "parts": [{"text": prompt_text}]
        }]
    }
    
    print("Attempting to generate flashcards with Gemini API", flush=True)
    try:
        response = requests.post(url, headers=headers, json=prompt, timeout=30)
        print(f"Gemini API Status Code: {response.status_code}", flush=True)
        
        if response.status_code != 200:
            print(f"Gemini API error: {response.text}", flush=True)
            return None
            
        data = response.json()
        import json as pyjson
        
        for candidate in data.get("candidates", []):
            for part in candidate.get("content", {}).get("parts", []):
                try:
                    response_text = part.get("text", "").strip()
                    # Try to extract JSON from the response
                    if response_text.startswith("["):
                        flashcards = pyjson.loads(response_text)
                    else:
                        # Look for JSON array in the response
                        start_idx = response_text.find("[")
                        end_idx = response_text.rfind("]")
                        if start_idx != -1 and end_idx != -1:
                            json_str = response_text[start_idx:end_idx+1]
                            flashcards = pyjson.loads(json_str)
                        else:
                            continue
                    
                    if isinstance(flashcards, list) and all(
                        isinstance(card, dict) and 'front' in card and 'back' in card 
                        for card in flashcards
                    ):
                        print(f"Successfully generated {len(flashcards)} flashcards", flush=True)
                        return flashcards
                except Exception as e:
                    print(f"JSON parsing error: {e}", flush=True)
                    continue
                    
        print("No valid flashcards found in Gemini response", flush=True)
        return None
        
    except requests.exceptions.RequestException as e:
        print(f"Gemini API request error: {e}", flush=True)
        return None
    except Exception as e:
        print(f"Unexpected error in Gemini flashcard generation: {e}", flush=True)
        return None

@app.get("/dashboard/study-sets/{study_set_id}")  
async def get_study_set(  
    study_set_id: str,  
    current_user: User = Depends(get_current_user),  
    db: Session = Depends(get_db)  
):  
    if SKIP_DATABASE:
        raise HTTPException(status_code=404, detail="Database mode is disabled. Study sets are not available.")
    
    study_set = db.query(StudySet).filter(  
        StudySet.id == study_set_id,  
        StudySet.user_id == current_user.id  
    ).first()  
      
    if not study_set:  
        raise HTTPException(status_code=404, detail="Study set not found")  
      
    flashcards = db.query(Flashcard).filter(Flashcard.study_set_id == study_set_id).all()  
      
    return {  
        "study_set": study_set,  
        "flashcards": flashcards  
    }  

  
if __name__ == "__main__":  
    import uvicorn  
    uvicorn.run(app, host="0.0.0.0", port=8000)
