// Chat Agent UI Logic and Document Clause Explanations
document.addEventListener("DOMContentLoaded", () => {
    const chatForm = document.getElementById("chat-form");
    const chatInput = document.getElementById("chat-input");
    const chatMessages = document.getElementById("chat-messages");
    
    // Auto Scroll helper
    const scrollToBottom = () => {
        if (chatMessages) {
            chatMessages.scrollTop = chatMessages.scrollHeight;
        }
    };
    
    scrollToBottom();
    
    if (chatForm) {
        chatForm.addEventListener("submit", async (e) => {
            e.preventDefault();
            const message = chatInput.value.trim();
            if (!message) return;
            
            // Append User Message bubble
            appendMessage(message, "user");
            chatInput.value = "";
            scrollToBottom();
            
            // Append Agent Typing Placeholder
            const typingBubble = appendMessage("Thinking... 🤖", "agent", true);
            scrollToBottom();
            
            try {
                const response = await fetch("/api/chat", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ message: message })
                });
                
                if (!response.ok) throw new Error("Connection error.");
                const data = await response.json();
                
                // Remove typing placeholder
                typingBubble.remove();
                
                // Append Agent Response
                const formattedResponse = formatMarkdown(data.response);
                appendMessage(formattedResponse, "agent", false, true);
                scrollToBottom();
                
                // If the agent created a document, reload or show redirect notice after brief delay
                if (data.action_taken === "generate_document" && data.document_id) {
                    setTimeout(() => {
                        appendMessage(`💡 *Tip: Click [here](/document/${data.document_id}) to view or edit the newly created document details.*`, "agent", false, true);
                        scrollToBottom();
                    }, 1500);
                }
                
            } catch (err) {
                typingBubble.remove();
                appendMessage("Sorry, I encountered an issue connecting to the AI brain.", "agent");
                scrollToBottom();
            }
        });
    }
    
    // Auxiliary Function: Clause Explanations
    const explainButtons = document.querySelectorAll(".explain-clause-btn");
    explainButtons.forEach(btn => {
        btn.addEventListener("click", async () => {
            const title = btn.getAttribute("data-clause-title");
            const rawText = btn.getAttribute("data-clause-text");
            const outputContainer = document.getElementById(`explanation-${btn.getAttribute("data-clause-id")}`);
            
            outputContainer.innerHTML = `<div class="spinner-border spinner-border-sm text-primary" role="status"></div> Translating legalese...`;
            outputContainer.classList.remove("d-none");
            
            try {
                const res = await fetch("/api/clause/explain", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ title: title, text: rawText })
                });
                
                if (!res.ok) throw new Error("Explanation failed.");
                const data = await res.json();
                
                outputContainer.innerHTML = `
                    <div class="alert alert-info mt-2 border-0 shadow-sm" style="background: rgba(99, 102, 241, 0.1); color: #f3f4f6; border-left: 3px solid #6366f1 !important;">
                        <h6 class="text-indigo fw-bold">🤖 Simple English Translation:</h6>
                        <p class="mb-0 small" style="line-height: 1.5;">${data.explanation}</p>
                    </div>
                `;
            } catch (e) {
                outputContainer.innerHTML = `<span class="text-danger text-sm">Failed to generate explanation. Check internet connection.</span>`;
            }
        });
    });
    
    // Bubble Insertion Helper
    function appendMessage(text, sender, isTyping = false, htmlContent = false) {
        const bubble = document.createElement("div");
        bubble.className = `chat-message ${sender} animated-fade`;
        if (isTyping) {
            bubble.classList.add("typing-placeholder");
        }
        
        if (htmlContent) {
            bubble.innerHTML = text;
        } else {
            bubble.textContent = text;
        }
        
        chatMessages.appendChild(bubble);
        return bubble;
    }
    
    // Simple regex-based formatter for Markdown bold/italic/links
    function formatMarkdown(text) {
        let formatted = text
            .replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")
            .replace(/\*(.*?)\*/g, "<em>$1</em>")
            .replace(/\[(.*?)\]\((.*?)\)/g, "<a href='$2' class='text-indigo font-bold'>$1</a>")
            .replace(/\n/g, "<br>");
        return formatted;
    }
});
