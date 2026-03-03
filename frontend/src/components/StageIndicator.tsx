import React, { useEffect, useState } from "react";
import type { QueryStage } from "../api/ragClient";

const STAGE_ICONS: Record<string, string> = {
    "Embedding Query…": "🔍",
    "Querying Index…": "📡",
    "Applying Security Filters…": "🔒",
    "Synthesizing Answer…": "🧠",
};

interface Props {
    stage: QueryStage;
}

export function StageIndicator({ stage }: Props) {
    const [dots, setDots] = useState(".");

    useEffect(() => {
        if (stage === "idle" || stage === "done") return;
        const interval = setInterval(() => {
            setDots((d) => (d.length >= 3 ? "." : d + "."));
        }, 400);
        return () => clearInterval(interval);
    }, [stage]);

    if (stage === "idle" || stage === "done") return null;

    return (
        <div className="stage-indicator">
            <div className="stage-spinner" />
            <span className="stage-text">
                {STAGE_ICONS[stage] || "⚙️"} {stage.replace("…", "")}
                <span className="stage-dots">{dots}</span>
            </span>
        </div>
    );
}
