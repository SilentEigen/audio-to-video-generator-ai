document.addEventListener('DOMContentLoaded', () => {
    const uploadZone = document.getElementById('uploadZone');
    const audioInput = document.getElementById('audioInput');
    const fileInfo = document.getElementById('fileInfo');
    const generateBtn = document.getElementById('generateBtn');
    const terminalLog = document.getElementById('terminalLog');
    const statusText = document.getElementById('statusText');
    const statusDot = document.getElementById('statusDot');
    const videoContainer = document.getElementById('videoContainer');
    const resultVideo = document.getElementById('resultVideo');
    const downloadLink = document.getElementById('downloadLink');
    const durationSelect = document.getElementById('durationSelect');
    const orientationSelect = document.getElementById('orientationSelect');
    const modeSelect = document.getElementById('modeSelect');

    let selectedFile = null;
    let isGenerating = false;
    let pollInterval = null;

    // --- Drag & Drop ---
    uploadZone.addEventListener('click', () => audioInput.click());

    uploadZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadZone.classList.add('dragover');
    });

    uploadZone.addEventListener('dragleave', () => {
        uploadZone.classList.remove('dragover');
    });

    uploadZone.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadZone.classList.remove('dragover');
        if (e.dataTransfer.files.length) {
            handleFile(e.dataTransfer.files[0]);
        }
    });

    audioInput.addEventListener('change', (e) => {
        if (e.target.files.length) {
            handleFile(e.target.files[0]);
        }
    });

    function handleFile(file) {
        if (!file.type.startsWith('audio/')) {
            alert('Please upload an audio file (MP3/WAV).');
            return;
        }
        selectedFile = file;
        fileInfo.textContent = `Selected: ${file.name}`;
        fileInfo.classList.remove('hidden');
        generateBtn.disabled = false;
    }

    // --- Generation Flow ---
    generateBtn.addEventListener('click', async () => {
        if (!selectedFile || isGenerating) return;

        isGenerating = true;
        generateBtn.disabled = true;
        generateBtn.textContent = "Processing...";
        statusDot.className = "status-dot active";
        videoContainer.classList.add('hidden');
        terminalLog.innerHTML = ""; // Clear log

        appendLog("Uploading audio file...");

        // 1. Upload
        const formData = new FormData();
        formData.append('audio', selectedFile);
        formData.append('duration', durationSelect.value);
        formData.append('orientation', orientationSelect.value);
        formData.append('mode', modeSelect.value);
        formData.append('subtitles', document.getElementById('subtitleCheck').checked);

        try {
            const uploadRes = await fetch('/upload', {
                method: 'POST',
                body: formData
            });

            if (!uploadRes.ok) throw new Error("Upload failed");

            appendLog("Upload complete. Starting engine...");

            // 2. Poll Status
            startPolling();

        } catch (err) {
            showError(err.message);
        }
    });

    function startPolling() {
        if (pollInterval) clearInterval(pollInterval);

        pollInterval = setInterval(async () => {
            try {
                const res = await fetch('/status');
                const data = await res.json();

                // Update Logs
                if (data.log && data.log.length) {
                    // Simple logic: just show last few or all?
                    // Let's clear and show all for simplicity or just append diff?
                    // For MVP, just replacing content is easiest but flickers. 
                    // Let's replace.
                    terminalLog.innerHTML = data.log.map(l => `<div class="log-entry">> ${l}</div>`).join('');
                    terminalLog.scrollTop = terminalLog.scrollHeight;
                }

                statusText.textContent = data.message;

                if (data.state === 'completed') {
                    stopPolling();
                    finishSuccess(data.video_url);
                } else if (data.state === 'error') {
                    stopPolling();
                    showError(data.message);
                }

            } catch (err) {
                console.error("Polling error", err);
            }
        }, 1000);
    }

    function stopPolling() {
        if (pollInterval) clearInterval(pollInterval);
        isGenerating = false;
        generateBtn.disabled = false;
        generateBtn.textContent = "Generate Video";
    }

    function finishSuccess(url) {
        statusDot.className = "status-dot success";
        videoContainer.classList.remove('hidden');

        // Anti-cache
        const freshUrl = `${url}?t=${new Date().getTime()}`;
        resultVideo.src = freshUrl;
        downloadLink.href = freshUrl;

        appendLog("Generation Complete!");
    }

    function showError(msg) {
        statusDot.className = "status-dot error"; // Add css for red if needed
        statusText.textContent = "Error";
        appendLog(`ERROR: ${msg}`);
        isGenerating = false;
        generateBtn.disabled = false;
        generateBtn.textContent = "Generate Video";
    }

    function appendLog(msg) {
        const div = document.createElement('div');
        div.className = 'log-entry';
        div.textContent = `> ${msg}`;
        terminalLog.appendChild(div);
        terminalLog.scrollTop = terminalLog.scrollHeight;
    }
});
