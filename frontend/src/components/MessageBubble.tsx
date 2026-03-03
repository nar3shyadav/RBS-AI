import React from "react";
import type { Citation } from "../api/ragClient";

interface Props {
    text: string;
    isUser: boolean;
    isAccessDenial?: boolean;
    onCitationClick: (n: number) => void;
}

const CITATION_RE = /\[(\d+)\]/g;

function parseInlineCitations(
    text: string,
    onClick: (n: number) => void
): React.ReactNode[] {
    const parts: React.ReactNode[] = [];
    let last = 0;
    let match: RegExpExecArray | null;
    while ((match = CITATION_RE.exec(text)) !== null) {
        if (match.index > last) {
            parts.push(text.slice(last, match.index));
        }
        const n = parseInt(match[1], 10);
        parts.push(
            <span
                key={`cite-${match.index}`}
                className="citation-badge"
                onClick={() => onClick(n)}
                title={`View source ${n}`}
                role="button"
                tabIndex={0}
                onKeyDown={(e) => e.key === "Enter" && onClick(n)}
            >
                {n}
            </span>
        );
        last = match.index + match[0].length;
    }
    if (last < text.length) parts.push(text.slice(last));
    return parts;
}

export function MessageBubble({ text, isUser, isAccessDenial, onCitationClick }: Props) {
    return (
        <div className={`message-bubble ${isUser ? "user" : "assistant"} ${isAccessDenial ? "access-denial" : ""}`}>
            {isUser ? (
                <span>{text}</span>
            ) : (
                <span className="message-text">
                    {parseInlineCitations(text, onCitationClick)}
                </span>
            )}
        </div>
    );
}
