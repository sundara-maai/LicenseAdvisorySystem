import { useState, useEffect } from "react";
import axios from "axios";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import { ChatPanel } from "./components/ChatPanel";
import { TaskComputer } from "./components/TaskComputer";
import { AuthPage } from "./components/AuthPage";
import { UserDashboard } from "./components/UserDashboard";
import { useSession } from "./hooks/useSession";
import { useAuth } from "./hooks/useAuth";

type SavedTask = {
  session_id: string;
  user_goal: string;
  status: string;
  created_at: string;
};

export default function App() {
  const auth = useAuth();
  const session = useSession();
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [rightPanelOpen, setRightPanelOpen] = useState(true);
  const [savedTasks, setSavedTasks] = useState<SavedTask[]>([]);

  // Load persisted tasks when authenticated or when session changes
  useEffect(() => {
    if (!auth.isAuthenticated) return;
    axios.get("/api/tasks").then(res => {
      setSavedTasks(res.data.tasks || []);
    }).catch(() => {});
  }, [auth.isAuthenticated, session.isRunning]);

  // Auto-open right panel when a session starts
  useEffect(() => {
    if (session.sandboxStatus !== "idle") {
      setRightPanelOpen(true);
    }
  }, [session.sandboxStatus]);

  const statusDotColor = (status: string) => {
    switch (status) {
      case "completed": return "var(--accent-green)";
      case "running": return "var(--accent-amber)";
      case "failed": return "var(--accent-red)";
      default: return "var(--text-muted)";
    }
  };

  // ── Loading state ──
  if (auth.isLoading) {
    return (
      <div style={{
        height: "100vh", display: "flex", alignItems: "center", justifyContent: "center",
        background: "var(--bg-primary)", color: "var(--text-muted)", fontSize: 15,
      }}>
        <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
          <span style={{ fontSize: 20 }}>⚖️</span>
          Loading...
        </div>
      </div>
    );
  }

  // ── Auth gate ──
  if (!auth.isAuthenticated) {
    return <AuthPage auth={auth} />;
  }

// ── Main app (authenticated) — 3-column layout ──
  const AdminLayout = () => (
    <div className="app-layout">
      {/* ── Left Sidebar ── */}
      {sidebarOpen && (
        <div className="sidebar">
          <div className="sidebar-header">
            <div className="sidebar-brand">
              <span style={{ fontSize: 18 }}>⚖️</span>
              <span>LCS 1.6</span>
              <span style={{ fontSize: 10, color: "var(--text-muted)", marginLeft: -4 }}>▾</span>
            </div>
            <button
              onClick={() => setSidebarOpen(false)}
              style={{
                background: "none", border: "none", cursor: "pointer",
                color: "var(--text-muted)", fontSize: 16, padding: 4,
              }}
              title="Collapse sidebar"
            >
              ☰
            </button>
          </div>

          <div className="sidebar-nav">
            <button className="sidebar-new-task" onClick={session.reset}>
              <span style={{ fontSize: 14 }}>＋</span>
              New task
            </button>

            <button className="sidebar-nav-item active">
              <span style={{ fontSize: 14 }}>◎</span>
              Agent
            </button>
            <button className="sidebar-nav-item">
              <span style={{ fontSize: 14 }}>⌕</span>
              Search
            </button>
            <button className="sidebar-nav-item">
              <span style={{ fontSize: 14 }}>📚</span>
              Library
            </button>
          </div>

          <div className="sidebar-section-title">
            Projects
            <span style={{ cursor: "pointer", fontSize: 14 }}>＋</span>
          </div>
          <button className="sidebar-nav-item" style={{ paddingLeft: 20 }}>
            <span style={{ fontSize: 13 }}>📁</span>
            New project
          </button>

          <div className="sidebar-section-title">
            All tasks
            <span style={{ cursor: "pointer", fontSize: 12 }}>⇕</span>
          </div>
          <div className="sidebar-task-list">
            {session.sessionId && (
              <button className="sidebar-task-item active">
                <span className="dot" style={{
                  background: session.isRunning ? "var(--accent-amber)" : "var(--accent-green)"
                }} />
                {session.userGoal
                  ? (session.userGoal.length > 28 ? session.userGoal.slice(0, 28) + "…" : session.userGoal)
                  : "Current Session"
                }
              </button>
            )}
            {savedTasks
              .filter(t => t.session_id !== session.sessionId)
              .map(task => (
              <button key={task.session_id} className="sidebar-task-item">
                <span className="dot" style={{ background: statusDotColor(task.status) }} />
                {task.user_goal
                  ? (task.user_goal.length > 28 ? task.user_goal.slice(0, 28) + "…" : task.user_goal)
                  : "Unnamed Task"
                }
              </button>
            ))}
          </div>

          <div className="sidebar-footer" style={{ justifyContent: "space-between" }}>
            <div style={{ display: "flex", alignItems: "center", gap: 8, overflow: "hidden" }}>
              <div style={{
                width: 24, height: 24, borderRadius: "50%", flexShrink: 0,
                background: "var(--accent-blue)", color: "#fff",
                display: "flex", alignItems: "center", justifyContent: "center",
                fontSize: 11, fontWeight: 600,
              }}>
                {auth.user?.username?.charAt(0).toUpperCase() || "U"}
              </div>
              <span style={{
                overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap",
                fontSize: 13, color: "var(--text-secondary)",
              }}>
                {auth.user?.username || "User"}
              </span>
            </div>
            <button
              onClick={auth.logout}
              title="Log out"
              style={{
                background: "none", border: "none", cursor: "pointer",
                color: "var(--text-muted)", fontSize: 13, padding: "2px 6px",
                borderRadius: 4, transition: "color 0.15s",
              }}
              onMouseEnter={e => e.currentTarget.style.color = "var(--accent-red)"}
              onMouseLeave={e => e.currentTarget.style.color = "var(--text-muted)"}
            >
              ↪ Log out
            </button>
          </div>
        </div>
      )}

      {/* ── Desktop Sandbox / Terminal (Center if active) ── */}
      {(session.browserScreenshot || session.terminalLogs.length > 0) ? (
        <div className="sandbox-column" style={{ flex: 1.5, display: "flex", flexDirection: "column", borderRight: "1px solid var(--border)", background: "var(--bg-primary)" }}>
          <div className="main-header" style={{ justifyContent: "space-between" }}>
            <div style={{ fontWeight: 600, display: "flex", alignItems: "center", gap: 8 }}>
              🖥️ Workspace Instance
              <span style={{ fontSize: 11, padding: "2px 6px", background: "var(--accent-blue)", borderRadius: 10, color: "white" }}>lcs-workbench:latest</span>
            </div>
            {session.browserUrl && <div style={{ fontSize: 12, color: "var(--text-muted)", fontFamily: "monospace" }}>{session.browserUrl}</div>}
          </div>
          
          <div style={{ flex: 1, overflow: "hidden", display: "flex", flexDirection: "column", padding: 16 }}>
            {/* Browser Viewer */}
            {session.browserScreenshot ? (
              <div style={{ flex: 2, background: "var(--bg-secondary)", borderRadius: 8, border: "1px solid var(--border)", overflow: "hidden", display: "flex", justifyContent: "center", alignItems: "center", position: "relative" }}>
                 <img src={session.browserScreenshot} style={{ maxWidth: "100%", maxHeight: "100%", objectFit: "contain" }} alt="Sandbox Display" />
                 {/* Recording indicator */}
                 {session.isRunning && (
                    <div style={{ position: "absolute", top: 12, right: 12, background: "rgba(0,0,0,0.6)", padding: "4px 8px", borderRadius: 4, display: "flex", alignItems: "center", gap: 6, fontSize: 11, color: "white" }}>
                      <span className="pulse-dot" style={{ width: 8, height: 8, background: "#ff4444", borderRadius: "50%" }}></span> REC
                    </div>
                 )}
              </div>
            ) : (
                <div style={{ flex: 2, display: "flex", justifyContent: "center", alignItems: "center", border: "1px dashed var(--border)", borderRadius: 8, color: "var(--text-muted)" }}>
                    Waiting for visual display...
                </div>
            )}

            {/* Terminal Drawer */}
            <div style={{ height: "30%", minHeight: 150, background: "#0d1117", borderRadius: 8, marginTop: 16, overflowY: "auto", border: "1px solid var(--border)", fontFamily: "monospace", padding: 12 }}>
              <div style={{ color: "var(--text-muted)", fontSize: 11, marginBottom: 8, borderBottom: "1px solid #30363d", paddingBottom: 4 }}>TERMINAL OUTPUT</div>
              {session.terminalLogs.map((log) => (
                <div key={log.id} style={{ marginBottom: 12 }}>
                  <div style={{ color: "#58a6ff" }}><span style={{ color: "#3fb950" }}>sandbox@lcs</span>:~$ {log.command}</div>
                  <pre style={{ margin: "4px 0 0 0", color: "#c9d1d9", fontSize: 12, whiteSpace: "pre-wrap" }}>
                    {log.output}
                  </pre>
                </div>
              ))}
              {session.isRunning && (
                <div style={{ color: "var(--text-muted)", fontSize: 12, marginTop: 8 }}>
                  <span className="typing-cursor">█</span>
                </div>
              )}
            </div>
          </div>
        </div>
      ) : null}

      {/* ── Center/Right: Chat ── */}
      <div className="main-content" style={{ flex: 1, minWidth: 400 }}>
        <div className="main-header">
          <div className="main-header-left">
            {!sidebarOpen && (
              <button
                onClick={() => setSidebarOpen(true)}
                style={{
                  background: "none", border: "none", cursor: "pointer",
                  color: "var(--text-secondary)", fontSize: 16, padding: 4, marginRight: 8,
                }}
                title="Open sidebar"
              >
                ☰
              </button>
            )}
            <span style={{ fontWeight: 600 }}>LCS 1.6</span>
            <span style={{ fontSize: 11, color: "var(--text-muted)", marginLeft: -2 }}>▾</span>
          </div>

          <div className="main-header-right">
            {session.isRunning && (
              <span style={{
                fontSize: 12, color: "var(--accent-amber)",
                display: "flex", alignItems: "center", gap: 6
              }}>
                <span style={{
                  width: 6, height: 6, borderRadius: "50%",
                  background: "var(--accent-amber)",
                  animation: "pulse-dot 1.4s ease-in-out infinite",
                  display: "inline-block"
                }} />
                Working
              </span>
            )}
            {!session.isRunning && session.report && (
              <span style={{ fontSize: 12, color: "var(--accent-green)" }}>✓ Complete</span>
            )}

            {/* Toggle right panel */}
            <button
              onClick={() => setRightPanelOpen(!rightPanelOpen)}
              style={{
                background: rightPanelOpen ? "var(--bg-hover)" : "none",
                border: "1px solid var(--border)",
                borderRadius: 6,
                cursor: "pointer",
                color: "var(--text-secondary)", fontSize: 12, padding: "4px 10px",
                transition: "all 0.15s",
              }}
              title={rightPanelOpen ? "Hide task computer" : "Show task computer"}
            >
              💻 {rightPanelOpen ? "Hide" : "Show"}
            </button>

            <div style={{
              width: 28, height: 28, borderRadius: "50%",
              background: "var(--accent-blue)", color: "#fff",
              display: "flex", alignItems: "center", justifyContent: "center",
              fontSize: 12, fontWeight: 600,
            }}>
              {auth.user?.username?.charAt(0).toUpperCase() || "U"}
            </div>
          </div>
        </div>

        <ChatPanel session={session} />
      </div>

      {/* ── Right: Task Computer ── */}
      {rightPanelOpen && (
        <TaskComputer session={session} />
      )}
    </div>
  );

  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<UserDashboard session={session} auth={auth} />} />
        <Route path="/admin" element={<AdminLayout />} />
      </Routes>
    </BrowserRouter>
  );
}
