import { useState, useEffect, useRef, useCallback } from "react";
import axios from "axios";
import { io, Socket } from "socket.io-client";

export type TodoItem = {
  id: string;
  title: string;
  status: "pending" | "in_progress" | "completed" | "failed";
  agent?: string;
};

export type Message = {
  id: string;
  role: "user" | "agent" | "system" | "error";
  content: string;
  agent?: string;
  timestamp: number;
};

export type UploadedFile = { name: string; type: string; size: number };

export type VfsFile = { path: string; preview: string; timestamp: number };

export type TerminalEntry = {
  id: string;
  command: string;
  output: string;
  exitCode?: number;
  agent?: string;
  timestamp: number;
};

export type SandboxStatus =
  | "idle"
  | "creating"
  | "ready"
  | "running"
  | "waiting_for_approval"
  | "completed"
  | "failed";

export type SessionState = {
  sessionId: string | null;
  userGoal: string | null;
  messages: Message[];
  todos: TodoItem[];
  uploadedFiles: UploadedFile[];
  vfsFiles: VfsFile[];
  report: string | null;
  isRunning: boolean;
  error: string | null;
  // Sandbox state
  sandboxStatus: SandboxStatus;
  terminalLogs: TerminalEntry[];
  browserUrl: string | null;
  browserScreenshot: string | null;
  currentAgent: string | null;
  // actions
  sendGoal: (goal: string, files: File[]) => Promise<void>;
  reset: () => void;
};

let msgCounter = 0;
const uid = () => `m${++msgCounter}-${Date.now()}`;
let termCounter = 0;
const termId = () => `t${++termCounter}-${Date.now()}`;

/**
 * Connect a socket, join the session room, and wait for the "joined" confirmation
 * BEFORE returning. This ensures no events are missed due to a race condition.
 */
function connectAndJoin(sessionId: string): Promise<Socket> {
  return new Promise((resolve, reject) => {
    const socket = io("/", { path: "/socket.io", transports: ["websocket", "polling"] });

    const timeout = setTimeout(() => {
      socket.disconnect();
      reject(new Error("Socket join timed out after 10s"));
    }, 10_000);

    socket.on("connect", () => {
      socket.emit("join_session", { session_id: sessionId });
    });

    socket.on("joined", () => {
      clearTimeout(timeout);
      resolve(socket);
    });

    socket.on("connect_error", (err) => {
      clearTimeout(timeout);
      reject(err);
    });
  });
}

export function useSession(): SessionState {
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [todos, setTodos] = useState<TodoItem[]>([]);
  const [uploadedFiles, setUploadedFiles] = useState<UploadedFile[]>([]);
  const [vfsFiles, setVfsFiles] = useState<VfsFile[]>([]);
  const [report, setReport] = useState<string | null>(null);
  const [isRunning, setIsRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [userGoal, setUserGoal] = useState<string | null>(null);
  // Sandbox state
  const [sandboxStatus, setSandboxStatus] = useState<SandboxStatus>("idle");
  const [terminalLogs, setTerminalLogs] = useState<TerminalEntry[]>([]);
  const [browserUrl, setBrowserUrl] = useState<string | null>(null);
  const [browserScreenshot, setBrowserScreenshot] = useState<string | null>(null);
  const [currentAgent, setCurrentAgent] = useState<string | null>(null);
  const socketRef = useRef<Socket | null>(null);

  const addMessage = useCallback((msg: Omit<Message, "id" | "timestamp">) => {
    setMessages(prev => [...prev, { ...msg, id: uid(), timestamp: Date.now() }]);
  }, []);

  const addTerminalEntry = useCallback((entry: Omit<TerminalEntry, "id" | "timestamp">) => {
    setTerminalLogs(prev => [...prev, { ...entry, id: termId(), timestamp: Date.now() }]);
  }, []);

  // Attach all socket event listeners to a connected socket
  const attachListeners = useCallback((socket: Socket, sid: string) => {
    socket.on("todo_update", (data: { todos: any[] }) => {
      setTodos(data.todos.map((t, i) => ({
        id: t.id || String(i),
        title: t.content || t.title || "Untitled",
        status: t.status,
        agent: t.agent
      })));
    });

    socket.on("agent_message", (data: { agent?: string; role?: string; content?: string; message?: string }) => {
      const content = data.content || data.message || "";
      const agent = data.agent;
      if (content) {
        addMessage({ role: "agent", content, agent });
        if (agent) setCurrentAgent(agent);
      }
    });

    socket.on("file_write", (data: { path?: string; filename?: string; preview?: string }) => {
      const path = data.path || data.filename || "unknown";
      const preview = data.preview || "";
      setVfsFiles(prev => {
        const existing = prev.findIndex(f => f.path === path);
        const entry: VfsFile = { path, preview, timestamp: Date.now() };
        if (existing >= 0) {
          const updated = [...prev];
          updated[existing] = entry;
          return updated;
        }
        return [...prev, entry];
      });
      addMessage({ role: "system", content: `📁 Wrote: ${path}` });
    });

    // Sandbox lifecycle events
    socket.on("sandbox_status", (data: { status: SandboxStatus; agent?: string }) => {
      setSandboxStatus(data.status);
      if (data.agent) setCurrentAgent(data.agent);
    });

    // Terminal command events
    socket.on("sandbox_command", (data: { command: string; output: string; exit_code?: number; agent?: string }) => {
      addTerminalEntry({
        command: data.command,
        output: data.output,
        exitCode: data.exit_code,
        agent: data.agent,
      });
      setSandboxStatus("running");
    });

    // Browser events
    socket.on("sandbox_browser", (data: { url?: string; screenshot?: string; action?: string }) => {
      if (data.url) setBrowserUrl(data.url);
      if (data.screenshot) setBrowserScreenshot(data.screenshot);
    });

    socket.on("done", async (data: { session_id?: string; report?: string }) => {
      setSandboxStatus("completed");
      setCurrentAgent(null);
      if (data.report) {
        setReport(data.report);
        setIsRunning(false);
        addMessage({ role: "system", content: "✅ Analysis complete — see the Report tab." });
        return;
      }
      // Fallback: fetch report from REST endpoint
      try {
        const fetchSid = data.session_id || sid;
        if (fetchSid) {
          const res = await axios.get(`/api/sessions/${fetchSid}/report`);
          if (res.data.report) setReport(res.data.report);
        }
      } catch { /* not critical */ }
      setIsRunning(false);
      addMessage({ role: "system", content: "✅ Analysis complete — see the Report tab." });
    });

    socket.on("error", (data: { message: string }) => {
      setError(data.message);
      setIsRunning(false);
      setSandboxStatus("failed");
      addMessage({ role: "error", content: `❌ Error: ${data.message}` });
    });
  }, [addMessage, addTerminalEntry]);

  // Cleanup socket when sessionId is cleared (reset)
  useEffect(() => {
    if (!sessionId && socketRef.current) {
      socketRef.current.disconnect();
      socketRef.current = null;
    }
  }, [sessionId]);

  const sendGoal = useCallback(async (goal: string, files: File[]) => {
    setError(null);
    setReport(null);
    setTodos([]);
    setVfsFiles([]);
    setTerminalLogs([]);
    setBrowserUrl(null);
    setBrowserScreenshot(null);
    setCurrentAgent(null);
    setIsRunning(true);
    setUserGoal(goal);
    setSandboxStatus("creating");
    addMessage({ role: "user", content: goal });
    addMessage({ role: "system", content: "🤖 Creating session and starting task computer..." });

    try {
      // 1. Create session
      const { data } = await axios.post("/api/sessions", { goal });
      const sid: string = data.session_id;

      // 2. Upload files if any
      if (files.length > 0) {
        const form = new FormData();
        files.forEach(f => form.append("files", f));
        await axios.post(`/api/sessions/${sid}/files`, form);
        setUploadedFiles(files.map(f => ({ name: f.name, type: f.type, size: f.size })));
        addMessage({ role: "system", content: `📎 Uploaded ${files.length} file(s): ${files.map(f => f.name).join(", ")}` });
      } else {
        setUploadedFiles([]);
      }

      // 3. Connect socket AND wait for "joined" confirmation
      setSandboxStatus("ready");
      addMessage({ role: "system", content: "🔌 Connecting to real-time event stream..." });
      const socket = await connectAndJoin(sid);
      socketRef.current = socket;
      attachListeners(socket, sid);
      setSessionId(sid);

      // 4. Start the agent run
      setSandboxStatus("running");
      addMessage({ role: "system", content: "📋 Generating TODO list and dispatching agents..." });
      await axios.post(`/api/sessions/${sid}/run`);

    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Unknown error";
      setError(msg);
      setIsRunning(false);
      setSandboxStatus("failed");
      addMessage({ role: "error", content: `❌ Failed to start: ${msg}` });
    }
  }, [addMessage, attachListeners]);

  const reset = useCallback(() => {
    setSessionId(null);
    setUserGoal(null);
    setMessages([]);
    setTodos([]);
    setUploadedFiles([]);
    setVfsFiles([]);
    setReport(null);
    setIsRunning(false);
    setError(null);
    setSandboxStatus("idle");
    setTerminalLogs([]);
    setBrowserUrl(null);
    setBrowserScreenshot(null);
    setCurrentAgent(null);
  }, []);

  return {
    sessionId, userGoal, messages, todos, uploadedFiles, vfsFiles, report,
    isRunning, error, sandboxStatus, terminalLogs, browserUrl, browserScreenshot,
    currentAgent, sendGoal, reset,
  };
}
