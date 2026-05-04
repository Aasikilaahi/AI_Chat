from flask import Flask, render_template, request, jsonify, redirect, session, flash, url_for  # type: ignore[import]
from werkzeug.utils import secure_filename  # type: ignore[import]
from dotenv import load_dotenv  # type: ignore[import]
import os
import functools
import uuid

from database import (
    get_all_courses,
    add_course,
    delete_course,
    save_inquiry,
    get_all_student_inquiries,
    get_unknown_questions,
    get_all_unknown_questions,
    get_learned_knowledge,
    save_multimedia_log,
    get_all_multimedia_logs,
    get_all_settings,
    update_setting,
    save_chat_message,
    get_chat_history,
    add_faq,
    init_db,
    get_admin_count,
    register_admin,
    authenticate_admin,
    register_user,
    authenticate_user,
    get_all_conversations
)
from chatbot import get_bot_response
from google_api import analyze_image, transcribe_audio, analyze_document

# Load environment variables
load_dotenv()

# Initialize Database
init_db()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "edulearn_secret_key_123")  # Change this in .env

# File upload configuration
UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'uploads')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'wav', 'mp3', 'flac', 'm4a', 'webm'}

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# --- Authentication Decorator ---
def login_required(f):
    @functools.wraps(f)
    def decorated_function(*args, **kwargs):
        if 'admin_id' not in session:
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated_function

# --- Admin Auth Routes ---
@app.route("/admin/register", methods=["GET", "POST"])
def admin_register():
    # Only allow registration if no admins exist
    if get_admin_count() > 0:
        if 'admin_id' not in session:
            flash("Admin already registered. Please login.", "warning")
            return redirect(url_for('admin_login'))
    
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        confirm_password = request.form.get("confirm_password")
        
        if password != confirm_password:
            flash("Passwords do not match!", "danger")
        else:
            if register_admin(username, password):
                flash("Admin registered successfully! Please login.", "success")
                return redirect(url_for('admin_login'))
            else:
                flash("Username already exists!", "danger")
                
    return render_template("admin_register.html")

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if 'admin_id' in session:
        return redirect(url_for('admin'))
        
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        
        admin_id = authenticate_admin(username, password)
        if admin_id:
            session['admin_id'] = admin_id
            session['admin_user'] = username
            flash(f"Welcome back, {username}!", "success")
            return redirect(url_for('admin'))
        else:
            flash("Invalid username or password!", "danger")
            
    return render_template("admin_login.html")

@app.route("/admin/logout")
def admin_logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for('admin_login'))


# --- User Auth Routes ---
@app.route("/register", methods=["GET", "POST"])
def register():
    if 'user_id' in session:
        return redirect(url_for('home'))
        
    if request.method == "POST":
        username = request.form.get("username")
        email = request.form.get("email")
        password = request.form.get("password")
        confirm_password = request.form.get("confirm_password")
        
        if password != confirm_password:
            flash("Passwords do not match!", "danger")
        else:
            if register_user(username, email, password):
                flash("Registration successful! Please login.", "success")
                return redirect(url_for('login'))
            else:
                flash("Username or Email already exists!", "danger")
                
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if 'user_id' in session:
        return redirect(url_for('home'))
        
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        
        user_id, uname = authenticate_user(username, password)
        if user_id:
            session['user_id'] = user_id
            session['username'] = uname
            flash(f"Welcome, {uname}!", "success")
            return redirect(url_for('home'))
        else:
            flash("Invalid credentials!", "danger")
            
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.pop('user_id', None)
    session.pop('username', None)
    flash("Logged out successfully.", "info")
    return redirect(url_for('home'))


@app.route("/")
def home():
    # Clear only Admin-related session data when returning to home/chatbot
    # This forces a re-login for the Admin Dashboard
    session.pop('admin_id', None)
    session.pop('admin_user', None)
    
    # Maintain chat history session independently
    if 'chat_session_id' not in session:
        session['chat_session_id'] = str(uuid.uuid4())
        
    settings = get_all_settings()
    courses = get_all_courses()
    
    # Get current chat history
    history = get_chat_history(session['chat_session_id'])
    
    # Get all past conversations for sidebar
    conversations = get_all_conversations()
    
    return render_template("index.html", 
                         courses=courses, 
                         settings=settings, 
                         chat_history=history,
                         conversations=conversations,
                         current_session_id=session['chat_session_id'])

@app.route("/new_chat")
def new_chat():
    session['chat_session_id'] = str(uuid.uuid4())
    return redirect(url_for('home'))

@app.route("/history/<session_id>")
def load_history(session_id):
    session['chat_session_id'] = session_id
    return redirect(url_for('home'))


@app.route("/chat", methods=["POST"])
def chat():
    message = request.json["message"]
    session_id = session.get('chat_session_id', str(uuid.uuid4()))
    
    save_chat_message('user', message, session_id)
    
    reply = get_bot_response(message)
    save_chat_message('bot', reply, session_id)
    
    return jsonify({"reply": reply})


@app.route("/inquiry", methods=["POST"])
def inquiry():
    name = request.form["student_name"]
    phone = request.form["phone"]
    course = request.form["course"]

    save_inquiry(name, phone, course)
    return redirect("/")


@app.route('/admin')
@login_required
def admin():
    courses = get_all_courses()
    unknown_questions = get_all_unknown_questions()
    learned_facts = get_learned_knowledge()
    inquiries = get_all_student_inquiries()
    multimedia = get_all_multimedia_logs()
    
    # Global history for admin (showing all sessions)
    conn = init_db() # Just to ensure connection
    from database import get_connection
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT role, message, created_at FROM chat_history ORDER BY id DESC LIMIT 100")
    history = cursor.fetchall()
    conn.close()
    
    stats = {
        "courses": len(courses),
        "unknown": len(unknown_questions),
        "learned": len(learned_facts),
        "inquiries": len(inquiries),
        "multimedia": len(multimedia),
        "history": len(history)
    }
    
    settings = get_all_settings()
    
    return render_template('admin.html', courses=courses, stats=stats, multimedia=multimedia, history=history, settings=settings)


@app.route("/add_course", methods=["POST"])
def add_course_route():
    add_course(
        request.form["course_name"],
        request.form["duration"],
        request.form["fee"],
        request.form["entry_requirement"],
        request.form["career_path"],
        request.form.get("subjects", "")
    )
    return redirect("/admin")


@app.route("/delete_course/<int:course_id>")
def delete_course_route(course_id):
    delete_course(course_id)
    return redirect("/admin")




@app.route("/train")
@login_required
def train():
    settings = get_all_settings()
    questions = get_unknown_questions()
    return render_template("train.html", questions=questions, settings=settings)


@app.route("/add_answer", methods=["POST"])
def add_answer():
    question = request.form["question"]
    answer = request.form["answer"]

    add_faq(question, answer)
    return redirect("/train")


@app.route("/analyze_image", methods=["POST"])
def analyze_image_route():
    """Analyze uploaded image using Google Vision API"""
    try:
        if 'file' not in request.files:
            return jsonify({"success": False, "error": "No file provided"}), 400

        file = request.files['file']
        
        if file.filename == '':
            return jsonify({"success": False, "error": "No file selected"}), 400
        
        if not allowed_file(file.filename):
            return jsonify({"success": False, "error": "File type not allowed"}), 400
        
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        # Get optional prompt from form data
        prompt = request.form.get("prompt")
        
        result = analyze_image(filepath, user_prompt=prompt)
        session_id = session.get('chat_session_id', 'image_upload')
        
        # Log to Multimedia Table
        save_multimedia_log('image', filepath, prompt if prompt else "General Analysis")
        
        # Log to Chat History
        save_chat_message('user', f"[Image Upload] {prompt if prompt else ''}", session_id)
        if result["success"]:
            save_chat_message('bot', result["text"], session_id)
        
        return jsonify(result)
    
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/transcribe_audio", methods=["POST"])
def transcribe_audio_route():
    """Transcribe audio using Google Speech-to-Text API"""
    try:
        if 'file' not in request.files:
            return jsonify({"success": False, "error": "No file provided"}), 400

        file = request.files['file']
        
        if file.filename == '':
            return jsonify({"success": False, "error": "No file selected"}), 400
        
        if not allowed_file(file.filename):
            return jsonify({"success": False, "error": "File type not allowed"}), 400
        
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        result = transcribe_audio(filepath)
        
        # Clean up uploaded file
        try:
            os.remove(filepath)
        except:
            pass
        
        return jsonify(result)
    
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/voice_message", methods=["POST"])
def voice_message():
    """Handle voice message uploads and transcription"""
    try:
        if 'audio' not in request.files:
            return jsonify({"success": False, "error": "No audio file provided"}), 400

        audio_file = request.files['audio']
        
        if audio_file.filename == '':
            return jsonify({"success": False, "error": "No audio file selected"}), 400
        
        if not allowed_file(audio_file.filename):
            return jsonify({"success": False, "error": "Audio file type not allowed"}), 400
        
        filename = secure_filename(audio_file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        audio_file.save(filepath)
        
        # Transcribe the audio
        transcription_result = transcribe_audio(filepath)
        
        # Log to Multimedia Table
        save_multimedia_log('audio', filepath, transcription_result.get("transcription", "Failed Transcription"))
        
        if transcription_result["success"]:
            # Get bot response for the transcribed text
            user_text = transcription_result["transcription"]
            bot_reply = get_bot_response(user_text)
            session_id = session.get('chat_session_id', 'voice_upload')
            
            # Log to Chat History
            save_chat_message('user', f"[Voice] {user_text}", session_id)
            save_chat_message('bot', bot_reply, session_id)
            
            return jsonify({
                "success": True,
                "transcription": user_text,
                "bot_reply": bot_reply
            })
        else:
            return jsonify({"success": False, "error": transcription_result["error"]}), 500
    
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/analyze_document", methods=["POST"])
def analyze_document_route():
    """Analyze document using Google Vision API"""
    try:
        if 'file' not in request.files:
            return jsonify({"success": False, "error": "No file provided"}), 400

        file = request.files['file']
        
        if file.filename == '':
            return jsonify({"success": False, "error": "No file selected"}), 400
        
        if not allowed_file(file.filename):
            return jsonify({"success": False, "error": "File type not allowed"}), 400
        
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        result = analyze_document(filepath)
        
        # Clean up uploaded file
        try:
            os.remove(filepath)
        except:
            pass
        
        return jsonify(result)
    
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/learn", methods=["POST"])
def learn():
    """Route to teach the bot new facts"""
    try:
        data = request.json
        category = data.get("category")
        fact = data.get("fact")
        source = data.get("source", "User correction")
        
        if not category or not fact:
            return jsonify({"success": False, "error": "Missing category or fact"}), 400
            
        from chatbot import learn_new_fact
        result = learn_new_fact(category, fact, source)
        return jsonify({"success": True, "message": result})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


if __name__ == "__main__":
    app.run(debug=True)
