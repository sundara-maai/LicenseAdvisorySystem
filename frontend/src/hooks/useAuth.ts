import { useState, useEffect, useCallback } from "react";
import axios from "axios";

export type User = {
  user_id: string;
  username: string;
  email: string;
};

export type AuthState = {
  user: User | null;
  token: string | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  error: string | null;
  login: (email: string, password: string) => Promise<void>;
  signup: (username: string, email: string, password: string) => Promise<void>;
  logout: () => void;
};

const TOKEN_KEY = "lcs_auth_token";

export function useAuth(): AuthState {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(() => localStorage.getItem(TOKEN_KEY));
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Set axios default header whenever token changes
  useEffect(() => {
    if (token) {
      axios.defaults.headers.common["Authorization"] = `Bearer ${token}`;
      localStorage.setItem(TOKEN_KEY, token);
    } else {
      delete axios.defaults.headers.common["Authorization"];
      localStorage.removeItem(TOKEN_KEY);
    }
  }, [token]);

  // On mount, verify the stored token
  useEffect(() => {
    if (!token) {
      setIsLoading(false);
      return;
    }
    axios.get("/api/auth/me")
      .then(res => {
        setUser(res.data.user);
        setIsLoading(false);
      })
      .catch(() => {
        // Token expired or invalid
        setToken(null);
        setUser(null);
        setIsLoading(false);
      });
  }, []); // Only on mount

  const login = useCallback(async (email: string, password: string) => {
    setError(null);
    try {
      const res = await axios.post("/api/auth/login", { email, password });
      setToken(res.data.token);
      setUser(res.data.user);
    } catch (err: any) {
      const msg = err.response?.data?.detail || "Login failed";
      setError(msg);
      throw new Error(msg);
    }
  }, []);

  const signup = useCallback(async (username: string, email: string, password: string) => {
    setError(null);
    try {
      const res = await axios.post("/api/auth/signup", { username, email, password });
      setToken(res.data.token);
      setUser(res.data.user);
    } catch (err: any) {
      const msg = err.response?.data?.detail || "Signup failed";
      setError(msg);
      throw new Error(msg);
    }
  }, []);

  const logout = useCallback(() => {
    setToken(null);
    setUser(null);
    setError(null);
  }, []);

  return {
    user,
    token,
    isAuthenticated: !!user,
    isLoading,
    error,
    login,
    signup,
    logout,
  };
}
