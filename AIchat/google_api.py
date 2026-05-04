import os
import time
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

# Initialize Google API Key
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")

if GOOGLE_API_KEY:
    genai.configure(api_key=GOOGLE_API_KEY.strip())

def get_model():
    """Return the preferred Gemini model with fallbacks for quota issues"""
    # Order of preference: stable flash -> 2.0 flash -> latest flash alias
    preferred_models = ["gemini-1.5-flash", "gemini-2.0-flash", "gemini-flash-latest"]
    
    for model_name in preferred_models:
        try:
            model = genai.GenerativeModel(model_name)
            # Test if model is available by doing a dummy check or just returning it
            # We return it and let the calling function handle the 429/404 if it happens later
            return model
        except:
            continue
    return genai.GenerativeModel("gemini-pro") # Final fallback

def analyze_image(image_path, user_prompt=None):
    """
    Analyze an image with automatic model fallback on quota errors
    """
    preferred_models = ["gemini-1.5-flash", "gemini-2.0-flash", "gemini-flash-latest", "gemini-pro"]
    last_error = ""

    for model_name in preferred_models:
        try:
            model = genai.GenerativeModel(model_name)
            image_file = genai.upload_file(path=image_path)
            
            while image_file.state.name == "PROCESSING":
                time.sleep(1)
                image_file = genai.get_file(image_file.name)
                
            prompt = user_prompt if user_prompt else "Explain this image in detail."
            response = model.generate_content([prompt, image_file])
            
            analysis_text = response.text
            genai.delete_file(image_file.name)
            
            return {"success": True, "text": analysis_text, "labels": ["Gemini Analysis"], "objects": ["Gemini Detection"]}

        except Exception as e:
            last_error = str(e)
            if "429" in last_error or "404" in last_error or "quota" in last_error.lower():
                continue # Try next model
            return {"success": False, "error": last_error}
            
    return {"success": False, "error": f"All models exhausted: {last_error}"}

def transcribe_audio(audio_path):
    """
    Transcribe audio with automatic model fallback
    """
    preferred_models = ["gemini-1.5-flash", "gemini-2.0-flash", "gemini-flash-latest"]
    last_error = ""

    for model_name in preferred_models:
        try:
            model = genai.GenerativeModel(model_name)
            
            if not os.path.exists(audio_path) or os.path.getsize(audio_path) == 0:
                return {"success": False, "error": "Audio file is empty or missing."}
                
            mime_type = "audio/webm"
            if audio_path.endswith(".wav"): mime_type = "audio/wav"
            elif audio_path.endswith(".mp3"): mime_type = "audio/mpeg"
            
            audio_file = genai.upload_file(path=audio_path, mime_type=mime_type)
            
            while audio_file.state.name == "PROCESSING":
                time.sleep(1)
                audio_file = genai.get_file(audio_file.name)
                
            response = model.generate_content(["Transcribe this audio.", audio_file])
            transcription = response.text.strip()
            genai.delete_file(audio_file.name)

            return {"success": True, "transcription": transcription}

        except Exception as e:
            last_error = str(e)
            if "429" in last_error or "404" in last_error or "quota" in last_error.lower():
                continue # Try next model
            return {"success": False, "error": f"Transcription Error: {last_error}"}

    return {"success": False, "error": f"All transcription models exhausted: {last_error}"}

def analyze_document(image_path):
    """
    Analyze a document using Google Gemini 2.5 Flash
    Extracts text from documents with high accuracy
    """
    try:
        model = get_model()
        
        doc_file = genai.upload_file(path=image_path)
        
        while doc_file.state.name == "PROCESSING":
            time.sleep(1)
            doc_file = genai.get_file(doc_file.name)
            
        prompt = "Please perform a high-accuracy OCR on this document and extract all text. Maintain the logical flow of information."
        
        response = model.generate_content([prompt, doc_file])
        
        text = response.text.strip()
        
        # Clean up
        genai.delete_file(doc_file.name)

        return {
            "success": True,
            "text": text,
            "confidence": "high (Gemini AI)"
        }

    except Exception as e:
        return {"success": False, "error": str(e)}
