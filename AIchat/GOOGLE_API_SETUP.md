# Google API Integration Setup Guide

## Features Added
- **Vision API**: Analyze images, detect text, objects, and labels
- **Speech-to-Text API**: Transcribe audio files
- **Document Analysis**: Extract text from documents with high accuracy

## Setup Instructions

### 1. Install Required Libraries
```bash
pip install -r requirements.txt
```

### 2. Set Up Google Cloud Project

#### Option A: Using Service Account (Recommended for Production)
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select an existing one
3. Enable these APIs:
   - Cloud Vision API
   - Cloud Speech-to-Text API
4. Create a Service Account:
   - Go to **IAM & Admin** → **Service Accounts**
   - Click **Create Service Account**
   - Grant roles: **Basic Editor** or specific Vision/Speech roles
   - Create a JSON key
   - Download the key and save it as `credentials.json` in your project root

#### Option B: Using API Key (Simpler for Testing)
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select an existing one
3. Enable **Cloud Vision API** and **Cloud Speech-to-Text API**
4. Go to **APIs & Services** → **Credentials**
5. Create an **API Key**
6. Copy the key to your `.env` file as `GOOGLE_API_KEY`

### 3. Configure Environment Variables
1. Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```
2. Edit `.env` and add your credentials:
   - For Service Account: `GOOGLE_CREDENTIALS_PATH=credentials.json`
   - For API Key: `GOOGLE_API_KEY=your_api_key_here`

### 4. Run the Application
```bash
python app.py
```

## API Endpoints

### Image Analysis
- **POST** `/analyze_image`
- Upload an image file to analyze
- Returns: text detected, objects, and labels

### Audio Transcription
- **POST** `/transcribe_audio`
- Upload an audio file (WAV, MP3, FLAC, M4A)
- Returns: transcribed text

### Document Analysis
- **POST** `/analyze_document`
- Upload a document image for OCR
- Returns: extracted text

## JavaScript Integration

Frontend methods available in `script.js`:

```javascript
// Analyze image
uploadImageForAnalysis(file)

// Transcribe audio
uploadAudioForTranscription(file)

// Analyze document
uploadDocumentForAnalysis(file)
```

## Security Notes

⚠️ **IMPORTANT:**
- Never commit `.env` or `credentials.json` to version control
- Add them to `.gitignore`
- Use environment variables for all sensitive data
- Regenerate API keys if accidentally exposed
- Use Service Accounts for production deployments

## Troubleshooting

### "Credentials not found" error
- Ensure `credentials.json` is in the project root
- Or set `GOOGLE_API_KEY` in `.env` file

### "File type not allowed" error
- Supported image formats: PNG, JPG, JPEG, GIF
- Supported audio formats: WAV, MP3, FLAC, M4A

### "Permission denied" error
- Verify API is enabled in Google Cloud Console
- Check service account has proper permissions
- Ensure credentials file has correct permissions

## Rate Limiting & Costs

- Google Cloud APIs have usage quotas
- Monitor your API usage in Google Cloud Console
- Costs vary by API and usage volume
- Vision API: ~$1.50 per 1000 requests
- Speech-to-Text API: ~$0.024 per 15 seconds of audio

## Next Steps

1. Update the chatbot to use Vision API for image-based course materials
2. Implement audio upload features in the UI
3. Create a dashboard to view analysis results
4. Integrate transcription results with FAQ training
