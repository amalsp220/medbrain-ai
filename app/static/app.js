const state = {
  userId: null,
  loading: false,
};

const elements = {
  userId: document.getElementById("userId"),
  copyUserId: document.getElementById("copyUserId"),
  newSession: document.getElementById("newSession"),
  restoreUserId: document.getElementById("restoreUserId"),
  restoreSession: document.getElementById("restoreSession"),
  memoryList: document.getElementById("memoryList"),
  statusPill: document.getElementById("statusPill"),
  conversationShell: document.getElementById("conversationShell"),
  messages: document.getElementById("messages"),
  emptyState: document.getElementById("emptyState"),
  chatForm: document.getElementById("chatForm"),
  messageInput: document.getElementById("messageInput"),
  sendButton: document.getElementById("sendButton"),
  messageTemplate: document.getElementById("messageTemplate"),
  promptChips: Array.from(document.querySelectorAll(".prompt-chip")),
};

function setStatus(text) {
  elements.statusPill.textContent = text;
}

function renderMemory(notes) {
  if (!notes || notes.length === 0) {
    elements.memoryList.innerHTML = '<div class="memory-empty">No stored notes yet.</div>';
    return;
  }

  elements.memoryList.innerHTML = notes
    .map((note) => `<div class="memory-item">${escapeHtml(note)}</div>`)
    .join("");
}

function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text;
  return div.innerHTML;
}

function updateEmptyState() {
  const hasMessages = elements.messages.querySelector(".message-row") !== null;
  elements.emptyState.classList.toggle("hidden", hasMessages);
}

function scrollConversationToBottom(behavior = "smooth") {
  elements.conversationShell.scrollTo({
    top: elements.conversationShell.scrollHeight,
    behavior,
  });
}

function addMessage(role, content) {
  const fragment = elements.messageTemplate.content.cloneNode(true);
  const article = fragment.querySelector(".message-row");
  const avatar = fragment.querySelector(".message-avatar");
  article.classList.add(role);
  fragment.querySelector(".message-role").textContent = role === "assistant" ? "MedBRAIN AI" : "You";
  avatar.textContent = role === "assistant" ? "MB" : "You";
  fragment.querySelector(".message-bubble").textContent = content;
  elements.messages.appendChild(fragment);
  updateEmptyState();
  scrollConversationToBottom();
  return elements.messages.lastElementChild;
}

function clearMessages() {
  elements.messages.querySelectorAll(".message-row").forEach((node) => node.remove());
  updateEmptyState();
}

async function api(url, options = {}) {
  const response = await fetch(url, {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  });

  if (!response.ok) {
    const payload = await response.json().catch(() => ({ detail: "Unknown error" }));
    throw new Error(payload.detail || "Request failed");
  }

  return response.json();
}

async function createSession() {
  const payload = await api("/api/session", { method: "POST" });
  state.userId = payload.user_id;
  localStorage.setItem("medbrain-user-id", state.userId);
  elements.userId.textContent = state.userId;
  renderMemory([]);
  clearMessages();
  addMessage(
    "assistant",
    "Your MedBRAIN AI chat is ready. Ask about symptoms, diseases, treatments, medicines, or medical terms."
  );
}

async function loadHistory(userId) {
  const payload = await api(`/api/history/${encodeURIComponent(userId)}`);
  state.userId = payload.user_id;
  localStorage.setItem("medbrain-user-id", state.userId);
  elements.userId.textContent = state.userId;
  renderMemory(payload.memory_notes);
  clearMessages();

  if (payload.messages.length === 0) {
    addMessage("assistant", "This session is active and ready.");
  } else {
    payload.messages.forEach((message) => addMessage(message.role, message.content));
    scrollConversationToBottom("auto");
  }
}

async function restoreOrCreateInitialSession() {
  const saved = localStorage.getItem("medbrain-user-id");
  if (!saved) {
    await createSession();
    return;
  }

  try {
    await loadHistory(saved);
  } catch (error) {
    await createSession();
  }
}

async function loadStatus() {
  try {
    const payload = await api("/api/status", { method: "GET" });
    const indexState = payload.indexed ? "Indexed" : "Index pending";
    setStatus(payload.ready ? `${indexState} | Ready` : "Add OpenAI key to start");
  } catch (error) {
    setStatus("Status unavailable");
  }
}

async function sendMessage(event) {
  event.preventDefault();
  if (state.loading) {
    return;
  }

  const message = elements.messageInput.value.trim();
  if (!message || !state.userId) {
    return;
  }

  state.loading = true;
  elements.sendButton.disabled = true;
  elements.messageInput.style.height = "auto";
  elements.messageInput.value = "";
  addMessage("user", message);
  const placeholder = addMessage("assistant", "MedBRAIN AI is thinking...");

  try {
    const payload = await api("/api/chat", {
      method: "POST",
      body: JSON.stringify({
        user_id: state.userId,
        message,
      }),
    });

    placeholder.querySelector(".message-bubble").textContent = payload.answer;
    renderMemory(payload.memory_notes);
    setStatus("Indexed | Ready");
    scrollConversationToBottom();
  } catch (error) {
    placeholder.querySelector(".message-bubble").textContent = `I hit an issue: ${error.message}`;
    setStatus("Request failed");
    scrollConversationToBottom();
  } finally {
    state.loading = false;
    elements.sendButton.disabled = false;
    elements.messageInput.focus();
  }
}

elements.chatForm.addEventListener("submit", sendMessage);
elements.messageInput.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    elements.chatForm.requestSubmit();
  }
});

elements.newSession.addEventListener("click", async () => {
  await createSession();
  elements.messageInput.focus();
});

elements.restoreSession.addEventListener("click", async () => {
  const userId = elements.restoreUserId.value.trim();
  if (!userId) {
    return;
  }

  try {
    await loadHistory(userId);
    elements.messageInput.focus();
  } catch (error) {
    alert(error.message);
  }
});

elements.copyUserId.addEventListener("click", async () => {
  if (!state.userId) {
    return;
  }

  await navigator.clipboard.writeText(state.userId);
  elements.copyUserId.textContent = "Copied";
  setTimeout(() => {
    elements.copyUserId.textContent = "Copy";
  }, 1200);
});

window.addEventListener("load", async () => {
  await Promise.all([loadStatus(), restoreOrCreateInitialSession()]);
  elements.messageInput.focus();
});

elements.messageInput.addEventListener("input", () => {
  elements.messageInput.style.height = "auto";
  elements.messageInput.style.height = `${Math.min(elements.messageInput.scrollHeight, 220)}px`;
});

elements.promptChips.forEach((chip) => {
  chip.addEventListener("click", () => {
    elements.messageInput.value = chip.dataset.prompt || "";
    elements.messageInput.dispatchEvent(new Event("input"));
    elements.messageInput.focus();
  });
});
