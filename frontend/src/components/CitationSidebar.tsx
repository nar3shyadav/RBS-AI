import React from "react";
import type { Citation } from "../api/ragClient";

interface Props {
    citations: Citation[];
    activeCitation: number | null;
    onClose: () => void;
}

export function CitationSidebar({ citations, activeCitation, onClose }: Props) {
    if (citations.length === 0) return null;

    return (
        <aside className="citation-sidebar">
            <div className="sidebar-header">
                <span className="sidebar-title">📚 Sources</span>
                <button className="sidebar-close" onClick={onClose} aria-label="Close sources">✕</button>
            </div>
            <div className="sidebar-cards">
                {citations.map((c) => (
                    <div
                        key={c.n}
                        className={`citation-card ${activeCitation === c.n ? "active" : ""}`}
                        id={`citation-${c.n}`}
                    >
                        <div className="citation-number">[{c.n}]</div>
                        <div className="citation-body">
                            <div className="citation-title">
                                {c.url ? (
                                    <a href={c.url} target="_blank" rel="noopener noreferrer">{c.title}</a>
                                ) : (
                                    <span>{c.title}</span>
                                )}
                            </div>
                            <div className="citation-meta">
                                Page {c.page}
                                {c.url && (
                                    <a href={c.url} target="_blank" rel="noopener noreferrer" className="citation-link">
                                        ↗ Open
                                    </a>
                                )}
                            </div>
                            {c.snippet && (
                                <blockquote className="citation-snippet">{c.snippet}</blockquote>
                            )}
                        </div>
                    </div>
                ))}
            </div>
        </aside>
    );
}
