import axios, { AxiosInstance } from 'axios';

let resolvedBase: string | null = null;
const envBase = typeof window !== 'undefined' ? (window as any).NEXT_PUBLIC_API_BASE || process.env.NEXT_PUBLIC_API_BASE : process.env.NEXT_PUBLIC_API_BASE;

async function detectBase(): Promise<string> {
  if (envBase && typeof envBase === 'string' && envBase.trim()) return envBase;
  if (resolvedBase) return resolvedBase;
  const bases = ['http://localhost:8004', 'http://127.0.0.1:8004', 'http://localhost:8000', 'http://127.0.0.1:8000'];
  for (const b of bases) {
    try {
      const r = await fetch(`${b}/health`, { method: 'GET' });
      if (r.ok) {
        resolvedBase = b;
        return b;
      }
    } catch {}
  }
  // Fallback to 8000
  resolvedBase = 'http://localhost:8000';
  return resolvedBase;
}

async function client(): Promise<AxiosInstance> {
  const baseURL = await detectBase();
  return axios.create({ baseURL });
}

export async function chatApi(question: string, conversation_id?: number) {
  const api = await client();
  try {
    const { data } = await api.post('/chat', { question, conversation_id });
    return data as { response_id: number; question: string; answer: string; accuracy?: number; conversation_id?: number };
  } catch (error) {
    const alternateBase = await detectAlternateBase();
    const alternateApi = axios.create({ baseURL: alternateBase });
    const { data } = await alternateApi.post('/chat', { question, conversation_id });
    return data as { response_id: number; question: string; answer: string; accuracy?: number; conversation_id?: number };
  }
}

async function detectAlternateBase(): Promise<string> {
  const bases = ['http://localhost:8004', 'http://127.0.0.1:8004', 'http://localhost:8000', 'http://127.0.0.1:8000'];
  const currentBase = await detectBase();
  const alternateBase = bases.find(b => b !== currentBase);
  return alternateBase || currentBase;
}

export async function regenerateApi(response_id: number) {
  const api = await client();
  try {
    const { data } = await api.post('/regenerate', { response_id });
    return data as { response_id: number; answer: string };
  } catch {
    const alternateBase = await detectAlternateBase();
    const alternateApi = axios.create({ baseURL: alternateBase });
    const { data } = await alternateApi.post('/regenerate', { response_id });
    return data as { response_id: number; answer: string };
  }
}

export async function feedbackApi(payload: { response_id: number; rating: number; feedback?: string }) {
  const api = await client();
  try {
    const { data } = await api.post('/feedback', payload);
    return data as { ok: boolean; response_id: number };
  } catch {
    const alternateBase = await detectAlternateBase();
    const alternateApi = axios.create({ baseURL: alternateBase });
    const { data } = await alternateApi.post('/feedback', payload);
    return data as { ok: boolean; response_id: number };
  }
}

export async function analyticsApi() {
  const api = await client();
  try {
    const { data } = await api.get('/analytics');
    return data as { ratings_distribution: Record<string, number>; common_feedback: string[]; accuracy_trend: number[] };
  } catch {
    const alternateBase = await detectAlternateBase();
    const alternateApi = axios.create({ baseURL: alternateBase });
    const { data } = await alternateApi.get('/analytics');
    return data as { ratings_distribution: Record<string, number>; common_feedback: string[]; accuracy_trend: number[] };
  }
}

// Conversations
export async function createConversation(title?: string) {
  const api = await client();
  try {
    const { data } = await api.post('/conversations', { title });
    return data as { id: number; title: string; created_at: string; updated_at: string };
  } catch {
    const alternateBase = await detectAlternateBase();
    const alternateApi = axios.create({ baseURL: alternateBase });
    const { data } = await alternateApi.post('/conversations', { title });
    return data as { id: number; title: string; created_at: string; updated_at: string };
  }
}

export async function listConversations() {
  const api = await client();
  try {
    const { data } = await api.get('/conversations');
    return data as Array<{ id: number; title: string; created_at: string; updated_at: string }>;
  } catch {
    const alternateBase = await detectAlternateBase();
    const alternateApi = axios.create({ baseURL: alternateBase });
    const { data } = await alternateApi.get('/conversations');
    return data as Array<{ id: number; title: string; created_at: string; updated_at: string }>;
  }
}

export async function getConversationMessages(conversation_id: number) {
  const api = await client();
  try {
    const { data } = await api.get(`/conversations/${conversation_id}`);
    return data as Array<{ id: number; conversation_id: number; role: string; content: string; created_at: string; response_id?: number; accuracy?: number }>;
  } catch {
    const alternateBase = await detectAlternateBase();
    const alternateApi = axios.create({ baseURL: alternateBase });
    const { data } = await alternateApi.get(`/conversations/${conversation_id}`);
    return data as Array<{ id: number; conversation_id: number; role: string; content: string; created_at: string; response_id?: number; accuracy?: number }>;
  }
}

export async function renameConversation(conversation_id: number, title: string) {
  const api = await client();
  try {
    const { data } = await api.patch(`/conversations/${conversation_id}`, { title });
    return data as { id: number; title: string; created_at: string; updated_at: string };
  } catch {
    const alternateBase = await detectAlternateBase();
    const alternateApi = axios.create({ baseURL: alternateBase });
    const { data } = await alternateApi.patch(`/conversations/${conversation_id}`, { title });
    return data as { id: number; title: string; created_at: string; updated_at: string };
  }
}

export async function deleteConversation(conversation_id: number) {
  const api = await client();
  try {
    const { data } = await api.delete(`/conversations/${conversation_id}`);
    return data as { ok: boolean };
  } catch {
    const alternateBase = await detectAlternateBase();
    const alternateApi = axios.create({ baseURL: alternateBase });
    const { data } = await alternateApi.delete(`/conversations/${conversation_id}`);
    return data as { ok: boolean };
  }
}
