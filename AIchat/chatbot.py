import os
try:
    from dotenv import load_dotenv
except ImportError:
    def load_dotenv(dotenv_path=None):
        pass
import google.generativeai as genai

from database import (
    get_all_courses,
    search_course,
    get_faq_answer,
    save_unknown_question,
    get_learned_knowledge,
    save_learned_fact
)

# Initialize Gemini
env_path = os.path.join(os.path.dirname(__file__), '.env')
load_dotenv(dotenv_path=env_path)
api_key = os.getenv("GOOGLE_API_KEY")

if api_key:
    genai.configure(api_key=api_key.strip())

def format_course(course):
    if not course:
        return "Sorry, I could not find that course."

    return f"""
<div class="course-detail">
    <b>🎓 {course[1]}</b><br>
    ⏱️ <b>Duration:</b> {course[2]}<br>
    💰 <b>Fee:</b> {course[3]}<br>
    📋 <b>Requirements:</b> {course[4]}<br>
    🚀 <b>Career:</b> {course[5]}
</div>
"""

def get_bot_response(user_input):
    message = user_input.lower().strip()
    
    # --- LAYER 1: STATIC FACTS / GREETINGS ---
    greetings = {
        "hi": "Hello! I am your EduLearn Assistant. How can I help you with your educational journey today? 😊",
        "hello": "Hi there! Welcome to EduLearn. I'm here to assist with course details and inquiries.",
        "hey": "Hey! Need help finding the right course? Ask me anything!",
        "thanks": "You're very welcome! Let me know if you need anything else.",
        "thank you": "Happy to help! Good luck with your studies.",
        "bye": "Goodbye! Hope to see you again soon at EduLearn.",
        "who are you": "I am the EduLearn Virtual Assistant, specializing in educational consulting."
    }
    
    if message in greetings:
        return greetings[message]

    # --- LAYER 2: AUTOMATIC LEARNING (ML INTERACTION) ---
    # Detect learning patterns: "Actually, X is Y", "Remember that X is Y", "X is Y"
    learning_patterns = ["actually,", "remember that", "did you know that"]
    for pattern in learning_patterns:
        if pattern in message:
            fact_part = message.split(pattern)[-1].strip()
            if " is " in fact_part:
                category, fact = fact_part.split(" is ", 1)
                save_learned_fact(category.strip(), fact.strip(), user_input)
                return f"🧠 <b>Got it!</b> I've learned that <i>{category.strip()}</i> is <i>{fact.strip()}</i>. I'll remember this for next time!"

    # --- LAYER 3: DYNAMIC FACTS (DATABASE - FAQs & COURSES) ---
    faq_answer = get_faq_answer(message)
    if faq_answer:
        return faq_answer

    if any(word in message for word in ["course", "available", "what do you have", "list", "packages"]):
        courses = get_all_courses()
        response = "<b>Our Premium Education Packages:</b><br><br>"
        for course in courses:
            response += f"🎓 <b>{course[1]}</b> - {course[2]} (Fee: {course[3]})<br>"
        response += "<br>Which one interests you? I can provide more details!"
        return response

    # Check for specific course keywords
    course_keywords = {
        "computing": "HND Computing",
        "hnd": "HND Computing",
        "business": "Diploma in Business",
        "management": "Diploma in Business",
        "english": "English Certificate",
        "ielts": "English Certificate",
        "it": "Diploma in IT",
        "technology": "Diploma in IT"
    }
    
    for kw, full_name in course_keywords.items():
        if kw in message:
            return format_course(search_course(full_name))

    # --- LAYER 4: LEARNED KNOWLEDGE ---
    learned_data = get_learned_knowledge()
    for category, fact in learned_data:
        if category.lower() in message:
            return f"💡 <b>From what I've learned:</b> {fact}"

    # --- LAYER 5: AI GENERATION (GEMINI) ---
    try:
        if api_key and len(api_key.strip()) > 5:
            # Automatic model rotation for better quota management
            preferred_models = ["gemini-1.5-flash", "gemini-2.0-flash", "gemini-flash-latest", "gemini-pro"]
            
            # Context for AI
            courses_list = get_all_courses()
            courses_context = ", ".join([c[1] for c in courses_list])
            
            prompt = f"""
            You are "EduLearn Assistant", a top-tier, professional and friendly educational consultant.
            Current available courses: {courses_context}.
            User's Query: "{user_input}"
            Instructions: Use HTML (<b>, <br>), keep it professional, and assist the user.
            """
            
            for model_name in preferred_models:
                try:
                    model = genai.GenerativeModel(model_name)
                    ai_response = model.generate_content(prompt)
                    return ai_response.text.strip()
                except Exception as model_err:
                    err_msg = str(model_err)
                    if "429" in err_msg or "404" in err_msg or "quota" in err_msg.lower():
                        continue # Try next model
                    raise model_err # If it's a real error, stop
                    
    except Exception as e:
        print(f"Gemini Chat Error: {e}")

    # --- FINAL FALLBACK ---
    save_unknown_question(user_input)
    return """
    I'm still growing my knowledge base! 🧠<br>
    I've saved your query, and my trainers will look into it. 
    Is there anything specific about our <b>Computing</b> or <b>Business</b> courses I can help with?
    """


def learn_new_fact(category, fact, source):
    """Manually trigger learning (could be called from admin or special user input)"""
    save_learned_fact(category, fact, source)
    return f"Thank you! I've learned something new about {category}."
