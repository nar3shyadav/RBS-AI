import React, {
    createContext,
    useContext,
    useState,
    useEffect,
    useCallback,
    ReactNode,
} from "react";

interface JWTPayload {
    userId: string;
    email: string;
    role: string;
    exp: number;
}

interface AuthContextType {
    token: string | null;
    user: JWTPayload | null;
    isAuthenticated: boolean;
    login: (token: string) => void;
    logout: () => void;
}

const AuthContext = createContext<AuthContextType | null>(null);

function parseJWT(token: string): JWTPayload | null {
    try {
        const base64 = token.split(".")[1];
        const json = atob(base64.replace(/-/g, "+").replace(/_/g, "/"));
        return JSON.parse(json);
    } catch {
        return null;
    }
}

function isTokenExpired(payload: JWTPayload): boolean {
    return payload.exp * 1000 < Date.now();
}

const TOKEN_KEY = "rbsai_token";

export function AuthProvider({ children }: { children: ReactNode }) {
    const [token, setToken] = useState<string | null>(() => {
        // Load from sessionStorage on mount (not localStorage — stays per tab)
        return sessionStorage.getItem(TOKEN_KEY);
    });

    const user = token ? parseJWT(token) : null;
    const isAuthenticated = !!user && !isTokenExpired(user);

    // Auto-logout on expiry
    useEffect(() => {
        if (!user) return;
        const msUntilExpiry = user.exp * 1000 - Date.now();
        if (msUntilExpiry <= 0) {
            logout();
            return;
        }
        const timer = setTimeout(logout, msUntilExpiry);
        return () => clearTimeout(timer);
    }, [user?.exp]);

    const login = useCallback((newToken: string) => {
        setToken(newToken);
        sessionStorage.setItem(TOKEN_KEY, newToken);
    }, []);

    const logout = useCallback(() => {
        setToken(null);
        sessionStorage.removeItem(TOKEN_KEY);
    }, []);

    return (
        <AuthContext.Provider
            value={{ token, user, isAuthenticated, login, logout }}
        >
            {children}
        </AuthContext.Provider>
    );
}

export function useAuth(): AuthContextType {
    const ctx = useContext(AuthContext);
    if (!ctx) throw new Error("useAuth must be used within AuthProvider");
    return ctx;
}
