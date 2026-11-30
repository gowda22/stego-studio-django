const form = document.querySelector("#stego-form");
const picker = document.querySelector("#media");
const dropzone = document.querySelector("#dropzone");
const fileLabel = document.querySelector("#file-label");
const password = document.querySelector("#password");
const togglePassword = document.querySelector("#toggle-password");
const message = document.querySelector("#message");
const byteCount = document.querySelector("#message-size");
const submitButton = document.querySelector("#submit-button");
const errorPanel = document.querySelector("#error-panel");
const resultPanel = document.querySelector("#result-panel");
const downloadLink = document.querySelector("#download-file");
const copyButton = document.querySelector("#copy-message");
const recoveredMessage = document.querySelector("#recovered-message");
const copyStatus = document.querySelector("#copy-status");

const normalButtonText = submitButton.textContent.trim();
const fileLimit = 4_000_000;
let downloadUrl;

function showError(text) {
    errorPanel.textContent = text;
    errorPanel.hidden = !text;
}

function showFileName() {
    const file = picker.files[0];
    fileLabel.textContent = file ? file.name : "Choose a file or drag it here";
    picker.setCustomValidity(file && file.size > fileLimit ? "Choose a file no larger than 4 MB." : "");
    showError("");
}

function chooseFile(file) {
    const transfer = new DataTransfer();
    transfer.items.add(file);
    picker.files = transfer.files;
    showFileName();
}

function updateByteCount() {
    const size = new TextEncoder().encode(message.value).length;
    byteCount.textContent = size.toLocaleString("en-IN") + " / 8,192 bytes";
    message.setCustomValidity(size > 8192 ? "Keep the message within 8,192 bytes." : "");
}

picker.addEventListener("change", showFileName);
dropzone.addEventListener("dragover", (event) => {
    event.preventDefault();
    dropzone.classList.add("dragging");
});
dropzone.addEventListener("dragleave", () => dropzone.classList.remove("dragging"));
dropzone.addEventListener("drop", (event) => {
    event.preventDefault();
    dropzone.classList.remove("dragging");
    if (event.dataTransfer.files.length === 1) {
        chooseFile(event.dataTransfer.files[0]);
    } else {
        showError("Drop one file at a time.");
    }
});

for (const sample of document.querySelectorAll("[data-sample]")) {
    sample.addEventListener("click", async (event) => {
        event.preventDefault();
        try {
            const response = await fetch(sample.href);
            if (!response.ok) throw new Error();
            const blob = await response.blob();
            const filename = new URL(sample.href).pathname.split("/").pop();
            chooseFile(new File([blob], filename, { type: blob.type }));
        } catch {
            showError("The sample could not be loaded. You can upload your own file.");
        }
    });
}

togglePassword.hidden = false;
togglePassword.addEventListener("click", () => {
    const isVisible = password.type === "text";
    password.type = isVisible ? "password" : "text";
    togglePassword.textContent = isVisible ? "Show" : "Hide";
});

if (message) {
    message.addEventListener("input", updateByteCount);
    updateByteCount();
}

async function showDownload(response) {
    const blob = await response.blob();
    if (downloadUrl) URL.revokeObjectURL(downloadUrl);
    downloadUrl = URL.createObjectURL(blob);
    downloadLink.href = downloadUrl;
    downloadLink.download = response.headers.get("Content-Type") === "audio/wav"
        ? "stego-message.wav" : "stego-message.png";

    const receipt = document.querySelector("#receipt");
    const receiptId = response.headers.get("X-Receipt-ID");
    receipt.textContent = receiptId ? "Receipt " + receiptId : "";
    receipt.hidden = !receiptId;
}

if (copyButton && navigator.clipboard) {
    copyButton.hidden = false;
    copyButton.addEventListener("click", async () => {
        try {
            await navigator.clipboard.writeText(recoveredMessage.textContent);
            copyStatus.textContent = "Copied";
        } catch {
            copyStatus.textContent = "Copy failed. Select the message to copy it.";
        }
    });
}

form.addEventListener("submit", async (event) => {
    event.preventDefault();
    showError("");
    resultPanel.hidden = true;
    submitButton.disabled = true;
    submitButton.textContent = "Processing…";

    try {
        const response = await fetch(form.action, {
            method: "POST",
            body: new FormData(form),
            headers: { "X-Requested-With": "XMLHttpRequest" },
        });

        if (!response.ok) {
            const type = response.headers.get("Content-Type") || "";
            const problem = type.includes("application/json") ? await response.json() : {};
            showError(problem.error || "The request could not be completed. Refresh the page and try again.");
            return;
        }

        if (form.dataset.mode === "hide") {
            await showDownload(response);
        } else {
            const result = await response.json();
            recoveredMessage.textContent = result.message;
            copyStatus.textContent = "";
        }
        password.value = "";
        password.type = "password";
        togglePassword.textContent = "Show";
        if (message) {
            message.value = "";
            updateByteCount();
        }
        resultPanel.hidden = false;
        document.querySelector("#result-title").focus();
    } catch {
        showError("The server could not be reached. Try again.");
    } finally {
        submitButton.disabled = false;
        submitButton.textContent = normalButtonText;
    }
});
