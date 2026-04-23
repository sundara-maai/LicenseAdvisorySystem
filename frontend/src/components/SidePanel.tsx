import type { SessionState, TodoItem } from "../hooks/useSession";

const STATUS_ICON: Record<TodoItem["status"], string> = {
  pending: "○",
  in_progress: "◉",
  completed: "✓",
  failed: "✗",
};
const STATUS_COLOR: Record<TodoItem["status"], string> = {
  pending: "var(--text-muted)",
  in_progress: "var(--accent-blue)",
  completed: "var(--accent-green)",
  failed: "var(--accent-red)",
};

interface Props {
  session: SessionState;
  activeTab: "todos" | "files" | "report";
  onTabChange: (tab: "todos" | "files" | "report") => void;
}

export function SidePanel({ session, activeTab, onTabChange }: Props) {
  const totalFiles = session.uploadedFiles.length + (session.vfsFiles?.length ?? 0);
  const tabs: Array<{ key: "todos" | "files" | "report"; label: string; badge?: number }> = [
    { key: "todos", label: "TODO", badge: session.todos.length || undefined },
    { key: "files", label: "Files", badge: totalFiles || undefined },
    { key: "report", label: "Report", badge: session.report ? 1 : undefined },
  ];

  return (
    <div style={{
      width: 360, borderLeft: "1px solid var(--border)", background: "var(--bg-secondary)",
      display: "flex", flexDirection: "column", flexShrink: 0
    }}>
      {/* Tab bar */}
      <div style={{
        display: "flex", borderBottom: "1px solid var(--border)", background: "var(--bg-secondary)"
      }}>
        {tabs.map(tab => (
          <button key={tab.key} onClick={() => onTabChange(tab.key)} style={{
            flex: 1, padding: "12px 8px", background: "none", border: "none",
            borderBottom: activeTab === tab.key ? "2px solid var(--accent-blue)" : "2px solid transparent",
            color: activeTab === tab.key ? "var(--text-primary)" : "var(--text-secondary)",
            cursor: "pointer", fontSize: 13, fontWeight: activeTab === tab.key ? 600 : 400,
            display: "flex", alignItems: "center", justifyContent: "center", gap: 6
          }}>
            {tab.label}
            {tab.badge !== undefined && (
              <span style={{
                background: tab.key === "report" && session.report ? "var(--accent-green)" : "var(--bg-card)",
                border: "1px solid var(--border)", borderRadius: 10, padding: "0 6px", fontSize: 11,
                color: tab.key === "report" && session.report ? "#fff" : "var(--text-muted)"
              }}>{tab.badge}</span>
            )}
          </button>
        ))}
      </div>

      {/* Tab content */}
      <div style={{ flex: 1, overflowY: "auto", padding: 16 }}>
        {activeTab === "todos" && <TodoTab todos={session.todos} isRunning={session.isRunning} />}
        {activeTab === "files" && <FilesTab session={session} />}
        {activeTab === "report" && <ReportTab report={session.report} />}
      </div>
    </div>
  );
}

function TodoTab({ todos, isRunning }: { todos: TodoItem[]; isRunning: boolean }) {
  if (todos.length === 0) {
    return (
      <div style={{ textAlign: "center", padding: "40px 20px", color: "var(--text-muted)" }}>
        <div style={{ fontSize: 32, marginBottom: 12 }}>📋</div>
        <p style={{ fontSize: 13 }}>
          {isRunning ? "Generating task plan..." : "Task plan will appear here once you send a goal."}
        </p>
        {isRunning && (
          <div style={{ marginTop: 16, display: "flex", justifyContent: "center", gap: 4 }}>
            {[0,1,2].map(i => (
              <div key={i} style={{
                width: 6, height: 6, borderRadius: "50%", background: "var(--accent-blue)",
                animation: `pulse-dot 1.4s ease-in-out ${i*0.2}s infinite`
              }} />
            ))}
          </div>
        )}
      </div>
    );
  }

  const completed = todos.filter(t => t.status === "completed").length;
  const inProgress = todos.filter(t => t.status === "in_progress").length;
  const total = todos.length;
  const pct = total > 0 ? Math.round((completed / total) * 100) : 0;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
      {/* Progress summary card */}
      <div style={{
        background: "var(--bg-card)", border: "1px solid var(--border)",
        borderRadius: 8, padding: "10px 12px", marginBottom: 4
      }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 6 }}>
          <span style={{ fontSize: 12, color: "var(--text-secondary)", fontWeight: 500 }}>
            {isRunning ? "In progress" : completed === total ? "All done ✓" : "Paused"}
          </span>
          <span style={{ fontSize: 12, color: "var(--text-muted)" }}>
            {completed}/{total} · {pct}%
          </span>
        </div>
        <div style={{ height: 4, background: "var(--bg-hover)", borderRadius: 2, overflow: "hidden" }}>
          <div style={{
            height: "100%", borderRadius: 2, width: `${pct}%`,
            background: completed === total ? "var(--accent-green)" : "var(--accent-blue)",
            transition: "width 0.5s ease"
          }} />
        </div>
        {inProgress > 0 && (
          <div style={{ fontSize: 11, color: "var(--accent-blue)", marginTop: 4 }}>
            {inProgress} task{inProgress > 1 ? "s" : ""} in progress
          </div>
        )}
      </div>

      {/* Todo items */}
      {todos.map(todo => (
        <div key={todo.id} className="animate-slide-in" style={{
          background: "var(--bg-card)", border: "1px solid var(--border)",
          borderRadius: 8, padding: "10px 12px",
          borderLeft: `3px solid ${STATUS_COLOR[todo.status]}`
        }}>
          <div style={{ display: "flex", alignItems: "flex-start", gap: 8 }}>
            <span style={{
              fontSize: 14, color: STATUS_COLOR[todo.status], flexShrink: 0, marginTop: 1,
              animation: todo.status === "in_progress" ? "pulse-dot 1.4s ease-in-out infinite" : "none"
            }}>
              {STATUS_ICON[todo.status]}
            </span>
            <div style={{ flex: 1, minWidth: 0 }}>
              <div style={{
                fontSize: 13, color: todo.status === "completed" ? "var(--text-secondary)" : "var(--text-primary)",
                textDecoration: todo.status === "completed" ? "line-through" : "none",
                lineHeight: 1.4
              }}>
                {todo.title}
              </div>
              {todo.agent && (
                <div style={{ fontSize: 11, color: "var(--text-muted)", marginTop: 3 }}>
                  → {todo.agent} agent
                </div>
              )}
            </div>
          </div>
        </div>
      ))}
    </div>
  );
}

function FilesTab({ session }: { session: SessionState }) {
  const hasUploaded = session.uploadedFiles.length > 0;
  const hasVfs = (session.vfsFiles?.length ?? 0) > 0;

  if (!hasUploaded && !hasVfs) {
    return (
      <div style={{ textAlign: "center", padding: "40px 20px", color: "var(--text-muted)" }}>
        <div style={{ fontSize: 32, marginBottom: 12 }}>📁</div>
        <p style={{ fontSize: 13 }}>No files uploaded yet.</p>
        <p style={{ fontSize: 12, marginTop: 8, lineHeight: 1.6 }}>
          Upload PDF license contracts and CSV data using the 📎 button.
        </p>
      </div>
    );
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
      {hasUploaded && (
        <div>
          <div style={{ fontSize: 11, color: "var(--text-muted)", marginBottom: 8, fontWeight: 600, textTransform: "uppercase", letterSpacing: 0.5 }}>
            Uploaded ({session.uploadedFiles.length})
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
            {session.uploadedFiles.map((f, i) => (
              <div key={i} style={{
                background: "var(--bg-card)", border: "1px solid var(--border)",
                borderRadius: 8, padding: "10px 12px",
                display: "flex", alignItems: "center", gap: 10
              }}>
                <span style={{ fontSize: 20 }}>{f.name.endsWith(".pdf") ? "📄" : "📊"}</span>
                <div>
                  <div style={{ fontSize: 13, fontWeight: 500 }}>{f.name}</div>
                  <div style={{ fontSize: 11, color: "var(--text-muted)" }}>
                    {(f.size / 1024).toFixed(1)} KB · {f.type || "unknown"}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
      {hasVfs && (
        <div>
          <div style={{ fontSize: 11, color: "var(--text-muted)", marginBottom: 8, fontWeight: 600, textTransform: "uppercase", letterSpacing: 0.5 }}>
            Agent VFS ({session.vfsFiles!.length})
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
            {session.vfsFiles!.map((f, i) => (
              <div key={i} className="animate-slide-in" style={{
                background: "var(--bg-card)", border: "1px solid var(--border)",
                borderRadius: 8, padding: "10px 12px"
              }}>
                <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: f.preview ? 6 : 0 }}>
                  <span style={{ fontSize: 14 }}>
                    {f.path.endsWith(".md") ? "📝" : f.path.endsWith(".csv") ? "📊" : "📄"}
                  </span>
                  <span style={{ fontSize: 12, fontWeight: 500, color: "var(--accent-blue)", fontFamily: "monospace" }}>
                    {f.path}
                  </span>
                </div>
                {f.preview && (
                  <pre style={{
                    fontSize: 11, color: "var(--text-muted)", lineHeight: 1.5,
                    whiteSpace: "pre-wrap", overflow: "hidden", maxHeight: 60,
                    fontFamily: "monospace", marginTop: 4
                  }}>
                    {f.preview.slice(0, 150)}{f.preview.length > 150 ? "…" : ""}
                  </pre>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

function renderMarkdown(text: string): string {
  return text
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/^### (.+)$/gm, "<h3>$1</h3>")
    .replace(/^## (.+)$/gm, "<h2>$1</h2>")
    .replace(/^# (.+)$/gm, "<h1>$1</h1>")
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
    .replace(/`([^`]+)`/g, "<code>$1</code>")
    .replace(/^---+$/gm, "<hr />")
    .replace(/^- (.+)$/gm, "<li>$1</li>");
}

function ReportTab({ report }: { report: string | null }) {
  if (!report) {
    return (
      <div style={{ textAlign: "center", padding: "40px 20px", color: "var(--text-muted)" }}>
        <div style={{ fontSize: 32, marginBottom: 12 }}>📊</div>
        <p style={{ fontSize: 13 }}>The compliance report will appear here after analysis completes.</p>
      </div>
    );
  }

  const handleDownload = () => {
    const blob = new Blob([report], { type: "text/plain" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `licensing_report_${new Date().toISOString().slice(0, 10)}.md`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleCopy = () => {
    navigator.clipboard.writeText(report).catch(() => {});
  };

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
        <span style={{ fontSize: 13, fontWeight: 600 }}>Compliance Report</span>
        <div style={{ display: "flex", gap: 6 }}>
          <button onClick={handleCopy} style={{
            background: "var(--bg-card)", border: "1px solid var(--border)",
            borderRadius: 6, padding: "4px 10px", cursor: "pointer",
            color: "var(--text-secondary)", fontSize: 12
          }}>⎘ Copy</button>
          <button onClick={handleDownload} style={{
            background: "var(--bg-card)", border: "1px solid var(--border)",
            borderRadius: 6, padding: "4px 10px", cursor: "pointer",
            color: "var(--text-secondary)", fontSize: 12
          }}>⬇ Download .md</button>
        </div>
      </div>
      <div
        className="report-content"
        style={{
          background: "var(--bg-card)", border: "1px solid var(--border)",
          borderRadius: 8, padding: 14, fontSize: 12.5, lineHeight: 1.7,
          color: "var(--text-primary)"
        }}
        dangerouslySetInnerHTML={{ __html: renderMarkdown(report) }}
      />
    </div>
  );
}
