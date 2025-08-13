const socket = io();
const chatBox = document.getElementById("chat-box");
const input = document.getElementById("message-input");
const sendBtn = document.getElementById("send-btn");
const micBtn = document.getElementById("mic-btn");
const micIcon = document.getElementById("mic-icon");

let recording = false;
let mediaRecorder;
let audioChunks = [];

sendBtn.addEventListener("click", () => {
    const msg = input.value.trim();
    if (msg) {
        addMessage(msg, "user-message");
        socket.emit("text_message", { message: msg });
        input.value = "";
    }
});

micBtn.addEventListener("click", async () => {
    if (!recording) {
        micIcon.src = "/static/mic-on.svg";
        recording = true;
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        mediaRecorder = new MediaRecorder(stream);
        mediaRecorder.start();

        mediaRecorder.ondataavailable = (e) => {
            audioChunks.push(e.data);
        };

        mediaRecorder.onstop = () => {
            const audioBlob = new Blob(audioChunks, { type: 'audio/wav' });
            audioChunks = [];
            audioBlob.arrayBuffer().then(buffer => {
                socket.emit("voice_message", buffer);
            });
        };
    } else {
        micIcon.src = "/static/mic-off.svg";
        recording = false;
        mediaRecorder.stop();
    }
});

socket.on("bot_reply", (data) => {
    addMessage(data.text, "bot-message");
    if (data.audio_url) {
        const audio = new Audio(data.audio_url);
        audio.play();
    }
});

function addMessage(text, className) {
    const msgDiv = document.createElement("div");
    msgDiv.className = `message ${className}`;
    msgDiv.textContent = text;
    chatBox.appendChild(msgDiv);
    chatBox.scrollTop = chatBox.scrollHeight;
}
