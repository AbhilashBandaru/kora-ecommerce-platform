import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api, ensureCsrfCookie } from "@/api/client";
import type { User } from "@/types";

export type LoginResult =
  | { mfaRequired: true; mfaToken: string; detail: string }
  | { mfaRequired: false; user: User };

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  isAuthenticated: boolean;
  isAdmin: boolean;
  login: (email: string, password: string) => Promise<LoginResult>;
  verifyMfaChallenge: (mfaToken: string, code: string) => Promise<User>;
  register: (payload: {
    email: string;
    first_name: string;
    last_name?: string;
    phone?: string;
    password: string;
    password_confirm: string;
  }) => Promise<User>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  const refreshUser = useCallback(async () => {
    try {
      const res = await api.get<User>("/auth/me/");
      setUser(res.data);
    } catch {
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    ensureCsrfCookie().finally(() => {
      refreshUser();
    });
  }, [refreshUser]);

  const login = async (email: string, password: string): Promise<LoginResult> => {
    await ensureCsrfCookie();
    const res = await api.post("/auth/login/", { email, password });
    if (res.data.mfa_required) {
      return {
        mfaRequired: true,
        mfaToken: res.data.mfa_token,
        detail: res.data.detail,
      };
    }
    setUser(res.data.user);
    return { mfaRequired: false, user: res.data.user as User };
  };

  const verifyMfaChallenge = async (mfaToken: string, code: string): Promise<User> => {
    const res = await api.post("/auth/mfa/challenge/", { mfa_token: mfaToken, code });
    setUser(res.data.user);
    return res.data.user as User;
  };

  const register = async (payload: {
    email: string;
    first_name: string;
    last_name?: string;
    phone?: string;
    password: string;
    password_confirm: string;
  }) => {
    await ensureCsrfCookie();
    const res = await api.post("/auth/register/", payload);
    setUser(res.data.user);
    return res.data.user as User;
  };

  const logout = async () => {
    try {
      await api.post("/auth/logout/");
    } catch {
      // ignore network errors during logout
    }
    setUser(null);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        isAuthenticated: !!user,
        isAdmin: !!user?.is_admin_role,
        login,
        verifyMfaChallenge,
        register,
        logout,
        refreshUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
