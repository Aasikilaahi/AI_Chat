/**
 * GLOBAL VARIABLES
 */
let mediaRecorder;
let audioChunks = [];
let isRecording = false;
let currentAudioBlob = null;
let pendingImageFile = null;
let timerInterval;
let seconds = 0;

/**
 * UI STATE MANAGEMENT (EMOTIONS)
 */
function setBotState(state) {
    const avatar = document.getElementById("botAvatar");
    const status = document.getElementById("botStatus");
    
    avatar.className = "avatar"; // reset
    
    switch(state) {
        case 'thinking':
            avatar.innerText = "🧠";
            avatar.classList.add("thinking");
            status.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Analyzing inquiry...';
            break;
        case 'happy':
            avatar.innerText = "😊";
            avatar.classList.add("happy");
            status.innerHTML = '<i class="fas fa-check-circle" style="color: var(--accent);"></i> Ready to assist';
            break;
        case 'surprised':
            avatar.innerText = "😲";
            avatar.classList.add("surprised");
            status.innerHTML = '<i class="fas fa-eye"></i> Looking into this...';
            break;
        case 'neutral':
        default:
            avatar.innerText = "🎓";
            status.innerHTML = '<i class="fas fa-circle" style="font-size: 8px; color: var(--accent);"></i> AI Expert Online';
            break;
    }
}

/**
 * CHAT FUNCTIONALITY
 */
function appendMessage(sender, content, type = 'text', imageSrc = null) {
    const chatBox = document.getElementById("chatBox");
    const messageDiv = document.createElement("div");
    messageDiv.className = `${sender} message`;

    if (type === 'multimodal') {
        messageDiv.innerHTML = `
            <div class="image-msg-container">
                <img src="${imageSrc}" class="image-attachment" onclick="window.open(this.src)">
            </div>
            <div class="text-content" style="margin-top: 10px;">${content}</div>
        `;
    } else if (type === 'text') {
        messageDiv.innerHTML = content;
        if (sender === 'bot') {
            const speakBtn = document.createElement("button");
            speakBtn.className = "btn-speak";
            speakBtn.innerHTML = '<i class="fas fa-volume-up"></i>';
            speakBtn.onclick = () => speakBotReply(content, speakBtn);
            messageDiv.appendChild(speakBtn);
        }
    } else if (type === 'voice') {
        const audioUrl = (typeof content === 'string') ? content : URL.createObjectURL(content);
        messageDiv.innerHTML = `
            <div class="audio-msg">
                <button class="audio-btn" onclick="playAudio(this, '${audioUrl}')">
                    <i class="fas fa-play"></i>
                </button>
                <div class="progress-bar"><div class="progress-fill"></div></div>
                <span style="font-size: 0.7rem; opacity: 0.8;">Voice Message</span>
            </div>
        `;
    } else if (type === 'image') {
        messageDiv.innerHTML = `
            <div class="image-msg-container">
                <img src="${content}" class="image-attachment" onclick="window.open(this.src)">
            </div>
        `;
    }

    chatBox.appendChild(messageDiv);
    chatBox.scrollTop = chatBox.scrollHeight;
    return messageDiv;
}

function typeMessage(element, text, speed = 20) {
    let i = 0;
    element.innerHTML = "";
    function type() {
        if (i < text.length) {
            if (text.charAt(i) === '<') {
                let tagEnd = text.indexOf('>', i);
                element.innerHTML += text.substring(i, tagEnd + 1);
                i = tagEnd + 1;
            } else {
                element.innerHTML += text.charAt(i);
                i++;
            }
            setTimeout(type, speed);
            const chatBox = document.getElementById("chatBox");
            chatBox.scrollTop = chatBox.scrollHeight;
        }
    }
    type();
}

function playAudio(btn, url) {
    const icon = btn.querySelector('i');
    const audio = new Audio(url);
    const progress = btn.parentElement.querySelector('.progress-fill');
    
    icon.className = 'fas fa-pause';
    audio.play();
    
    audio.ontimeupdate = () => {
        const pct = (audio.currentTime / audio.duration) * 100;
        if (progress) progress.style.width = pct + '%';
    };
    
    audio.onended = () => {
        icon.className = 'fas fa-play';
        if (progress) progress.style.width = '0%';
    };
}

function sendMessage() {
    const userInput = document.getElementById("userInput");
    const message = userInput.value.trim();

    if (pendingImageFile) {
        sendImageWithText(pendingImageFile, message);
        userInput.value = "";
        document.getElementById("imageUploadBox").classList.add("hidden");
        document.getElementById("emojiPicker").classList.add("hidden");
        return;
    }

    if (message === "") return;

    appendMessage('user', message);
    userInput.value = "";
    document.getElementById("imageUploadBox").classList.add("hidden");
    document.getElementById("emojiPicker").classList.add("hidden");

    setBotState('thinking');
    const typingDiv = appendMessage('bot', 'Analyzing inquiry... <i class="fas fa-spinner fa-spin"></i>');

    fetch("/chat", {
        method: "POST",
        body: JSON.stringify({ message: message }),
        headers: { "Content-Type": "application/json" }
    })
    .then(response => response.json())
    .then(data => {
        typingDiv.innerHTML = "";
        typeMessage(typingDiv, data.reply);
        setBotState('happy');
        // speech is now manual via button
        setTimeout(() => setBotState('neutral'), 3000);
    })
    .catch(() => {
        typingDiv.innerHTML = "Connection interrupted. Please try again. 📡❌";
        setBotState('neutral');
    });
}

/**
 * MULTIMODAL: IMAGE + TEXT
 */
function sendImageWithText(file, text) {
    const reader = new FileReader();
    reader.onload = (e) => {
        // 1. Append User Message First
        if (text) {
            appendMessage('user', text, 'multimodal', e.target.result);
        } else {
            appendMessage('user', e.target.result, 'image');
        }

        removeAttachment(); // Reset UI immediately after sending

        // 2. Then Create Bot Analysis Message
        setBotState('thinking');
        const analysisDiv = appendMessage('bot', 'Analyzing image and request... 📷');

        const formData = new FormData();
        formData.append('file', file);
        if (text) {
            formData.append('prompt', text);
        }

        // 3. Perform Analysis
        fetch("/analyze_image", {
            method: "POST",
            body: formData
        })
        .then(res => res.json())
        .then(data => {
            if (data.success) {
                analysisDiv.innerHTML = "";
                let result = data.text;
                typeMessage(analysisDiv, result);
                // speakBotReply(data.text); // Disabled as per user request
                setBotState('surprised');
            } else {
                analysisDiv.innerHTML = "Analysis failed. " + (data.error || "");
            }

        });
    };
    reader.readAsDataURL(file);
}

/**
 * VOICE RECORDING
 */
async function startVoiceMessage() {
    const voiceOverlay = document.getElementById("voiceOverlay");
    const recordingState = document.getElementById("recordingState");
    const previewState = document.getElementById("previewState");
    const stopBtn = document.getElementById("stopBtn");
    const sendVoiceBtn = document.getElementById("sendVoiceBtn");
    const timer = document.getElementById("voiceTimer");

    try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        mediaRecorder = new MediaRecorder(stream);
        audioChunks = [];

        mediaRecorder.ondataavailable = (e) => audioChunks.push(e.data);
        mediaRecorder.onstop = () => {
            currentAudioBlob = new Blob(audioChunks, { type: 'audio/webm' });
            recordingState.classList.add("hidden");
            previewState.classList.remove("hidden");
            stopBtn.classList.add("hidden");
            sendVoiceBtn.classList.remove("hidden");
            stream.getTracks().forEach(track => track.stop());
        };

        mediaRecorder.start();
        isRecording = true;
        voiceOverlay.classList.remove("hidden");
        recordingState.classList.remove("hidden");
        previewState.classList.add("hidden");
        stopBtn.classList.remove("hidden");
        sendVoiceBtn.classList.add("hidden");
        
        seconds = 0;
        timer.innerText = "00:00";
        clearInterval(timerInterval);
        timerInterval = setInterval(() => {
            seconds++;
            let min = String(Math.floor(seconds / 60)).padStart(2, "0");
            let sec = String(seconds % 60).padStart(2, "0");
            timer.innerText = `${min}:${sec}`;
        }, 1000);

    } catch (err) {
        alert("Microphone access is required.");
    }
}

function stopVoiceMessage() {
    if (mediaRecorder && isRecording) {
        mediaRecorder.stop();
        isRecording = false;
        clearInterval(timerInterval);
    }
}

function previewVoice() {
    if (currentAudioBlob) {
        const audioUrl = URL.createObjectURL(currentAudioBlob);
        const audio = new Audio(audioUrl);
        audio.play();
    }
}

function cancelVoice() {
    currentAudioBlob = null;
    isRecording = false;
    clearInterval(timerInterval);
    document.getElementById("voiceOverlay").classList.add("hidden");
}

function confirmSendVoice() {
    if (currentAudioBlob) {
        appendMessage('user', currentAudioBlob, 'voice');
        sendVoiceMessage(currentAudioBlob);
        currentAudioBlob = null;
        document.getElementById("voiceOverlay").classList.add("hidden");
    }
}

function sendVoiceMessage(blob) {
    const formData = new FormData();
    formData.append('audio', blob, 'voice.webm');
    const processingDiv = appendMessage('bot', 'Transcribing your voice... 🎙️');

    fetch("/voice_message", {
        method: "POST",
        body: formData
    })
    .then(res => res.json())
    .then(data => {
        if (data.success) {
            processingDiv.innerHTML = "";
            let transcriptionText = `<b>You said:</b> "${data.transcription}"<br><br>${data.bot_reply}`;
            typeMessage(processingDiv, transcriptionText);
            speakBotReply(data.bot_reply);
        } else {
            processingDiv.innerHTML = `<b>Error:</b> ${data.error || "I couldn't process the audio."}`;
        }
    });
}

/**
 * IMAGE UPLOAD (CHATGPT STYLE ATTACHMENT)
 */
function handleImageUpload(event) {
    const file = event.target.files[0];
    if (!file) return;

    pendingImageFile = file;

    const reader = new FileReader();
    reader.onload = (e) => {
        const preview = document.getElementById("attachmentPreview");
        const thumbnail = document.getElementById("previewThumbnail");
        thumbnail.src = e.target.result;
        preview.classList.remove("hidden");
    };
    reader.readAsDataURL(file);
    
    document.getElementById("imageUploadBox").classList.add("hidden");
}

function removeAttachment() {
    pendingImageFile = null;
    document.getElementById("attachmentPreview").classList.add("hidden");
    document.getElementById("previewThumbnail").src = "";
    document.getElementById("imageFile").value = "";
}

/**
 * IMAGE UPLOAD HELPERS
 */
function toggleImageUpload() {
    const box = document.getElementById("imageUploadBox");
    box.classList.toggle("hidden");
}

/**
 * LEARNING FUNCTIONALITY (BETA)
 */
function teachBot(category, fact) {
    fetch("/learn", {
        method: "POST",
        body: JSON.stringify({ category, fact }),
        headers: { "Content-Type": "application/json" }
    })
    .then(res => res.json())
    .then(data => {
        if (data.success) {
            alert("Learned! " + data.message);
        }
    });
}

/**
 * TEXT TO SPEECH
 */
function speakBotReply(reply, btn = null) {
    const cleanReply = reply.replace(/<[^>]*>/g, "");
    
    if (window.speechSynthesis.speaking) {
        window.speechSynthesis.cancel();
        if (btn) btn.innerHTML = '<i class="fas fa-volume-up"></i>';
        return;
    }

    const speech = new SpeechSynthesisUtterance(cleanReply);
    speech.lang = "en-US";
    speech.rate = 1.0;
    
    if (btn) {
        btn.innerHTML = '<i class="fas fa-stop"></i>';
        speech.onend = () => {
            btn.innerHTML = '<i class="fas fa-volume-up"></i>';
        };
    }

    window.speechSynthesis.speak(speech);
}

/**
 * VOICE RECORDING HELPERS
 */
async function toggleVoiceMessage() {
    if (isRecording) {
        stopVoiceMessage();
    } else {
        await startVoiceMessage();
    }
}

/**
 * EMOJI PICKER
 */
function toggleEmojiPicker() {
    const picker = document.getElementById("emojiPicker");
    picker.classList.toggle("hidden");
}

function addEmoji(emoji) {
    const input = document.getElementById("userInput");
    input.value += emoji;
    input.focus();
    // Optional: close picker after selection
    // document.getElementById("emojiPicker").classList.add("hidden");
}

// Close emoji picker when clicking outside
document.addEventListener("click", (e) => {
    const picker = document.getElementById("emojiPicker");
    const btn = document.getElementById("emojiBtn");
    if (!picker.contains(e.target) && !btn.contains(e.target)) {
        picker.classList.add("hidden");
    }
});

// Event Listeners
document.getElementById("userInput").addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        sendMessage();
        // Reset height
        e.target.style.height = 'auto';
    }
});

function toggleCourseDetails(element) {
    const details = element.querySelector('.course-details');
    const icon = element.querySelector('.expand-icon');
    if (details) details.classList.toggle('hidden');
    if (icon) icon.style.transform = (details && !details.classList.contains('hidden')) ? 'rotate(180deg)' : 'rotate(0deg)';
}