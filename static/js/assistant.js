// SecureX Lab - AI Assistant widget (calls /api/assistant, a simple
// rule-based responder running fully on the Flask server - no external AI API).
document.addEventListener("DOMContentLoaded", function () {
  const toggle = document.getElementById("ai-widget-toggle");
  const panel = document.getElementById("ai-widget-panel");
  const closeBtn = document.getElementById("ai-widget-close");
  const messages = document.getElementById("ai-widget-messages");
  const input = document.getElementById("ai-widget-input");
  const sendBtn = document.getElementById("ai-widget-send");

  if (!toggle) return;

  toggle.addEventListener("click", () => panel.classList.toggle("open"));
  closeBtn.addEventListener("click", () => panel.classList.remove("open"));

  function addMessage(text, who) {
    const div = document.createElement("div");
    div.className = "ai-msg " + who;
    div.textContent = text;
    messages.appendChild(div);
    messages.scrollTop = messages.scrollHeight;
  }

  async function send() {
    const text = input.value.trim();
    if (!text) return;
    addMessage(text, "user");
    input.value = "";
    try {
      const res = await fetch("/api/assistant", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text }),
      });
      const data = await res.json();
      addMessage(data.reply, "bot");
    } catch (err) {
      addMessage("Sorry, I couldn't reach the assistant service.", "bot");
    }
  }

  sendBtn.addEventListener("click", send);
  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter") send();
  });
});
