import { useState } from "react";
import type { SessionState, SandboxStatus } from "../hooks/useSession";

type TabId = "browser" | "terminal" | "files" | "progress";

interface Props {
  session: SessionState;
}

const STATUS_LABELS: Record<SandboxStatus, { label: string; icon: string; color: string }> = {
  idle:                  { label: "Idle",               icon: "○", color: "var(--text-muted)" },
  creating:              { label: "Starting task computer…", icon: "◌", color: "var(--accent-amber)" },
  ready:                 { label: "Task computer ready", icon: "◉", color: "var(--accent-green)" },
  running:               { label: "Executing",          icon: "●", color: "var(--accent-amber)" },
  waiting_for_approval:  { label: "Waiting for approval", icon: "◎", color: "var(--accent-orange)" },
  completed:             { label: "Completed",          icon: "✓", color: "var(--accent-green)" },
  failed:                { label: "Failed",             icon: "✗", color: "var(--accent-red)" },
};

export function TaskComputer({ session }: Props) {
  const [activeTab, setActiveTab] = useState<TabId>("browser");

  const statusInfo = STATUS_LABELS[session.sandboxStatus] || STATUS_LABELS.idle;

  // Only show when a session exists
  if (!session.sessionId && session.sandboxStatus === "idle") {
    return (
      <div className="task-computer">
        <div className="tc-empty">
          <div className="tc-empty-icon">💻</div>
          <div className="tc-empty-title">Task Computer</div>
          <div className="tc-empty-text">
            Submit a task to open the workbench.
            <br />
            You'll see browser activity, terminal output, files,
            <br />
            and progress as the agent works.
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="task-computer">
      {/* Status bar */}
      <div className="tc-status-bar">
        <div className="tc-status-indicator">
          <span style={{
            color: statusInfo.color,
            fontSize: 12,
            animation: session.sandboxStatus === "running" || session.sandboxStatus === "creating"
              ? "pulse-dot 1.4s ease-in-out infinite" : "none",
          }}>
            {statusInfo.icon}
          </span>
          <span style={{ color: statusInfo.color, fontSize: 12, fontWeight: 500 }}>
            {statusInfo.label}
          </span>
        </div>
        {session.currentAgent && (
          <span className="tc-agent-badge">
            🤖 {session.currentAgent}
          </span>
        )}
      </div>

      {/* Tab bar */}
      <div className="tc-tabs">
        {(["browser", "terminal", "files", "progress"] as TabId[]).map(tab => (
          <button
            key={tab}
            className={`tc-tab ${activeTab === tab ? "active" : ""}`}
            onClick={() => setActiveTab(tab)}
          >
            {{
              browser: "🌐 Browser",
              terminal: "⬛ Terminal",
              files: "📁 Files",
              progress: "📊 Progress",
            }[tab]}
            {tab === "terminal" && session.terminalLogs.length > 0 && (
              <span className="tc-tab-badge">{session.terminalLogs.length}</span>
            )}
            {tab === "files" && session.vfsFiles.length > 0 && (
              <span className="tc-tab-badge">{session.vfsFiles.length}</span>
            )}
          </button>
        ))}
      </div>

      {/* Tab content */}
      <div className="tc-content">
        {activeTab === "browser" && <BrowserTab session={session} />}
        {activeTab === "terminal" && <TerminalTab session={session} />}
        {activeTab === "files" && <FilesTab session={session} />}
        {activeTab === "progress" && <ProgressTab session={session} />}
      </div>
    </div>
  );
}


// ── Browser Tab ──
function BrowserTab({ session }: { session: SessionState }) {
  if (session.sandboxStatus === "creating") {
    return (
      <div className="tc-placeholder">
        <div className="tc-spinner" />
        <div style={{ marginTop: 12, fontSize: 13, color: "var(--text-muted)" }}>
          Starting task computer…
        </div>
      </div>
    );
  }

  if (session.browserScreenshot) {
    return (
      <div className="tc-browser-view">
        {session.browserUrl && (
          <div className="tc-browser-url-bar">
            <span style={{ fontSize: 11, color: "var(--accent-green)" }}>●</span>
            <span className="tc-url-text">{session.browserUrl}</span>
          </div>
        )}
        <img src={session.browserScreenshot} alt="Browser" className="tc-screenshot" />
      </div>
    );
  }

  return (
    <div className="tc-placeholder">
      <div style={{ fontSize: 32, marginBottom: 8 }}>🌐</div>
      <div style={{ fontSize: 13, color: "var(--text-muted)", textAlign: "center", lineHeight: 1.6 }}>
        {session.sandboxStatus === "running" ? (
          <>
            Agent is working…
            <br />
            <span style={{ fontSize: 12 }}>Browser activity will appear here</span>
          </>
        ) : session.sandboxStatus === "completed" ? (
          "No browser activity recorded"
        ) : (
          "Waiting for browser activity"
        )}
      </div>
    </div>
  );
}


// ── Terminal Tab ──
function TerminalTab({ session }: { session: SessionState }) {
  if (session.terminalLogs.length === 0) {
    return (
      <div className="tc-placeholder">
        <div style={{ fontSize: 32, marginBottom: 8 }}>⬛</div>
        <div style={{ fontSize: 13, color: "var(--text-muted)" }}>
          {session.isRunning ? "Waiting for commands…" : "No terminal activity"}
        </div>
      </div>
    );
  }

  return (
    <div className="tc-terminal">
      {session.terminalLogs.map(entry => (
        <div key={entry.id} className="tc-terminal-entry">
          <div className="tc-terminal-cmd">
            <span className="tc-terminal-prompt">$</span>
            <span>{entry.command}</span>
            {entry.agent && (
              <span className="tc-terminal-agent">({entry.agent})</span>
            )}
          </div>
          <pre className="tc-terminal-output">{entry.output}</pre>
          {entry.exitCode !== undefined && entry.exitCode !== 0 && (
            <div className="tc-terminal-exit" style={{ color: "var(--accent-red)" }}>
              Exit code: {entry.exitCode}
            </div>
          )}
        </div>
      ))}
    </div>
  );
}


// ── Files Tab ──
function FilesTab({ session }: { session: SessionState }) {
  const [selectedFile, setSelectedFile] = useState<string | null>(null);

  if (session.vfsFiles.length === 0 && session.uploadedFiles.length === 0) {
    return (
      <div className="tc-placeholder">
        <div style={{ fontSize: 32, marginBottom: 8 }}>📁</div>
        <div style={{ fontSize: 13, color: "var(--text-muted)" }}>
          {session.isRunning ? "Files will appear here" : "No files in workspace"}
        </div>
      </div>
    );
  }

  const selected = session.vfsFiles.find(f => f.path === selectedFile);

  return (
    <div className="tc-files">
      {/* File tree */}
      <div className="tc-file-tree">
        {session.uploadedFiles.length > 0 && (
          <>
            <div className="tc-file-section-title">📤 Uploads</div>
            {session.uploadedFiles.map(f => (
              <div key={f.name} className="tc-file-item">
                <span className="tc-file-icon">📄</span>
                <span className="tc-file-name">{f.name}</span>
                <span className="tc-file-size">{(f.size / 1024).toFixed(1)}kb</span>
              </div>
            ))}
          </>
        )}
        {session.vfsFiles.length > 0 && (
          <>
            <div className="tc-file-section-title">📁 Workspace</div>
            {session.vfsFiles.map(f => (
              <div
                key={f.path}
                className={`tc-file-item ${selectedFile === f.path ? "selected" : ""}`}
                onClick={() => setSelectedFile(f.path === selectedFile ? null : f.path)}
              >
                <span className="tc-file-icon">
                  {f.path.endsWith(".py") ? "🐍" : f.path.endsWith(".md") ? "📝" : f.path.endsWith(".csv") ? "📊" : "📄"}
                </span>
                <span className="tc-file-name">{f.path}</span>
              </div>
            ))}
          </>
        )}
      </div>

      {/* File preview */}
      {selected && (
        <div className="tc-file-preview">
          <div className="tc-file-preview-header">
            <span>{selected.path}</span>
          </div>
          <pre className="tc-file-preview-content">{selected.preview}</pre>
        </div>
      )}
    </div>
  );
}


// ── Progress Tab ──
function ProgressTab({ session }: { session: SessionState }) {
  const statusInfo = STATUS_LABELS[session.sandboxStatus] || STATUS_LABELS.idle;

  return (
    <div className="tc-progress">
      {/* Sandbox lifecycle */}
      <div className="tc-progress-section">
        <div className="tc-progress-title">Sandbox Status</div>
        <div className="tc-lifecycle">
          {(["creating", "ready", "running", "completed"] as SandboxStatus[]).map((step, i) => {
            const stepOrder = ["creating", "ready", "running", "completed"];
            const currentIdx = stepOrder.indexOf(session.sandboxStatus);
            const stepIdx = stepOrder.indexOf(step);
            const isDone = stepIdx < currentIdx;
            const isCurrent = step === session.sandboxStatus;
            const labels: Record<string, string> = {
              creating: "Starting",
              ready: "Ready",
              running: "Executing",
              completed: "Done",
            };
            return (
              <div key={step} className="tc-lifecycle-step">
                <div className={`tc-lifecycle-dot ${isDone ? "done" : isCurrent ? "current" : ""}`}>
                  {isDone ? "✓" : isCurrent ? (
                    <span style={{ animation: "pulse-dot 1.4s infinite" }}>●</span>
                  ) : "○"}
                </div>
                <span className="tc-lifecycle-label" style={{
                  color: isDone ? "var(--accent-green)" : isCurrent ? statusInfo.color : "var(--text-muted)",
                  fontWeight: isCurrent ? 600 : 400,
                }}>
                  {labels[step]}
                </span>
                {i < 3 && <div className={`tc-lifecycle-line ${isDone ? "done" : ""}`} />}
              </div>
            );
          })}
        </div>
      </div>

      {/* Todo list */}
      {session.todos.length > 0 && (
        <div className="tc-progress-section">
          <div className="tc-progress-title">Task Progress</div>
          {session.todos.map(todo => (
            <div key={todo.id} className="tc-todo-item">
              <span className={`tc-todo-check ${todo.status}`}>
                {todo.status === "completed" ? "✓" :
                 todo.status === "in_progress" ? "●" :
                 todo.status === "failed" ? "✗" : "○"}
              </span>
              <span className="tc-todo-text">{todo.title}</span>
              {todo.agent && (
                <span className="tc-todo-agent">{todo.agent}</span>
              )}
            </div>
          ))}
        </div>
      )}

      {/* Stats */}
      <div className="tc-progress-section">
        <div className="tc-progress-title">Workspace Stats</div>
        <div className="tc-stats-grid">
          <div className="tc-stat">
            <span className="tc-stat-value">{session.terminalLogs.length}</span>
            <span className="tc-stat-label">Commands</span>
          </div>
          <div className="tc-stat">
            <span className="tc-stat-value">{session.vfsFiles.length}</span>
            <span className="tc-stat-label">Files</span>
          </div>
          <div className="tc-stat">
            <span className="tc-stat-value">{session.messages.filter(m => m.role === "agent").length}</span>
            <span className="tc-stat-label">Agent msgs</span>
          </div>
          <div className="tc-stat">
            <span className="tc-stat-value">{session.todos.filter(t => t.status === "completed").length}/{session.todos.length}</span>
            <span className="tc-stat-label">Todos done</span>
          </div>
        </div>
      </div>
    </div>
  );
}
