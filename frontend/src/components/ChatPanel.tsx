import { useState, useRef, useEffect, useCallback } from "react";
import axios from "axios";
import type { SessionState } from "../hooks/useSession";

// Web Speech API
const SpeechRecognition = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;

const QUICK_ACTIONS = [
  { icon: "📄", label: "Audit licenses" },
  { icon: "📊", label: "Analyse CSV data" },
  { icon: "🔍", label: "Find compliance gaps" },
  { icon: "✍️", label: "Draft audit response" },
];

interface Props { session: SessionState; }

export function ChatPanel({ session }: Props) {
  const [input, setInput] = useState("");
  const [files, setFiles] = useState<File[]>([]);
  const [dragging, setDragging] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const [isListening, setIsListening] = useState(false);
  const recognitionRef = useRef<any>(null);

  // Speech recognition setup
  useEffect(() => {
    if (SpeechRecognition) {
      recognitionRef.current = new SpeechRecognition();
      recognitionRef.current.continuous = false;
      recognitionRef.current.interimResults = false;

      recognitionRef.current.onresult = async (event: any) => {
        const transcript = event.results[0][0].transcript;
        setIsListening(false);
        if (!session.sessionId) return;
        try {
          const res = await axios.post(`/api/sessions/${session.sessionId}/voice`, { goal: transcript });
          const responseText = res.data.response;
          const synth = window.speechSynthesis;
          const utterance = new SpeechSynthesisUtterance(responseText);
          synth.speak(utterance);
        } catch (e) {
          console.error("Voice processing failed", e);
        }
      };

      recognitionRef.current.onerror = (e: any) => {
        setIsListening(false);
        if (e.error === "not-allowed") {
          alert("Microphone blocked. Use http://127.0.0.1 instead of localhost, or check browser permissions.");
        }
      };
      recognitionRef.current.onend = () => setIsListening(false);
    }
  }, [session.sessionId]);

  const toggleListen = () => {
    if (!recognitionRef.current) return alert("Speech recognition not supported.");
    if (isListening) {
      recognitionRef.current.stop();
      setIsListening(false);
    } else {
      if (!session.sessionId) return alert("Send a text message first to start a session.");
      recognitionRef.current.start();
      setIsListening(true);
    }
  };

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [session.messages, session.todos]);

  const handleSubmit = useCallback(async () => {
    const goal = input.trim();
    if (!goal || session.isRunning) return;
    setInput("");
    setFiles([]);
    await session.sendGoal(goal, files);
  }, [input, files, session]);

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) handleSubmit();
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragging(false);
    const dropped = Array.from(e.dataTransfer.files).filter(f =>
      f.name.endsWith(".pdf") || f.name.endsWith(".csv") || f.name.endsWith(".xlsx")
    );
    setFiles(prev => [...prev, ...dropped]);
  };

  const removeFile = (i: number) => setFiles(prev => prev.filter((_, idx) => idx !== i));
  const isEmpty = session.messages.length === 0;

  // Render inline task steps (Manus-style)
  const renderTaskSteps = () => {
    if (session.todos.length === 0) return null;
    const statusIcon = (status: string) => {
      switch (status) {
        case "completed": return "✓";
        case "in_progress": return "●";
        case "failed": return "✗";
        default: return "○";
      }
    };
    return (
      <div style={{ paddingLeft: 36, marginTop: 4 }}>
        {session.todos.map((todo, i) => (
          <div key={todo.id || i} className="task-step animate-slide-in" style={{ paddingLeft: 0 }}>
            <div className={`task-step-icon ${todo.status}`}>
              {statusIcon(todo.status)}
            </div>
            <div className="task-step-label">
              {todo.title}
              {todo.agent && (
                <div className="sub">→ {todo.agent} agent</div>
              )}
            </div>
          </div>
        ))}
      </div>
    );
  };

  return (
    <div style={{ flex: 1, display: "flex", flexDirection: "column", overflow: "hidden" }}>
      {/* ── Scroll area ── */}
      <div className="chat-scroll">
        {isEmpty ? (
          /* ── Welcome Screen ── */
          <div className="welcome-container">
            <h1 className="welcome-title">What can I do for you?</h1>

            {/* Floating input for welcome */}
            <div style={{ maxWidth: 680, width: "100%", padding: "0 24px" }}>
              {renderInputBar()}
            </div>

            {/* Quick actions */}
            <div className="quick-actions" style={{ marginTop: 16 }}>
              {QUICK_ACTIONS.map((action, i) => (
                <button
                  key={i}
                  className="quick-chip"
                  onClick={() => setInput(action.label)}
                >
                  <span className="chip-icon">{action.icon}</span>
                  {action.label}
                </button>
              ))}
            </div>
          </div>
        ) : (
          /* ── Message Thread ── */
          <div style={{ flex: 1, padding: "16px 0" }}>
            <div className="chat-centered">
              {session.messages.map((msg, idx) => (
                <div key={msg.id} className="animate-fade-in">
                  {msg.role === "user" ? (
                    <div className="user-message">
                      <div className="user-message-bubble">
                        {msg.content}
                      </div>
                    </div>
                  ) : (
                    <div className="agent-message" style={{ marginBottom: 16 }}>
                      {/* Only show header for the first agent message or when agent changes */}
                      {(idx === 0 || session.messages[idx - 1]?.role === "user") && (
                        <div className="agent-header">
                          <div className="agent-icon">
                            {msg.agent ? msg.agent.charAt(0).toUpperCase() : "L"}
                          </div>
                          <span className="agent-name">
                            {msg.agent || "lcs"}
                          </span>
                        </div>
                      )}
                      <div className="agent-body">
                        <pre style={{
                          whiteSpace: "pre-wrap", fontFamily: "inherit", margin: 0,
                          fontSize: 15, lineHeight: 1.7
                        }}>
                          {msg.content}
                        </pre>
                      </div>

                      {/* Show inline task steps after first agent message */}
                      {idx === 1 && renderTaskSteps()}
                    </div>
                  )}
                </div>
              ))}

              {/* Thinking indicator */}
              {session.isRunning && (
                <div className="thinking-indicator animate-fade-in">
                  <div className="thinking-dots">
                    <span /><span /><span />
                  </div>
                  <span>Thinking</span>
                </div>
              )}

              <div ref={messagesEndRef} />
            </div>
          </div>
        )}
      </div>

      {/* ── Bottom Task Progress (shown during active session, Manus-style) ── */}
      {session.isRunning && session.todos.length > 0 && !isEmpty && (
        <div style={{ display: "flex", justifyContent: "center" }}>
          <div className="task-progress-bar">
            <div className="task-progress-header">
              <div className="task-progress-title">
                <span style={{
                  width: 8, height: 8, borderRadius: "50%",
                  background: "var(--accent-blue)",
                  animation: "pulse-dot 1.4s ease-in-out infinite",
                  display: "inline-block"
                }} />
                Task progress
              </div>
              <span className="task-progress-count">
                {session.todos.filter(t => t.status === "completed").length} / {session.todos.length}
              </span>
            </div>
            <div className="task-progress-items">
              {session.todos.slice(0, 3).map((todo, i) => (
                <div key={todo.id || i} className="task-progress-item">
                  <span className="icon">
                    {todo.status === "completed" ? "✓" : todo.status === "in_progress" ? "●" : "○"}
                  </span>
                  {todo.title}
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* ── Fixed Input (when in conversation mode) ── */}
      {!isEmpty && (
        <div className="input-container">
          {renderInputBar()}
        </div>
      )}
    </div>
  );

  // ── Shared Input Bar Component ──
  function renderInputBar() {
    return (
      <div
        onDragOver={e => { e.preventDefault(); setDragging(true); }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
      >
        {/* Attached files */}
        {files.length > 0 && (
          <div className="attached-files">
            {files.map((f, i) => (
              <div key={i} className="attached-file">
                <span>{f.name.endsWith(".pdf") ? "📄" : "📊"}</span>
                <span>{f.name}</span>
                <button onClick={() => removeFile(i)}>×</button>
              </div>
            ))}
          </div>
        )}

        {dragging && (
          <div className="drop-overlay">
            Drop PDF or CSV files here
          </div>
        )}

        <div className="input-bar">
          <textarea
            ref={textareaRef}
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Assign a task or ask anything"
            rows={1}
            className="input-textarea"
            onInput={e => {
              const el = e.currentTarget;
              el.style.height = "auto";
              el.style.height = Math.min(el.scrollHeight, 160) + "px";
            }}
          />

          <div className="input-toolbar">
            <div className="input-toolbar-left">
              {/* Attach */}
              <button
                className="toolbar-btn"
                onClick={() => fileInputRef.current?.click()}
                title="Attach file"
              >
                ＋
              </button>
              <input
                ref={fileInputRef}
                type="file"
                multiple
                accept=".pdf,.csv,.xlsx"
                style={{ display: "none" }}
                onChange={e => {
                  const picked = Array.from(e.target.files || []);
                  setFiles(prev => [...prev, ...picked]);
                  e.target.value = "";
                }}
              />

              {/* Settings / mode buttons */}
              <button className="toolbar-btn" title="Settings">⚙</button>
              <button className="toolbar-btn" title="Chat mode">💬</button>
            </div>

            <div className="input-toolbar-right">
              {/* Voice */}
              <button
                className={`toolbar-btn ${isListening ? "active" : ""}`}
                onClick={toggleListen}
                disabled={!session.sessionId && !isEmpty}
                title="Voice input"
              >
                🎤
              </button>

              {/* Send */}
              <button
                className={`send-btn ${session.isRunning ? "stop" : ""}`}
                onClick={session.isRunning ? undefined : handleSubmit}
                disabled={!input.trim() && !session.isRunning}
                title={session.isRunning ? "Stop" : "Send"}
              >
                {session.isRunning ? "■" : "↑"}
              </button>
            </div>
          </div>
        </div>
      </div>
    );
  }
}
