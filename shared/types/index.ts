// Shared TypeScript types for R.B.S.AI platform

export type RBACRole = "ADMIN" | "MANAGER" | "AGENT" | "PUBLIC";

export interface JWTPayload {
  userId: string;
  email: string;
  role: RBACRole;
  iat?: number;
  exp?: number;
}

export interface Citation {
  n: number;
  title: string;
  url: string;
  page: number;
  snippet: string;
  docId: string;
}

export interface RagQuery {
  query: string;
  conversationId?: string;
  model?: string;
}

export interface RagResponse {
  answer: string;
  citations: Citation[];
  debug?: DebugTiming;
}

export interface DebugTiming {
  embedMs: number;
  retrievalMs: number;
  generationMs: number;
  totalMs: number;
  chunksRetrieved: number;
}

export interface ApiError {
  error: string;
  code: string;
  correlationId?: string;
}

export interface ModelConfig {
  provider: "openai" | "gemini";
  modelName: string;
  updatedAt: string;
  updatedBy: string;
}

export interface User {
  id: string;
  email: string;
  name: string;
  role: RBACRole;
  googleId: string;
  createdAt: string;
}
