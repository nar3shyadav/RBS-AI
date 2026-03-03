import axios from "axios";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://localhost:4000";

export const apiClient = axios.create({
    baseURL: API_BASE,
    timeout: 30000,
    headers: { "Content-Type": "application/json" },
});

// Inject JWT from sessionStorage before every request
apiClient.interceptors.request.use((config) => {
    const token = sessionStorage.getItem("rbsai_token");
    if (token) {
        config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
});

// Types
export interface Citation {
    n: number;
    title: string;
    url: string;
    page: number;
    snippet: string;
    doc_id: string;
}

export interface RagResponse {
    answer: string;
    citations: Citation[];
    debug?: {
        embed_ms: number;
        retrieval_ms: number;
        generation_ms: number;
        total_ms: number;
        chunks_retrieved: number;
    };
}

export type QueryStage =
    | "idle"
    | "Embedding Query…"
    | "Querying Index…"
    | "Applying Security Filters…"
    | "Synthesizing Answer…"
    | "done";

export async function sendQuery(
    query: string,
    onStage: (stage: QueryStage) => void
): Promise<RagResponse> {
    onStage("Embedding Query…");
    await new Promise((r) => setTimeout(r, 200));

    onStage("Querying Index…");
    await new Promise((r) => setTimeout(r, 200));

    onStage("Applying Security Filters…");
    await new Promise((r) => setTimeout(r, 200));

    onStage("Synthesizing Answer…");
    console.log("[ragClient] Requesting synthesis...");

    const response = await apiClient.post<RagResponse>("/rag/query", {
        query,
        conversation_id: undefined,
    });

    console.log("[ragClient] Received response:", response.status);

    onStage("done");
    return response.data;
}
