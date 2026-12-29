import streamlit as st
import requests

# Page Configuration
st.set_page_config(page_title="AI Career Copilot Chat", page_icon="🤖", layout="wide")
st.title("🤖 AI Career Copilot (Interactive Mode)")

# Initialize session state for email if not exists
if "email" not in st.session_state:
    st.session_state.email = ""

# --- Sidebar: Profile Management ---
with st.sidebar:
    st.header("👤 Profile Management")
    uploaded_file = st.file_uploader("1. Upload CV to Database", type=["pdf", "docx"])
    
    if uploaded_file and st.button("💾 Save Profile via n8n", use_container_width=True):
        with st.spinner("AI CV parh raha hai aur data save kar raha hai..."):
            files = {"file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)}
            res = requests.post("http://127.0.0.1:8000/upload-resume/", files=files)
            
            if res.status_code == 200:
                # Backend se JSON data uthana
                extracted_data = res.json().get("data", {})
                detected_email = extracted_data.get("email")
                
                # Agar email mil gayi toh usay automatically session mein save kar lo
                if detected_email:
                    st.session_state.email = detected_email
                    st.success(f"✅ Profile Saved! Auto-detected Email: {detected_email}")
                else:
                    st.warning("Profile saved, but CV mein email nahi mili. Please manually enter karein.")
            else:
                st.error("Error saving profile.")
            
    st.divider()
    
    st.markdown("### 🧠 Link Your Data")
    st.info("System automatically email detect kar lega. Aap isay change bhi kar sakte hain.")
    
    # Text input ko session_state.email ke sath sync kar diya (Auto-fill yahan hoga)
    user_email = st.text_input("Candidate Email", value=st.session_state.email, placeholder="hamza_munir@example.com")
    # Agar user manually change kare toh update kar lo
    st.session_state.email = user_email

# --- Main Chat Area ---

if "messages" not in st.session_state:
    st.session_state.messages = []
    st.session_state.messages.append({
        "role": "assistant", 
        "content": "Assalam o Alaikum! Main aap ka AI Career Copilot hoon. Aap mujh se apni CV review karwa sakte hain, mock interview de sakte hain, ya market trends par baat kar sakte hain. Shuru karein?"
    })

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

if prompt := st.chat_input("Type your message here..."):
    
    st.chat_message("user").markdown(prompt)
    st.session_state.messages.append({"role": "user", "content": prompt})

    with st.spinner("AI is thinking..."):
        payload = {
            "email": st.session_state.email if st.session_state.email else None,
            "messages": st.session_state.messages
        }
        
        try:
            response = requests.post("http://127.0.0.1:8000/copilot-chat/", json=payload)
            if response.status_code == 200:
                ai_response = response.json()["response"]
                
                with st.chat_message("assistant"):
                    st.markdown(ai_response)
                
                st.session_state.messages.append({"role": "assistant", "content": ai_response})
            else:
                st.error(f"Backend Error: {response.status_code}")
        except Exception as e:
            st.error(f"Connection Error! Ensure backend is running. Details: {e}")