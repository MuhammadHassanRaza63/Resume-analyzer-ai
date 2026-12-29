import os
from supabase import create_client, Client

# 1. Supabase Connection
url: str = os.environ.get("SUPABASE_URL")
key: str = os.environ.get("SUPABASE_KEY")
supabase: Client = create_client(url, key)

def analyze_candidate_profile(email: str):
    # 2. Database se candidate ka data uthana
    response = supabase.table("users").select("*").eq("email", email).execute()
    
    if not response.data:
        return "Candidate not found in database."
    
    candidate_data = response.data[0]
    
    # 3. LLM ke liye Prompt tayyar karna
    prompt = f"""
    You are an AI Career Copilot. Analyze the following candidate profile:
    Name: {candidate_data['name']}
    Skills: {candidate_data['skills']}
    Experience: {candidate_data['experience']}
    Education: {candidate_data['education']}
    
    Please provide:
    1. A brief profile summary.
    2. Top 3 recommended job titles.
    3. Missing skills or areas of improvement (Skill Gap Analysis).
    """
    
    # 4. Yahan hum apne LLM (e.g., Gemini / OpenAI) ko call karenge
    # ai_response = llm.invoke(prompt)
    # return ai_response

    return prompt # Abhi test ke liye sirf prompt return kar rahe hain