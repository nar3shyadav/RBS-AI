import React, { useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export default function AuthCallback() {
    const { login } = useAuth();
    const navigate = useNavigate();

    useEffect(() => {
        const params = new URLSearchParams(window.location.search);
        const token = params.get("token");
        if (token) {
            login(token);
            navigate("/chat", { replace: true });
        } else {
            navigate("/", { replace: true });
        }
    }, []);

    return (
        <div style={{ display: "flex", alignItems: "center", justifyContent: "center", height: "100vh" }}>
            <div style={{ color: "var(--color-text-muted)", fontSize: "1rem" }}>
                Completing sign-in…
            </div>
        </div>
    );
}
