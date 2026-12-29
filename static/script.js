
const messageInput = document.getElementById("messageInput");
const sendBtn = document.getElementById("sendBtn");
const messagesEl = document.getElementById("messages");
const welcome = document.getElementById("welcome");
const chatContainer = document.getElementById("chatContainer");
const newChatBtn = document.getElementById("newChat");
const recentChats = document.getElementById("recentChats");

const sidebar = document.getElementById("sidebar");
const collapseBtn = document.getElementById("collapseBtn");

let conversation = [];
let currentChatId = null;
let isLoading = false;


// SIDEBAR

collapseBtn.addEventListener("click", () => {
    sidebar.classList.toggle("collapsed");

    const collapsed = sidebar.classList.contains("collapsed");

    collapseBtn.textContent = "☰";
    collapseBtn.title = collapsed ? "Buka sidebar" : "Tutup sidebar";
    collapseBtn.setAttribute(
        "aria-label",
        collapsed ? "Buka sidebar" : "Tutup sidebar"
    );
});


// SCROLL

function scrollToBottom() {
    chatContainer.scrollTop = chatContainer.scrollHeight;
}


// CODE BLOCK

function enhanceCodeBlocks(container) {
    container.querySelectorAll("pre").forEach((pre) => {
        const code = pre.querySelector("code");

        if (!code || pre.dataset.enhanced) return;

        pre.dataset.enhanced = "true";

        const languageClass = [...code.classList].find(
            className => className.startsWith("language-")
        );

        const language = languageClass
            ? languageClass.replace("language-", "")
            : "Code";

        if (window.hljs) {
            window.hljs.highlightElement(code);
        }

        const header = document.createElement("div");
        header.className = "code-header";

        const label = document.createElement("span");
        label.textContent = language.toUpperCase();

        const copyButton = document.createElement("button");
        copyButton.className = "copy-code";
        copyButton.type = "button";
        copyButton.textContent = "Copy";

        copyButton.addEventListener("click", async () => {
            try {
                await navigator.clipboard.writeText(code.textContent);
                copyButton.textContent = "Copied!";

                setTimeout(() => {
                    copyButton.textContent = "Copy";
                }, 1500);

            } catch {
                copyButton.textContent = "Failed";
            }
        });

        header.append(label, copyButton);
        pre.prepend(header);
    });
}


// DISPLAY MESSAGE

function addMessage(role, content) {
    const message = document.createElement("div");
    message.className = `message ${role}`;

    const avatar = document.createElement("div");
    avatar.className = "message-avatar";
    avatar.textContent = role === "assistant" ? "D" : "U";

    const body = document.createElement("div");
    body.className = "message-body";

    const name = document.createElement("div");
    name.className = "message-name";
    name.textContent = role === "assistant" ? "Daichi" : "You";

    const text = document.createElement("div");
    text.className = "message-text";

    if (role === "assistant" && window.marked && window.DOMPurify) {
        const html = window.marked.parse(content, {
            breaks: true,
            gfm: true
        });

        text.innerHTML = window.DOMPurify.sanitize(html);
        enhanceCodeBlocks(text);

    } else {
        text.textContent = content;
    }

    body.append(name, text);
    message.append(avatar, body);
    messagesEl.appendChild(message);

    scrollToBottom();

    return message;
}



function addPermissionMessage(permission) {
    const message = document.createElement("div");
    message.className = "message assistant";

    const body = document.createElement("div");
    body.className = "message-body";

    const name = document.createElement("div");
    name.className = "message-name";
    name.textContent = "Daichi";

    const text = document.createElement("div");
    text.className = "message-text";
    text.textContent =
        `Daichi meminta izin untuk membuka aplikasi ${permission.arguments.app_name}.`;

    const actions = document.createElement("div");
    actions.className = "permission-actions";

    const approveButton = document.createElement("button");
    approveButton.type = "button";
    approveButton.textContent = "Setujui";

    const rejectButton = document.createElement("button");
    rejectButton.type = "button";
    rejectButton.textContent = "Tolak";

    approveButton.addEventListener("click", async () => {
        approveButton.disabled = true;
        rejectButton.disabled = true;

        try {
            const approval = await fetch("/api/agent/approve", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    permission_id: permission.permission_id
                })
            });

            const approvalData = await approval.json();

            if (!approval.ok) {
                throw new Error(approvalData.detail || "Persetujuan gagal.");
            }

            const execution = await fetch("/api/agent/execute", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    permission_id: permission.permission_id
                })
            });

            const executionData = await execution.json();

            if (!execution.ok) {
                throw new Error(executionData.detail || "Eksekusi gagal.");
            }

            text.textContent = executionData.success
                ? `Izin diberikan. ${executionData.result.message}`
                : "Tindakan gagal dijalankan.";

            actions.remove();

        } catch (error) {
            text.textContent = "Terjadi kesalahan: " + error.message;
            actions.remove();
        }
    });

    rejectButton.addEventListener("click", async () => {
        approveButton.disabled = true;
        rejectButton.disabled = true;

        try {
            const response = await fetch("/api/agent/reject", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    permission_id: permission.permission_id
                })
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.detail || "Penolakan gagal.");
            }

            text.textContent = "Tindakan ditolak. Tidak ada aplikasi yang dibuka.";
            actions.remove();

        } catch (error) {
            text.textContent = "Terjadi kesalahan: " + error.message;
            actions.remove();
        }
    });

    actions.append(approveButton, rejectButton);
    body.append(name, text, actions);
    message.append(body);
    messagesEl.appendChild(message);

    scrollToBottom();
}


// LOADING

function showLoading() {
    const loading = document.createElement("div");
    loading.className = "message assistant";
    loading.id = "loadingMessage";

    const avatar = document.createElement("div");
    avatar.className = "message-avatar";
    avatar.textContent = "D";

    const body = document.createElement("div");
    body.className = "message-body";

    const name = document.createElement("div");
    name.className = "message-name";
    name.textContent = "Daichi";

    const indicator = document.createElement("div");
    indicator.className = "typing";
    indicator.textContent = "Daichi sedang berpikir...";

    body.append(name, indicator);
    loading.append(avatar, body);
    messagesEl.appendChild(loading);

    scrollToBottom();
}


function removeLoading() {
    document.getElementById("loadingMessage")?.remove();
}


//  LOAD HISTORY

async function loadChatHistory() {
    try {
        const response = await fetch("/api/chats");
        const data = await response.json();

        if (!response.ok || !data.success) {
            throw new Error("Gagal memuat history.");
        }

        recentChats.replaceChildren();

        if (!data.chats.length) {
            recentChats.textContent = "Belum ada percakapan";
            return;
        }

        data.chats.forEach(chat => {
            const item = document.createElement("div");
            item.className = "recent-item";

            if (chat.id === currentChatId) {
                item.classList.add("selected");
            }

            const title = document.createElement("button");
            title.className = "recent-title";
            title.textContent = chat.title;
            title.title = chat.title;
            title.addEventListener("click", () => openChat(chat.id));

            const deleteButton = document.createElement("button");
            deleteButton.className = "delete-chat-btn";
            deleteButton.type = "button";
            deleteButton.textContent = "🗑";
            deleteButton.title = "Hapus percakapan";

            deleteButton.addEventListener("click", async (event) => {
                event.stopPropagation();

                if (!confirm(`Hapus percakapan "${chat.title}"?`)) {
                    return;
                }

                try {
                    const deleteResponse = await fetch(
                        `/api/chats/${chat.id}`,
                        { method: "DELETE" }
                    );

                    const result = await deleteResponse.json();

                    if (!deleteResponse.ok || !result.success) {
                        throw new Error(
                            result.detail || "Gagal menghapus percakapan."
                        );
                    }

                    if (currentChatId === chat.id) {
                        createNewChat();
                    } else {
                        await loadChatHistory();
                    }

                    await loadTokenUsage();

                } catch (error) {
                    alert(error.message);
                }
            });

            item.append(title, deleteButton);
            recentChats.appendChild(item);
        });

    } catch (error) {
        console.error("History error:", error);
        recentChats.textContent = "Gagal memuat history";
    }
}

// OPEN OLD CHAT

async function openChat(chatId) {
    if (isLoading) return;

    try {
        const response = await fetch(`/api/chats/${chatId}`);
        const data = await response.json();

        if (!response.ok || !data.success) {
            throw new Error(data.detail || "Gagal membuka chat.");
        }

        const chat = data.chat;

        currentChatId = chat.id;

        conversation = chat.messages.map(message => ({
            role: message.role,
            content: message.content
        }));

        messagesEl.replaceChildren();

        chat.messages.forEach(message => {
            addMessage(message.role, message.content);
        });

        welcome.style.display = "none";
        chatContainer.classList.add("active");

        await loadChatHistory();

    } catch (error) {
        console.error("Open chat error:", error);
        alert(error.message);
    }
}


// NEW CHAT

function createNewChat() {
    if (isLoading) return;

    conversation = [];
    currentChatId = null;

    messagesEl.replaceChildren();

    chatContainer.classList.remove("active");
    welcome.style.display = "flex";

    messageInput.value = "";
    messageInput.style.height = "auto";
    messageInput.focus();

    loadChatHistory();
}


// SEND MESSAGE

async function sendMessage(customMessage = null) {
    const content = (customMessage ?? messageInput.value).trim();

    if (!content || isLoading) return;

    isLoading = true;
    sendBtn.disabled = true;

    welcome.style.display = "none";
    chatContainer.classList.add("active");

    messageInput.value = "";
    messageInput.style.height = "auto";

    conversation.push({
        role: "user",
        content
    });

    addMessage("user", content);
    showLoading();

    try {
        // PERIKSA PERINTAH AGENT
        const agentResponse = await fetch("/api/agent/command", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                command: content
            })
        });

        const agentData = await agentResponse.json();

        if (!agentResponse.ok) {
            throw new Error(
                agentData.detail || "Gagal memproses perintah Agent."
            );
        }

        if (agentData.recognized) {
            currentChatId = agentData.chat_id;

            removeLoading();
            addPermissionMessage(agentData.permission);

            await loadChatHistory();
            return;
        }

        // JIKA BUKAN PERINTAH AGENT, LANJUT KE AI CHAT
        const response = await fetch("/api/chat", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                chat_id: currentChatId,
                messages: conversation.slice(-20)
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(
                data.detail || "Terjadi kesalahan pada server."
            );
        }

        if (!data.success || typeof data.reply !== "string") {
            throw new Error("Format jawaban Daichi tidak valid.");
        }

        currentChatId = data.chat_id;

        conversation.push({
            role: "assistant",
            content: data.reply
        });

        removeLoading();
        addMessage("assistant", data.reply);

        await loadChatHistory();

    } catch (error) {
        removeLoading();

        addMessage(
            "assistant",
            "Maaf, terjadi kesalahan: " + error.message
        );

        console.error("Daichi error:", error);

    } finally {
        isLoading = false;
        sendBtn.disabled = false;
        messageInput.focus();
    }
}


// EVENT LISTENERS

sendBtn.addEventListener("click", () => sendMessage());

messageInput.addEventListener("keydown", event => {
    if (event.key === "Enter" && !event.shiftKey) {
        event.preventDefault();
        sendMessage();
    }
});

messageInput.addEventListener("input", () => {
    messageInput.style.height = "auto";

    messageInput.style.height =
        Math.min(messageInput.scrollHeight, 180) + "px";
});

document.querySelectorAll("[data-prompt]").forEach(button => {
    button.addEventListener("click", () => {
        sendMessage(button.dataset.prompt);
    });
});

newChatBtn.addEventListener("click", createNewChat);


// INITIALIZATION

loadChatHistory();

// TOKEN USAGE
async function loadTokenUsage() {
    try {
        const response = await fetch("/api/usage");

        if (!response.ok) return;

        const data = await response.json();
        const usage = data.usage;

        document.getElementById("totalTokens").textContent =
            Number(usage.total_tokens).toLocaleString("id-ID");

        document.getElementById("inputTokens").textContent =
            Number(usage.input_tokens).toLocaleString("id-ID");

        document.getElementById("outputTokens").textContent =
            Number(usage.output_tokens).toLocaleString("id-ID");

    } catch (error) {
        console.error("Gagal memuat token:", error);
    }
}

loadTokenUsage();
// SETTINGS MODAL

const settingsBtn = document.getElementById("settingsBtn");
const settingsOverlay = document.getElementById("settingsOverlay");
const closeSettings = document.getElementById("closeSettings");

settingsBtn.addEventListener("click", () => {
    settingsOverlay.classList.add("active");
});

closeSettings.addEventListener("click", () => {
    settingsOverlay.classList.remove("active");
});

settingsOverlay.addEventListener("click", (event) => {
    if (event.target === settingsOverlay) {
        settingsOverlay.classList.remove("active");
    }
});
// DAICHI MODEL SETTINGS

const modelSelect = document.getElementById("modelSelect");
const saveModelBtn = document.getElementById("saveModel");

async function loadAvailableModels() {
    try {
        modelSelect.innerHTML = '<option value="">Memuat model...</option>';

        const response = await fetch("/api/models");
        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Gagal memuat model.");
        }

        modelSelect.innerHTML = "";

        data.models.forEach(model => {
            const option = document.createElement("option");

            option.value = model.id;
            option.textContent = model.name;

            modelSelect.appendChild(option);
        });

        modelSelect.value = data.selected_model;
const activeModel = data.models.find(
    model => model.id === data.selected_model
);

document.querySelector(".model").textContent =
    "● " + (activeModel?.name || "OpenRouter Free");


    } catch (error) {
        modelSelect.innerHTML =
            '<option value="">Gagal memuat model</option>';

        console.error("Model error:", error);
    }
}

modelSelect.addEventListener("change", async () => {
    const selectedModel = modelSelect.value;

    if (!selectedModel) return;

    modelSelect.disabled = true;

    try {
        const response = await fetch("/api/models", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                model: selectedModel
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Gagal menyimpan model.");
        }

        const activeModel = [...modelSelect.options].find(
            option => option.value === selectedModel
        );

        document.querySelector(".model").textContent =
            "● " + (activeModel?.textContent || selectedModel);

        saveModelBtn.textContent = "Model tersimpan ✓";

    } catch (error) {
        alert(error.message);
        await loadAvailableModels();
    } finally {
        modelSelect.disabled = false;
    }
});


async function loadProviderStatus() {
    const container = document.getElementById("providerStatus");

    try {
        container.textContent = "Memuat status provider...";

        const response = await fetch("/api/providers/status");
        const data = await response.json();

        if (!response.ok || !data.success) {
            throw new Error("Gagal memuat status provider.");
        }

        container.replaceChildren();

        const providerSelect = document.getElementById("activeProviderSelect");
        providerSelect.replaceChildren();

        data.providers.forEach(provider => {
            const option = document.createElement("option");
            option.value = provider.id;
            option.textContent = provider.name +
                (provider.enabled ? "" : " (Tidak tersedia)");
            option.disabled = !provider.enabled;
            providerSelect.appendChild(option);
        });

        if (data.active_provider) {
            providerSelect.value = data.active_provider;
        }

        data.providers.forEach(provider => {
            const item = document.createElement("div");
            const name = document.createElement("strong");
            const status = document.createElement("span");

            const isPrimary = data.fallback_order[0] === provider.id;

            name.textContent = provider.name;

            if (isPrimary) {
                const primary = document.createElement("small");
                primary.textContent = "Provider Utama";
                primary.className = "provider-primary";
                name.appendChild(primary);
            }

            if (provider.enabled) {
                status.textContent = "● Aktif";
                status.className = "provider-active";
            } else if (provider.configured) {
                status.textContent = "● Nonaktif";
                status.className = "provider-disabled";
            } else {
                status.textContent = "● Belum dikonfigurasi";
                status.className = "provider-unconfigured";
            }

            item.append(name, status);
            container.appendChild(item);
        });

    } catch (error) {
        container.textContent = "Gagal memuat status provider.";
        console.error("Provider status error:", error);
    }
}


const saveProviderBtn = document.getElementById("saveProvider");

saveProviderBtn.addEventListener("click", async () => {
    const providerSelect = document.getElementById("activeProviderSelect");
    const providerId = providerSelect.value;

    saveProviderBtn.disabled = true;
    saveProviderBtn.textContent = "Menyimpan...";

    try {
        const response = await fetch("/api/providers/active", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                provider_id: providerId
            })
        });

        const data = await response.json();

        if (!response.ok || !data.success) {
            throw new Error(data.detail || "Gagal menyimpan provider.");
        }

        saveProviderBtn.textContent = "Tersimpan ✓";
	await loadProviderStatus();
	await loadAvailableModels();

    } catch (error) {
        alert(error.message);
        saveProviderBtn.textContent = "Gagal menyimpan";
    }

    saveProviderBtn.disabled = false;

    setTimeout(() => {
        saveProviderBtn.textContent = "Simpan Provider";
    }, 2000);
});


async function loadProviderStats() {
    const container = document.getElementById("providerStats");

    try {
        container.textContent = "Memuat statistik...";

        const response = await fetch("/api/providers/stats");
        const data = await response.json();

        if (!response.ok || !data.success) {
            throw new Error("Gagal memuat statistik.");
        }

        container.replaceChildren();

        if (!data.stats.length) {
            container.textContent = "Belum ada aktivitas API.";
            return;
        }

        data.stats.forEach(stat => {
            const card = document.createElement("div");
            card.className = "provider-stat-card";

            const title = document.createElement("strong");
            title.textContent = stat.provider;

            const details = document.createElement("div");
            details.className = "provider-stat-details";

            const values = [
                ["Total Request", stat.total_requests],
                ["Berhasil", stat.successful_requests],
                ["Gagal", stat.failed_requests],
                ["Rata-rata Respons", `${stat.average_response_ms} ms`],
                ["Total Token", Number(stat.total_tokens).toLocaleString("id-ID")]
            ];

            values.forEach(([label, value]) => {
                const line = document.createElement("p");
                line.textContent = `${label}: ${value}`;
                details.appendChild(line);
            });

            card.append(title, details);
            container.appendChild(card);
        });

    } catch (error) {
        container.textContent = "Gagal memuat statistik API.";
        console.error("Provider stats error:", error);
    }
}

settingsBtn.addEventListener("click", loadProviderStatus);
settingsBtn.addEventListener("click", loadAvailableModels);

settingsBtn.addEventListener("click", loadProviderStats);
