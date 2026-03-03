import React, { useState, useRef, useEffect } from "react";
import { useAuth } from "../context/AuthContext";
import { sendQuery, type Citation, type RagResponse, type QueryStage } from "../api/ragClient";
import { MessageBubble } from "../components/MessageBubble";
import { CitationSidebar } from "../components/CitationSidebar";
import { StageIndicator } from "../components/StageIndicator";
import { UploadButton } from "../components/UploadButton";
import "./Chat.css";

const ACCESS_DENIED_TEXT = "No authorized documentation was found for your role regarding this topic.";

interface Message {
    id: string;
    text: string;
    isUser: boolean;
    citations: Citation[];
    isAccessDenial?: boolean;
}

export default function Chat() {
    const { user, logout } = useAuth();
    const [messages, setMessages] = useState<Message[]>([]);
    const [input, setInput] = useState("");
    const [stage, setStage] = useState<QueryStage>("idle");
    const [activeCitation, setActiveCitation] = useState<number | null>(null);
    const [sidebarCitations, setSidebarCitations] = useState<Citation[]>([]);
    const [sidebarOpen, setSidebarOpen] = useState(false);
    const messagesEndRef = useRef<HTMLDivElement>(null);

    useEffect(() => {
        messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
    }, [messages, stage]);

    const handleCitationClick = (n: number, msgCitations: Citation[]) => {
        setSidebarCitations(msgCitations);
        setActiveCitation(n);
        setSidebarOpen(true);
        // Scroll to specific citation card
        setTimeout(() => {
            document.getElementById(`citation-${n}`)?.scrollIntoView({ behavior: "smooth" });
        }, 100);
    };

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        const q = input.trim();
        if (!q || stage !== "idle") return;

        setInput("");
        const userMsg: Message = {
            id: (Math.random() * 1e9).toString(36),
            text: q,
            isUser: true,
            citations: [],
        };
        setMessages((prev) => [...prev, userMsg]);

        setStage("Embedding Query…");

        try {
            console.log("Sending query to API...");
            const response = await sendQuery(q, setStage);
            console.log("RAG Response received:", response);

            const isAccessDenial =
                response.answer.includes("No authorized documentation");

            const assistantMsg: Message = {
                id: (Math.random() * 1e9).toString(36),
                text: response.answer,
                isUser: false,
                citations: response.citations,
                isAccessDenial,
            };
            setMessages((prev) => [...prev, assistantMsg]);

            if (response.citations.length > 0) {
                setSidebarCitations(response.citations);
                setSidebarOpen(true);
            }
        } catch (err: unknown) {
            console.error("Chat error:", err);
            const isUnauth = (err as { response?: { status: number } })?.response?.status === 401;
            const errMsg: Message = {
                id: (Math.random() * 1e9).toString(36),
                text: isUnauth
                    ? "Your session has expired. Please sign in again."
                    : "An error occurred. Please try again.",
                isUser: false,
                citations: [],
            };
            setMessages((prev) => [...prev, errMsg]);
            if (isUnauth) logout();
        } finally {
            setStage("idle");
        }
    };

    return (
        <div className="chat-layout">
            {/* Header */}
            <header className="chat-header">
                <div className="header-brand">
                    <span className="brand-dot"></span>
                    <span className="brand-name">R.B.S.AI</span>
                    <span className="brand-tag">Real Estate Intelligence</span>
                </div>
                <div className="header-user">
                    <span className="user-role-badge">{user?.role}</span>
                    <span className="user-email">{user?.email}</span>
                    <button className="logout-btn" onClick={logout}>Sign Out</button>
                </div>
            </header>

            <div className="chat-container">
                {/* Message area */}
                <main className={`messages-area ${sidebarOpen ? "sidebar-visible" : ""}`}>
                    {messages.length === 0 && (
                        <div className="empty-state">
                            <div className="empty-icon">🏢</div>
                            <h2>Welcome to R.B.S.AI</h2>
                            <p>Ask any question about your real estate service documentation.</p>
                            <p className="role-hint">Your role: <strong>{user?.role}</strong> — you can access documents authorised for your role.</p>
                        </div>
                    )}
                    {messages.map((msg) => (
                        <div key={msg.id} className="message-wrapper">
                            <MessageBubble
                                text={msg.text}
                                isUser={msg.isUser}
                                isAccessDenial={msg.isAccessDenial}
                                onCitationClick={(n) => handleCitationClick(n, msg.citations)}
                            />
                        </div>
                    ))}
                    <StageIndicator stage={stage} />
                    <div ref={messagesEndRef} />
                </main>

                {/* Citations sidebar */}
                {sidebarOpen && (
                    <CitationSidebar
                        citations={sidebarCitations}
                        activeCitation={activeCitation}
                        onClose={() => setSidebarOpen(false)}
                    />
                )}
            </div>

            {/* Input area */}
            <form className="chat-input-bar" onSubmit={handleSubmit}>
                <div className="input-wrapper">
                    {(user?.role === "ADMIN" || user?.role === "MANAGER" || user?.role === "AGENT") && <UploadButton />}
                    <input
                        id="chat-input"
                        type="text"
                        value={input}
                        onChange={(e) => setInput(e.target.value)}
                        placeholder="Ask about real estate policies, processes, or documentation…"
                        disabled={stage !== "idle"}
                        autoComplete="off"
                        maxLength={2000}
                        aria-label="Chat input"
                    />
                    <button
                        id="chat-send"
                        type="submit"
                        className="send-btn btn-primary"
                        disabled={stage !== "idle" || !input.trim()}
                    >
                        {stage !== "idle" ? "…" : "Send →"}
                    </button>
                </div>
            </form>
        </div>
    );
}
