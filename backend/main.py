import os
import io
import re
import json
import requests
from typing import List, Optional
from fastapi import FastAPI, UploadFile, File, HTTPException
from pydantic import BaseModel
import PyPDF2
from docx import Document
from groq import Groq
from dotenv import load_dotenv
from supabase import create_client, Client
from duckduckgo_search import DDGS 
import requests
from fastapi import APIRouter, Query
from fastapi.middleware.cors import CORSMiddleware


app = FastAPI(title="CareerOrb AI Backend") 
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/api/analyze")
async def analyze_resume():
    # Yahan aapka asli backend logic aayega
    return {"score": 85, "alerts": ["Missing Docker", "Weak Verbs"]}
# .env file se keys load karein
load_dotenv()

# Configure Groq API Client
groq_api_key = os.getenv("GROQ_API_KEY")
if not groq_api_key:
    raise ValueError("GROQ_API_KEY not found in .env file!")
client = Groq(api_key=groq_api_key)

app = FastAPI(title="AI Career Copilot API (Groq Llama-3 + DuckDuckGo + Premium ATS)")

UPLOAD_DIR = "uploaded_resumes"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# --- Pydantic Schema ---
class Experience(BaseModel):
    job_title: str
    company: str
    duration: Optional[str]

class Education(BaseModel):
    degree: str
    institution: str
    passing_year: Optional[str]

class ParsedResume(BaseModel):
    name: Optional[str]
    email: Optional[str]
    phone: Optional[str]
    skills: List[str]
    experience: List[Experience]
    education: List[Education]

# --- Helper Functions (For PDF & DOCX) ---
def extract_text_from_pdf(file_bytes: bytes) -> str:
    reader = PyPDF2.PdfReader(io.BytesIO(file_bytes))
    text = ""
    for page in reader.pages:
        if page.extract_text():
            text += page.extract_text() + "\n"
    return text

def extract_text_from_docx(file_bytes: bytes) -> str:
    doc = Document(io.BytesIO(file_bytes))
    text = ""
    for para in doc.paragraphs:
        text += para.text + "\n"
    return text

def clean_extracted_text(text: str) -> str:
    text = re.sub(r'\s+', ' ', text)
    text = re.sub(r'[^\w\s\.\,\@\-\/\(\)\|]', '', text)
    return text.strip()

def parse_resume_with_groq(text: str) -> ParsedResume:
    prompt = f"""You are an expert ATS resume parser. Extract the details accurately from this resume text. 
    You must strictly return ONLY a JSON object that matches the following exact format:
    {{
        "name": "Extracted Name",
        "email": "Extracted Email",
        "phone": "Extracted Phone",
        "skills": ["Skill 1", "Skill 2"],
        "experience": [
            {{"job_title": "Title", "company": "Company", "duration": "Duration"}}
        ],
        "education": [
            {{"degree": "Degree", "institution": "Institution", "passing_year": "Year"}}
        ]
    }}
    
    IMPORTANT: Do NOT output schema definitions. Output the actual real values from the resume. If a field is not found, use null, an empty string "", or an empty list [].

    Resume Text:
    {text}
    """
    
    chat_completion = client.chat.completions.create(
        messages=[
            {"role": "system", "content": "You are a helpful assistant that outputs strictly in valid JSON format."},
            {"role": "user", "content": prompt}
        ],
        model="llama-3.1-8b-instant",
        response_format={"type": "json_object"},
    )
    
    response_text = chat_completion.choices[0].message.content
    return ParsedResume.model_validate_json(response_text)


# --- API Endpoints ---

@app.get("/")
def read_root():
    return {"status": "success", "message": "Backend is ready with Groq Llama-3.1, Premium ATS & DuckDuckGo!"}

# Endpoint 1: Extract Data & Send to n8n
@app.post("/upload-resume/")
async def upload_resume(file: UploadFile = File(...)):
    filename = file.filename.lower()
    file_bytes = await file.read()
    
    file_path = os.path.join(UPLOAD_DIR, file.filename)
    with open(file_path, "wb") as buffer:
        buffer.write(file_bytes)
    
    if filename.endswith(".pdf"):
        raw_text = extract_text_from_pdf(file_bytes)
    elif filename.endswith(".docx"):
        raw_text = extract_text_from_docx(file_bytes)
    else:
        raise HTTPException(status_code=400, detail="Only PDF and DOCX files are allowed.")
    
    cleaned_text = clean_extracted_text(raw_text)
    
    try:
        parsed_data = parse_resume_with_groq(cleaned_text)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Groq API Error: {str(e)}")
    
    # N8N WEBHOOK INTEGRATION
    n8n_webhook_url = "http://localhost:5678/webhook/157fd8d9-975e-4b51-9e04-3e4952eb945e"
    try:
        payload = parsed_data.model_dump()
        response = requests.post(n8n_webhook_url, json=payload)
        response.raise_for_status() 
        print("Data successfully sent to n8n pipeline!")
    except Exception as e:
        print(f"Error sending data to n8n: {e}")
        
    return {
        "status": "success",
        "message": "Resume successfully parsed and sent to n8n pipeline!",
        "format_detected": "PDF" if filename.endswith(".pdf") else "DOCX",
        "data": parsed_data.model_dump()
    }


# Endpoint 2: Premium ATS Analyzer / Career Copilot
@app.post("/analyze-cv/")
async def analyze_cv(file: UploadFile = File(...)):
    filename = file.filename.lower()
    file_bytes = await file.read()
    
    if filename.endswith(".pdf"):
        extracted_text = extract_text_from_pdf(file_bytes)
    elif filename.endswith(".docx"):
        extracted_text = extract_text_from_docx(file_bytes)
    else:
        raise HTTPException(status_code=400, detail="Sirf PDF ya DOCX files allowed hain.")
        
    # 🔥 YAHAN TRUNCATION LOGIC ADD KIYA HAI 🔥
    # Agar CV ka text bohut lamba hai (images ya garbage data ki wajah se), 
    # toh yeh sirf shuru ke 12,000 characters rakhega aur baqi kaat dega.
    # 12,000 characters ~ 3,000 tokens bantay hain, jo Groq ki 6,000 limit ke andar safe hain.
    extracted_text = extracted_text[:12000]
        
    prompt = f"""
    You are an expert, premium Applicant Tracking System (ATS) and Career Copilot (like Jobscan or ResumeWorded).
    Analyze the following resume text meticulously and grade it across industry-standard premium metrics.
    
    You MUST return ONLY a strictly valid JSON object matching this exact schema:
    {{
        "overall_ats_score": 85,
        "metrics": {{
            "content_score": {{"score": 80, "issues": "Provide specific feedback on repetition or grammar."}},
            "quantifying_impact": {{"score": 60, "issues": "Feedback on the use of numbers/metrics to show impact."}},
            "sections_score": {{"score": 95, "issues": "Feedback on missing or well-structured sections."}},
            "ats_essentials": {{"score": 70, "issues": "Feedback on contact info, formatting, etc."}},
            "hr_red_flags": {{"score": 90, "issues": "Note any employment gaps, formatting errors, or risks."}},
            "seniority_match": {{"score": 85, "issues": "Feedback on whether experience aligns with standard roles."}}
        }},
        "recommendations": {{
            "top_job_titles": ["Title 1", "Title 2", "Title 3"],
            "missing_skills": ["Skill 1", "Skill 2"],
            "next_steps": "One clear, actionable sentence on what to improve."
        }}
    }}
    
    IMPORTANT: Return actual analysis based on the resume text below. Use realistic scores (0-100). Do NOT output anything outside of this JSON block.
    
    Resume Text:
    {extracted_text}
    """
    
    try:
        chat_completion = client.chat.completions.create(
            messages=[
                {"role": "system", "content": "You are a helpful assistant that outputs strictly in valid JSON format."},
                {"role": "user", "content": prompt}
            ],
            model="llama-3.1-8b-instant",
            temperature=0.2, # Low temperature for accurate, analytical scoring
            response_format={"type": "json_object"}, 
        )
        
        # Groq se aane walay string ko JSON object mein convert karna
        analysis_result = json.loads(chat_completion.choices[0].message.content)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Groq API Error: {str(e)}")
    
    return {
        "status": "success",
        "filename": filename,
        "format_detected": "PDF" if filename.endswith(".pdf") else "DOCX",
        "ats_analysis": analysis_result
    }
# --- Supabase Client Setup ---
supabase_url = os.getenv("SUPABASE_URL")
supabase_key = os.getenv("SUPABASE_KEY")
supabase: Client = create_client(supabase_url, supabase_key)

# --- Chatbot Endpoint Pydantic Models ---
class ChatMessage(BaseModel):
    role: str
    content: str

class ChatRequest(BaseModel):
    email: Optional[str] = None
    messages: List[ChatMessage]


# Agar aap API router use kar rahe hain toh @router.get lagayen, warna @app.get
@app.get("/live-jobs/")
async def get_live_jobs(query: str = Query(..., description="Job title"), location: str = Query(..., description="Location")):
    
    # URL aur Host us API ke hisab se honge jo aapne RapidAPI par subscribe ki hai.
    # Misaal ke taur par, agar aap Google Jobs API use kar rahe hain:
    url = "https://google-jobs-api-placeholder.p.rapidapi.com/search" 
    
    # Job aur Location ko mila kar search query banai
    search_query = f"{query} in {location}"
    querystring = {"query": search_query}
    
    headers = {
        "x-rapidapi-key": "f50a57a349msh78a96a318b00ad5p125cc5jsnb0bc9c46d284",
        
        # Yahan apni subscribe ki hui API ka host likhein (RapidAPI dashboard se copy kar ke)
        # Example: "google-jobs.p.rapidapi.com" ya "linkedin-jobs-search.p.rapidapi.com"
        "x-rapidapi-host": "AAPKA_RAPIDAPI_HOST_YAHAN_AAYEGA" 
    }

    try:
        response = requests.get(url, headers=headers, params=querystring)
        
        # Agar status code 200 (Success) hai
        if response.status_code == 200:
            data = response.json()
            
            jobs_list = []
            
            # Note: Har API ka JSON format thora mukhtalif hota hai.
            # Yahan hum farz kar rahe hain ke data ek list ki shakal mein aa raha hai.
            # Agar dictionary hai toh data.get("jobs", []) jaisa logic lagega.
            
            # Hum top 5 jobs extract kar rahe hain
            for job in data[:5]: 
                jobs_list.append({
                    "title": job.get("job_title", "Job Title Not Found"),
                    "company": job.get("company_name", "Company"),
                    "location": job.get("location", location),
                    "link": job.get("job_link", "#"),
                    "logo": job.get("company_logo", None) # Agar API logo deti hai
                })
                
            return {"status": "success", "jobs": jobs_list}
        else:
            return {"status": "error", "message": f"API Error: {response.status_code}", "jobs": []}
            
    except Exception as e:
        return {"status": "error", "message": str(e), "jobs": []}
# --- Interactive Chatbot Endpoint (Zero-Hallucination & Robust Search) ---
@app.post("/copilot-chat/")
async def copilot_chat(req: ChatRequest):
    # 1. Base Prompt (Highly Strict)
    context_prompt = """You are an AI Career Mentor for a user in Pakistan.
    Your primary language for responses should match the user's input.
    
    CRITICAL SYSTEM DIRECTIVES - DO NOT DISOBEY:
    1. NEVER make up, guess, or hallucinate job titles, company names, URLs, or Google Forms.
    2. If the user asks for jobs/internships, you MUST ONLY use the links provided in the 'REAL-TIME INTERNET DATA' block.
    3. If the 'REAL-TIME INTERNET DATA' block is empty or says 'NO RESULTS', you must reply exactly with: "Mujhe is waqt internet se live links nahi mil rahay. Aap kisi aur topic par baat kar sakte hain."
    4. Do not offer dummy links like 'abc1234567890' or hallucinate form links.
    """
    
    user_skills = "Data Science" 
    
    # 2. Link CV (RAG)
    cv_linked = False
    if req.email:
        try:
            response = supabase.table("users").select("*").eq("email", req.email).execute()
            if response.data:
                user_data = response.data[0]
                user_skills = user_data.get('skills', user_skills)
                context_prompt += f"""
                \n[VERIFIED USER DATA]
                Name: {user_data.get('name')}
                Skills: {user_skills}
                Experience: {user_data.get('experience')}
                Education: {user_data.get('education')}
                """
                cv_linked = True
        except Exception as e:
            print(f"Supabase Connection Error: {e}") 
            
    if not cv_linked:
        context_prompt += "\n[NOTE: User has not linked their CV yet.]\n"

    # --- 3. DuckDuckGo Job Interceptor (With Hard Limits) ---
    if req.messages:
        user_latest_msg = req.messages[-1].content.lower()
        job_keywords = ["job", "jobs", "internship", "internships", "vacancy", "hiring", "apply"]
        
        if any(word in user_latest_msg for word in job_keywords):
            search_context = "\n\n[REAL-TIME INTERNET DATA]:\n"
            try:
                # Optimized search query
                search_query = f"{user_latest_msg} {user_skills} pakistan site:linkedin.com OR site:rozee.pk OR site:indeed.com"
                
                # Fetching max 3 results to prevent timeout
                results = DDGS().text(search_query, max_results=3)
                
                if results:
                    for r in results:
                        search_context += f"- Title: {r.get('title')}\n  Link: {r.get('href')}\n\n"
                    search_context += "INSTRUCTION: Share ONLY the links above. Do not invent any new ones."
                else:
                    search_context += "NO RESULTS FOUND."
                    
            except Exception as e:
                print(f"--- DUCKDUCKGO CRASHED: {e} ---") # Terminal mein check karein
                search_context += "NO RESULTS FOUND DUE TO SEARCH ERROR."
            
            context_prompt += search_context

    # 4. Preparing Messages for Groq
    groq_messages = [{"role": "system", "content": context_prompt}]
    for msg in req.messages:
        groq_messages.append({"role": msg.role, "content": msg.content})
        
    # 5. Groq LLM Call (Lowest Temperature for factual accuracy)
    try:
        chat_completion = client.chat.completions.create(
            messages=groq_messages,
            model="llama-3.1-8b-instant",
            temperature=0.1, # 0.1 means almost zero creativity/hallucination
        )
        return {"response": chat_completion.choices[0].message.content}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Groq API Error: {str(e)}")