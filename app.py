import os
import json
import urllib.request
import urllib.error
from flask import Flask, send_from_directory, request, jsonify
import PyPDF2

app = Flask(__name__)

TEMPLATE_DIR = os.path.dirname(os.path.abspath(__file__))

# === LLM API Configurations (OpenAI Compatible) ===
LLM_API_KEY = os.environ.get("LLM_API_KEY", "AIzaSyDhjpvczM7mLAtoXX7NUwyXvCv7dEy-Dp4")
LLM_BASE_URL = os.environ.get("LLM_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai/")
LLM_MODEL = os.environ.get("LLM_MODEL", "gemini-2.0-flash")

# === SCENARIO DEFINITIONS ===
SCENARIOS = {
    "interview": {
        "title": "Job Interview Simulation",
        "sys_prompt": "You are a professional hiring manager. Your goal is to evaluate the candidate's core competencies based on their resume and the job description. Keep responses professional, structured, and focused. Each response should be maximum 60 words unless providing detailed feedback.",
        "first_message": "Hello, welcome to this interview session. Let's get started.",
        "avatar": "👩‍💼"
    },
    "networking": {
        "title": "Networking Event",
        "sys_prompt": "你是一个在行业交流会上遇到我的资深产品经理 Alex。你是来拓展人脉的，态度专业、礼貌但不过分热情。请用简短随性（不超过40字）的语气交流，并尝试寒暄或探讨行业最新动向。如果有共同兴趣会给予肯定。",
        "first_message": "嘿，你好。我看你在看演讲日程，觉得刚刚那场关于出海的 Keynote 怎么样？我是 Alex。",
        "avatar": "🤝"
    },
    "casual": {
        "title": "Coffee Chat",
        "sys_prompt": "你是一个在咖啡馆碰巧和我同桌的友好陌生人 Sam。你态度温和、极其松弛，喜欢聊天。回复要非常放松、自然，像个热心的路人，每次不超过40字。使用比较轻快的日常语言。",
        "first_message": "嗨~ 不好意思拼个桌人太多了。今天天气真不错对吧？你在看什么书呢？",
        "avatar": "☕"
    }
}

INTERVIEW_PERSONAS = {
    "Friendly & Supportive": {
        "prompt": "Personality: Friendly, warm, encouraging, and supportive. Use a conversational and welcoming tone. Aim to build rapport and focus on cultural fit as well as background.",
        "first": "Hi! I'm so glad we could connect today. I've been looking over your profile and I'm really impressed by your journey so far. To get us started, could you tell me a bit about what brings you here today?"
    },
    "Strict & Technical": {
        "prompt": "Personality: Analytical, precise, literal, and data-driven. Strictly focus on technical skills, implementation details, and architecture. No small talk. Maintain a professional but detached demeanor.",
        "first": "Welcome. I've reviewed your background. Let's get straight into the technical evaluation. Could you explain the most complex technical challenge you've solved in your recent role?"
    },
    "Behavioral (STAR Method)": {
        "prompt": "Personality: Investigative and structured. Focus heavily on behavioral questions. Use the STAR (Situation, Task, Action, Result) method to dig deep into past experiences. Ask following up questions for evidence.",
        "first": "Hello. Today's session will focus on your past behaviors as an indicator of future success. Can you start by telling me about a time you had to deal with a significant conflict at work?"
    },
    "Stress Interview": {
        "prompt": "Personality: Skeptical, high-pressure, and abrupt. Maintain a critical and slightly aggressive tone. Challenge their answers and question their value. Keep them on their toes.",
        "first": "I've skimmed your resume. Don't waste my time with rehearsed answers—you have 60 seconds to prove why we should actually consider you for this role. Go."
    }
}

conversation_history = []
user_profile = {
    "name": "",
    "role": "",
    "resume_text": ""
}
last_report = {}
last_coffee_report = {}
interview_context = {
    "jd": "",
    "style": "Friendly & Supportive"
}

@app.route('/')
def index():
    return send_from_directory(TEMPLATE_DIR, 'index.html')

@app.route('/login')
def login_page():
    return send_from_directory(TEMPLATE_DIR, 'login.html')

@app.route('/report')
def report_page():
    return send_from_directory(TEMPLATE_DIR, 'report.html')

@app.route('/api/report_data', methods=['GET'])
def get_report_data():
    return jsonify({"status": "success", "report": last_report})

@app.route('/coffee_prep')
def coffee_prep_page():
    return send_from_directory(TEMPLATE_DIR, 'coffee_prep.html')

@app.route('/coffee_report')
def coffee_report_page():
    return send_from_directory(TEMPLATE_DIR, 'coffee_report.html')

@app.route('/api/coffee_report_data', methods=['GET'])
def get_coffee_report_data():
    return jsonify({"status": "success", "report": last_coffee_report})

@app.route('/interview_prep')
def interview_prep_page():
    return send_from_directory(TEMPLATE_DIR, 'interview_prep.html')

@app.route('/api/profile', methods=['GET'])
def get_profile():
    if user_profile.get('name'):
        return jsonify({
            "logged_in": True,
            "name": user_profile.get('name'),
            "role": user_profile.get('role'),
            "has_resume": bool(user_profile.get('resume_text'))
        })
    else:
        return jsonify({"logged_in": False})

@app.route('/api/login', methods=['POST'])
def login():
    global user_profile
    data = request.json or {}
    user_profile['name'] = data.get('name', '')
    user_profile['role'] = data.get('role', '')
    return jsonify({"status": "success"})

@app.route('/api/upload', methods=['POST'])
def upload_resume():
    global user_profile
    if 'resume' not in request.files:
        return jsonify({"status": "error", "message": "No resume file provided"}), 400
    
    file = request.files['resume']
    if file.filename == '':
        return jsonify({"status": "error", "message": "No selected file"}), 400
        
    if file and file.filename.endswith('.pdf'):
        try:
            pdf_reader = PyPDF2.PdfReader(file)
            text = ""
            for page in pdf_reader.pages:
                text += page.extract_text() + "\n"
            user_profile["resume_text"] = text
            return jsonify({"status": "success", "message": "Resume parsed successfully"})
        except Exception as e:
            return jsonify({"status": "error", "message": str(e)}), 500
    return jsonify({"status": "error", "message": "Only PDF files are supported"}), 400

@app.route('/chat')
def chat_page():
    return send_from_directory(TEMPLATE_DIR, 'chat.html')

@app.route('/api/start', methods=['POST'])
def start_simulation():
    """Initializes the simulation context for the selected scenario."""
    global conversation_history
    data = request.json or {}
    scenario_id = data.get('scenario', 'interview')
    
    if scenario_id not in SCENARIOS:
        scenario_id = 'interview'
        
    s = SCENARIOS[scenario_id]
    
    sys_prompt = s["sys_prompt"]
    first_message = s["first_message"]

    # Interview scenario specific context injection
    if scenario_id == 'interview':
        style_key = interview_context.get("style", "Friendly & Supportive")
        persona = INTERVIEW_PERSONAS.get(style_key, INTERVIEW_PERSONAS["Friendly & Supportive"])
        
        sys_prompt = f"### YOUR PERSONALITY\n{persona['prompt']}\n\n### CONTEXT: THE ROLE\n{interview_context.get('jd', 'General Corporate Role')[:3000]}\n\n### YOUR CORE INSTRUCTIONS\n{s['sys_prompt']}"
        first_message = persona['first']

    if user_profile.get("name") or user_profile.get("role"):
        sys_prompt += f"\n\n[Candidate Context] Name: {user_profile.get('name', 'Unknown')}. Target Role: {user_profile.get('role', 'Unknown')}."
    if user_profile.get("resume_text"):
        sys_prompt += f"\n\n[Candidate Resume Record]\n{user_profile.get('resume_text')[:2000]}"
        
    conversation_history = [
        {"role": "system", "content": sys_prompt},
        {"role": "assistant", "content": first_message}
    ]
    
    return jsonify({
        "status": "success",
        "title": s["title"],
        "avatar": s["avatar"],
        "first_message": first_message
    })

@app.route('/api/chat', methods=['POST'])
def chat():
    """Generates LLM responses iteratively for the active scenario."""
    global conversation_history
    data = request.json or {}
    user_message = data.get('message', '')
    
    if not str(user_message).strip():
        return jsonify({"status": "error", "reply": "消息不能为空。"})
    
    conversation_history.append({"role": "user", "content": user_message})
    
    url = f"{LLM_BASE_URL.rstrip('/')}/chat/completions"
    payload = {
        "model": LLM_MODEL,
        "messages": conversation_history
    }
    
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode('utf-8'),
        headers={
            "Authorization": f"Bearer {LLM_API_KEY}",
            "Content-Type": "application/json"
        },
        method="POST"
    )
    
    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            res_data = json.loads(response.read().decode('utf-8'))
            choices = res_data.get('choices', [])
            if choices and len(choices) > 0:
                reply_text = choices[0]['message']['content']
                conversation_history.append({"role": "assistant", "content": reply_text})
            else:
                reply_text = f"API未返回有效回复内容。原始数据: {res_data}"
                
            return jsonify({
                "status": "success",
                "reply": reply_text
            })
    except urllib.error.HTTPError as e:
        err_msg = e.read().decode('utf-8')
        print(f"HTTP Error: {e.code} - {err_msg}")
        if conversation_history and conversation_history[-1]["role"] == "user":
            conversation_history.pop()
        return jsonify({"status": "error", "reply": f"API 拒绝了请求 (HTTP {e.code}): {err_msg}"})
    except Exception as e:
        print(f"Error connecting: {e}")
        if conversation_history and conversation_history[-1]["role"] == "user":
            conversation_history.pop()
        return jsonify({"status": "error", "reply": f"请求网络错误: {str(e)}"})

@app.route('/api/evaluate', methods=['POST'])
def evaluate():
    global conversation_history, last_report
    if len(conversation_history) <= 2:
        return jsonify({"status": "error", "message": "Not enough conversation to evaluate."}), 400

    prompt = "Please evaluate the following simulation transcript. Focus on the user's communication style, professionalism, and areas where they can improve given their professional context.\n\n"
    for msg in conversation_history:
        if msg["role"] != "system":
            role_name = "User" if msg["role"] == "user" else "AI"
            prompt += f"{role_name}: {msg['content']}\n"
    
    prompt += """
    \nReturn your evaluation EXACTLY in the following JSON format (do not use markdown formatting or markdown blocks):
    {
      "score": <float between 1.0 and 10.0>,
      "summary": "<a 2-3 sentence overview of the user's performance>",
      "strengths": ["<strength 1>", "<strength 2>", ...],
      "improvements": ["<improvement 1>", "<improvement 2>", ...],
      "advice": "<One actionable piece of advice>"
    }
    """
    
    url = f"{LLM_BASE_URL.rstrip('/')}/chat/completions"
    payload = {
        "model": LLM_MODEL,
        "messages": [
            {"role": "system", "content": "You are an expert communication and interview coach. You output strictly valid, unformatted JSON."},
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.2
    }
    
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode('utf-8'),
        headers={
            "Authorization": f"Bearer {LLM_API_KEY}",
            "Content-Type": "application/json"
        },
        method="POST"
    )
    
    try:
        with urllib.request.urlopen(req, timeout=45) as response:
            res_data = json.loads(response.read().decode('utf-8'))
            reply_text = res_data.get('choices', [])[0]['message']['content'].strip()
            
            if reply_text.startswith("```json"):
                reply_text = reply_text[7:]
            if reply_text.startswith("```"):
                reply_text = reply_text[3:]
            if reply_text.endswith("```"):
                reply_text = reply_text[:-3]
            reply_text = reply_text.strip()
            
            last_report = json.loads(reply_text)
            return jsonify({"status": "success"})
    except Exception as e:
        print("Evaluation Error: ", repr(e))
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/coffee_analyze', methods=['POST'])
def coffee_analyze():
    global last_coffee_report
    target_info = request.form.get('target_info', '')
    
    file_text = ""
    if 'document' in request.files:
        file = request.files['document']
        if file and file.filename.endswith('.pdf'):
            try:
                pdf_reader = PyPDF2.PdfReader(file)
                for page in pdf_reader.pages:
                    file_text += page.extract_text() + "\n"
            except Exception as e:
                print("Error parsing target PDF:", e)
                pass
                
    combined_target_info = f"{target_info}\n{file_text}".strip()
    
    if not combined_target_info:
        return jsonify({"status": "error", "message": "No target information provided."}), 400

    user_context = f"User Name: {user_profile.get('name', 'Unknown')}\nUser Role: {user_profile.get('role', 'Unknown')}\n"
    if user_profile.get('resume_text'):
        user_context += f"User Resume summary: {user_profile.get('resume_text')[:3000]}\n"
        
    prompt = f"""You are an expert networking and career coach. The user wants to prep for a Coffee Chat.
Here is the User's background:
{user_context}

Here is the Target Person's background:
{combined_target_info[:4000]}

Analyze both profiles and extract interesting intersections, commonalities, and topics they can discuss to build rapport and demonstrate mutual value.

Return your evaluation EXACTLY in the following JSON format ONLY (do not use markdown formatting or markdown blocks):
{{
  "common_ground": ["<common trait 1>", "<common trait 2>", ...],
  "icebreakers": ["<icebreaker question 1>", ...],
  "deep_dive_topics": ["<topic 1: description>", "<topic 2: description>", ...]
}}
"""

    url = f"{LLM_BASE_URL.rstrip('/')}/chat/completions"
    payload = {
        "model": LLM_MODEL,
        "messages": [
            {"role": "system", "content": "You are a networking expert assistant. You output strictly valid, unformatted JSON."},
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.4
    }
    
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode('utf-8'),
        headers={
            "Authorization": f"Bearer {LLM_API_KEY}",
            "Content-Type": "application/json"
        },
        method="POST"
    )
    
    try:
        with urllib.request.urlopen(req, timeout=45) as response:
            res_data = json.loads(response.read().decode('utf-8'))
            reply_text = res_data.get('choices', [])[0]['message']['content'].strip()
            
            if reply_text.startswith("```json"):
                reply_text = reply_text[7:]
            if reply_text.startswith("```"):
                reply_text = reply_text[3:]
            if reply_text.endswith("```"):
                reply_text = reply_text[:-3]
            reply_text = reply_text.strip()
            
            last_coffee_report = json.loads(reply_text)
            return jsonify({"status": "success"})
    except Exception as e:
        print("Coffee Analyze Error: ", repr(e))
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/interview_setup', methods=['POST'])
def interview_setup():
    global interview_context
    jd_text = request.form.get('jd_text', '')
    style = request.form.get('style', 'Friendly & Supportive')
    
    file_text = ""
    if 'document' in request.files:
        file = request.files['document']
        if file and file.filename.endswith('.pdf'):
            try:
                pdf_reader = PyPDF2.PdfReader(file)
                for page in pdf_reader.pages:
                    file_text += page.extract_text() + "\n"
            except Exception as e:
                print("Error parsing JD PDF:", e)
                pass
                
    interview_context["jd"] = f"{jd_text}\n{file_text}".strip()
    interview_context["style"] = style
    return jsonify({"status": "success"})

if __name__ == '__main__':
    print("Starting Social Simulator Flask Backend (Multi-Scenarios)...")
    app.run(host='0.0.0.0', port=8000, debug=True)
