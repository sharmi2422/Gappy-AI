// tab switching on Upload page
function switchTab(evt, tabId) {
    // Hide all tab content
    const tabContents = document.getElementsByClassName("tab-content");
    for (let i = 0; i < tabContents.length; i++) {
        tabContents[i].classList.remove("active");
    }

    // Remove active class from all tab buttons
    const tabButtons = document.getElementsByClassName("tab-btn");
    for (let i = 0; i < tabButtons.length; i++) {
        tabButtons[i].classList.remove("active");
    }

    // Show the current tab, and add an "active" class to the button that opened the tab
    document.getElementById(tabId).classList.add("active");
    evt.currentTarget.classList.add("active");
}

// Drag & Drop event listeners
const dropZone = document.getElementById('drop-zone');
const fileInput = document.getElementById('transcript_file');
const selectedFileInfo = document.getElementById('selected-file-info');
const fileNameText = document.getElementById('file-name-text');

if (dropZone) {
    ['dragenter', 'dragover'].forEach(eventName => {
        dropZone.addEventListener(eventName, highlight, false);
    });

    ['dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, unhighlight, false);
    });

    function highlight(e) {
        e.preventDefault();
        dropZone.classList.add('dragover');
    }

    function unhighlight(e) {
        e.preventDefault();
        dropZone.classList.remove('dragover');
    }

    dropZone.addEventListener('drop', handleDrop, false);

    function handleDrop(e) {
        let dt = e.dataTransfer;
        let files = dt.files;

        if (files.length > 0) {
            fileInput.files = files;
            handleFileSelect(fileInput);
        }
    }
}

function handleFileSelect(input) {
    if (input.files && input.files.length > 0) {
        const file = input.files[0];
        const allowedExtensions = /(\.txt|\.pdf)$/i;
        
        if (!allowedExtensions.exec(file.name)) {
            alert('Invalid file type! Please upload a .txt or .pdf file.');
            clearSelectedFile();
            return;
        }

        fileNameText.textContent = `${file.name} (${(file.size / 1024).toFixed(1)} KB)`;
        selectedFileInfo.style.display = 'inline-flex';
        
        // Hide initial drag drop instructions text
        const instructions = dropZone.querySelectorAll('h4, p, .file-select-btn');
        instructions.forEach(el => el.style.opacity = '0.3');
    }
}

function clearSelectedFile() {
    if (fileInput) {
        fileInput.value = '';
    }
    if (selectedFileInfo) {
        selectedFileInfo.style.display = 'none';
    }
    if (dropZone) {
        const instructions = dropZone.querySelectorAll('h4, p, .file-select-btn');
        instructions.forEach(el => el.style.opacity = '1');
    }
}

// Character counter for textarea
const transcriptPaste = document.getElementById('transcript_paste');
const charCount = document.getElementById('char-count');

if (transcriptPaste && charCount) {
    transcriptPaste.addEventListener('input', () => {
        charCount.textContent = transcriptPaste.value.length.toLocaleString();
    });
}

// Form submit loading overlay & dynamic statuses
const analysisForm = document.getElementById('analysis-form');
const loadingOverlay = document.getElementById('loading-overlay');
const loaderStatus = document.getElementById('loader-status');

if (analysisForm && loadingOverlay) {
    analysisForm.addEventListener('submit', (e) => {
        // Validation check
        const pasteVal = transcriptPaste ? transcriptPaste.value.trim() : '';
        const hasFile = fileInput && fileInput.files && fileInput.files.length > 0;
        
        if (!pasteVal && !hasFile) {
            e.preventDefault();
            alert('Please paste a transcript or select a transcript file.');
            return;
        }
        
        // Show overlay
        loadingOverlay.style.display = 'flex';
        
        // Rotate status messages
        const statuses = [
            "Uploading transcript content...",
            "Initializing Gappy AI engine...",
            "Reading document texts...",
            "Summarizing executive conversation...",
            "Extracting action items and assignees...",
            "Sifting key decisions made...",
            "Analyzing meeting sentiment & priority...",
            "Populating dashboard records..."
        ];
        
        let idx = 0;
        const intervalId = setInterval(() => {
            if (idx < statuses.length - 1) {
                idx++;
                loaderStatus.textContent = statuses[idx];
            } else {
                loaderStatus.textContent = "Finalizing calculations...";
                clearInterval(intervalId);
            }
        }, 2200);
    });
}
