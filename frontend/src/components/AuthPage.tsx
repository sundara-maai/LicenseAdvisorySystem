import { useState } from "react";
import type { AuthState } from "../hooks/useAuth";

interface Props {
  auth: AuthState;
}

export function AuthPage({ auth }: Props) {
  const [mode, setMode] = useState<"login" | "signup">("login");
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [localError, setLocalError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLocalError(null);
    setLoading(true);

    try {
      if (mode === "signup") {
        if (!username.trim()) { setLocalError("Username is required"); setLoading(false); return; }
        await auth.signup(username.trim(), email.trim(), password);
      } else {
        await auth.login(email.trim(), password);
      }
    } catch (err: any) {
      setLocalError(err.message || "Something went wrong");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{
      minHeight: "100vh",
      background: "var(--bg-primary)",
      display: "flex",
      alignItems: "center",
      justifyContent: "center",
      fontFamily: "'Inter', -apple-system, sans-serif",
    }}>
      <div style={{
        width: "100%",
        maxWidth: 420,
        padding: "0 24px",
      }}>
        {/* Brand */}
        <div style={{ textAlign: "center", marginBottom: 40 }}>
          <div style={{
            display: "inline-flex",
            alignItems: "center",
            gap: 10,
            marginBottom: 12,
          }}>
            <span style={{ fontSize: 28 }}>⚖️</span>
            <span style={{ fontSize: 24, fontWeight: 700, color: "var(--text-primary)" }}>
              LCS 1.6
            </span>
          </div>
          <p style={{
            color: "var(--text-secondary)",
            fontSize: 15,
            lineHeight: 1.5,
          }}>
            Licensing Compliance System
          </p>
        </div>

        {/* Card */}
        <div style={{
          background: "var(--bg-card)",
          border: "1px solid var(--border)",
          borderRadius: 16,
          padding: "32px 28px",
          boxShadow: "0 4px 24px rgba(0,0,0,0.06)",
        }}>
          {/* Mode tabs */}
          <div style={{
            display: "flex",
            gap: 0,
            marginBottom: 28,
            background: "var(--bg-hover)",
            borderRadius: 10,
            padding: 3,
          }}>
            <button
              onClick={() => { setMode("login"); setLocalError(null); }}
              style={{
                flex: 1,
                padding: "10px 0",
                border: "none",
                borderRadius: 8,
                background: mode === "login" ? "var(--bg-card)" : "transparent",
                color: mode === "login" ? "var(--text-primary)" : "var(--text-muted)",
                fontWeight: mode === "login" ? 600 : 400,
                fontSize: 14,
                cursor: "pointer",
                transition: "all 0.2s",
                boxShadow: mode === "login" ? "0 1px 3px rgba(0,0,0,0.08)" : "none",
              }}
            >
              Log in
            </button>
            <button
              onClick={() => { setMode("signup"); setLocalError(null); }}
              style={{
                flex: 1,
                padding: "10px 0",
                border: "none",
                borderRadius: 8,
                background: mode === "signup" ? "var(--bg-card)" : "transparent",
                color: mode === "signup" ? "var(--text-primary)" : "var(--text-muted)",
                fontWeight: mode === "signup" ? 600 : 400,
                fontSize: 14,
                cursor: "pointer",
                transition: "all 0.2s",
                boxShadow: mode === "signup" ? "0 1px 3px rgba(0,0,0,0.08)" : "none",
              }}
            >
              Sign up
            </button>
          </div>

          {/* Form */}
          <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", gap: 16 }}>
            {mode === "signup" && (
              <div>
                <label style={{
                  display: "block",
                  fontSize: 13,
                  fontWeight: 500,
                  color: "var(--text-secondary)",
                  marginBottom: 6,
                }}>
                  Username
                </label>
                <input
                  type="text"
                  value={username}
                  onChange={e => setUsername(e.target.value)}
                  placeholder="Choose a username"
                  autoComplete="username"
                  required
                  style={{
                    width: "100%",
                    padding: "10px 14px",
                    border: "1px solid var(--border)",
                    borderRadius: 10,
                    fontSize: 14,
                    color: "var(--text-primary)",
                    background: "var(--bg-primary)",
                    outline: "none",
                    transition: "border-color 0.2s",
                    boxSizing: "border-box",
                  }}
                  onFocus={e => e.target.style.borderColor = "#aaa"}
                  onBlur={e => e.target.style.borderColor = "var(--border)"}
                />
              </div>
            )}

            <div>
              <label style={{
                display: "block",
                fontSize: 13,
                fontWeight: 500,
                color: "var(--text-secondary)",
                marginBottom: 6,
              }}>
                Email
              </label>
              <input
                type="email"
                value={email}
                onChange={e => setEmail(e.target.value)}
                placeholder="you@company.com"
                autoComplete="email"
                required
                style={{
                  width: "100%",
                  padding: "10px 14px",
                  border: "1px solid var(--border)",
                  borderRadius: 10,
                  fontSize: 14,
                  color: "var(--text-primary)",
                  background: "var(--bg-primary)",
                  outline: "none",
                  transition: "border-color 0.2s",
                  boxSizing: "border-box",
                }}
                onFocus={e => e.target.style.borderColor = "#aaa"}
                onBlur={e => e.target.style.borderColor = "var(--border)"}
              />
            </div>

            <div>
              <label style={{
                display: "block",
                fontSize: 13,
                fontWeight: 500,
                color: "var(--text-secondary)",
                marginBottom: 6,
              }}>
                Password
              </label>
              <input
                type="password"
                value={password}
                onChange={e => setPassword(e.target.value)}
                placeholder="••••••••"
                autoComplete={mode === "signup" ? "new-password" : "current-password"}
                required
                minLength={6}
                style={{
                  width: "100%",
                  padding: "10px 14px",
                  border: "1px solid var(--border)",
                  borderRadius: 10,
                  fontSize: 14,
                  color: "var(--text-primary)",
                  background: "var(--bg-primary)",
                  outline: "none",
                  transition: "border-color 0.2s",
                  boxSizing: "border-box",
                }}
                onFocus={e => e.target.style.borderColor = "#aaa"}
                onBlur={e => e.target.style.borderColor = "var(--border)"}
              />
            </div>

            {/* Error */}
            {(localError || auth.error) && (
              <div style={{
                background: "rgba(239, 68, 68, 0.08)",
                border: "1px solid rgba(239, 68, 68, 0.2)",
                borderRadius: 8,
                padding: "10px 14px",
                fontSize: 13,
                color: "var(--accent-red)",
              }}>
                {localError || auth.error}
              </div>
            )}

            {/* Submit */}
            <button
              type="submit"
              disabled={loading}
              style={{
                width: "100%",
                padding: "12px 0",
                border: "none",
                borderRadius: 10,
                background: "var(--accent-primary)",
                color: "#fff",
                fontSize: 15,
                fontWeight: 600,
                cursor: loading ? "not-allowed" : "pointer",
                opacity: loading ? 0.7 : 1,
                transition: "opacity 0.2s, transform 0.15s",
                marginTop: 4,
              }}
              onMouseDown={e => { if (!loading) e.currentTarget.style.transform = "scale(0.98)"; }}
              onMouseUp={e => e.currentTarget.style.transform = "scale(1)"}
            >
              {loading ? "Please wait..." : mode === "login" ? "Log in" : "Create account"}
            </button>
          </form>
        </div>

        {/* Footer */}
        <p style={{
          textAlign: "center",
          marginTop: 20,
          fontSize: 12,
          color: "var(--text-muted)",
        }}>
          {mode === "login" ? (
            <>Don't have an account? <span onClick={() => setMode("signup")} style={{ color: "var(--accent-blue)", cursor: "pointer" }}>Sign up</span></>
          ) : (
            <>Already have an account? <span onClick={() => setMode("login")} style={{ color: "var(--accent-blue)", cursor: "pointer" }}>Log in</span></>
          )}
        </p>
      </div>
    </div>
  );
}
