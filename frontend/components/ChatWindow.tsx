"use client";
import { useEffect, useRef, useState } from "react";
import { chatApi, feedbackApi, getConversationMessages } from "@/lib/api";
import StarRating from "@/components/StarRating";

type Message = {
  role: "user" | "bot";
  text: string;
  response_id?: number;
  accuracy?: number | null;
};

export default function ChatWindow({ conversationId, onConversationId }: { conversationId: number | null; onConversationId: (id: number) => void }) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [feedbackText, setFeedbackText] = useState("");
  const [pendingForFeedback, setPendingForFeedback] = useState<number | null>(null);
  const [regenBusyId, setRegenBusyId] = useState<number | null>(null);
  const messagesRef = useRef<HTMLDivElement | null>(null);
  const bottomRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    // Auto-scroll to bottom when messages change
    try {
      bottomRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
    } catch {}
  }, [messages]);

  useEffect(() => {
    // Load history when selecting a conversation; clear when starting new
    (async () => {
      if (!conversationId) {
        setMessages([]);
        return;
      }
      try {
        const rows = await getConversationMessages(conversationId);
        const mapped: Message[] = rows.map((r) => ({
          role: r.role === 'assistant' ? 'bot' : 'user',
          text: r.content,
          response_id: r.response_id ?? undefined,
          accuracy: typeof r.accuracy === 'number' ? r.accuracy : null,
        }));
        setMessages(mapped);
      } catch {
        // ignore
      }
    })();
  }, [conversationId]);

  useEffect(() => {
    // Also scroll during regeneration state changes
    try {
      bottomRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
    } catch {}
  }, [regenBusyId]);

  async function send() {
    const q = input.trim();
    if (!q) return;
    setInput("");
    setMessages((m: Message[]) => [...m, { role: "user", text: q }]);
    try {
      const res = await chatApi(q, conversationId ?? undefined);
      if (res.conversation_id && !conversationId) {
        onConversationId(res.conversation_id);
      }
      setMessages((m: Message[]) => [
        ...m,
        {
          role: "bot",
          text: res.answer,
          response_id: res.response_id,
          accuracy: res.accuracy ?? null,
        },
      ]);
    } catch (e: any) {
      setMessages((m: Message[]) => [...m, { role: "bot", text: e?.message || "Error" }]);
    }
  }

  async function onRate(responseId: number, stars: number) {
    if (stars <= 3) {
      setRegenBusyId(responseId);
      try {
        const r: any = await feedbackApi({ response_id: responseId, rating: stars });
        const regen = (r && (r as any).regenerated_answer) || null;
        const newId = (r && (r as any).regenerated_response_id) || undefined;
        const newAcc = (r && (r as any).regenerated_accuracy) ?? null;
        if (regen) {
          setMessages((m: Message[]) => {
            let last = -1;
            for (let i = 0; i < m.length; i++) {
              if (m[i].response_id === responseId) last = i;
            }
            if (last === -1) return m;
            const copy = m.slice();
            copy[last] = { ...copy[last], text: regen, response_id: newId ?? copy[last].response_id, accuracy: newAcc };
            return copy;
          });
        }
      } finally {
        setRegenBusyId(null);
      }
    } else if (stars === 4) {
      setPendingForFeedback(responseId);
    } else {
      await feedbackApi({ response_id: responseId, rating: 5 });
    }
  }

  async function submitFeedback() {
    if (!pendingForFeedback) return;
    await feedbackApi({ response_id: pendingForFeedback, rating: 4, feedback: feedbackText });
    setFeedbackText("");
    setPendingForFeedback(null);
  }

  async function skipFeedback() {
    if (!pendingForFeedback) return;
    await feedbackApi({ response_id: pendingForFeedback, rating: 4, feedback: "" });
    setFeedbackText("");
    setPendingForFeedback(null);
  }

  const isEmpty = messages.length === 0;

  function renderContent(text: string) {
    const parts: Array<{ type: 'code' | 'text'; lang?: string; content: string }> = [];
    const re = /```(\w+)?\n([\s\S]*?)```/g;
    let lastIndex = 0;
    let m: RegExpExecArray | null;
    while ((m = re.exec(text)) !== null) {
      if (m.index > lastIndex) {
        parts.push({ type: 'text', content: text.slice(lastIndex, m.index) });
      }
      parts.push({ type: 'code', lang: (m[1] || 'text').toLowerCase(), content: m[2] || '' });
      lastIndex = re.lastIndex;
    }
    if (lastIndex < text.length) {
      parts.push({ type: 'text', content: text.slice(lastIndex) });
    }
    const onCopy = async (code: string) => {
      try { await navigator.clipboard.writeText(code); } catch {}
    };
    const renderText = (t: string, keyPrefix: string) => {
      const lines = t.split(/\r?\n/);
      const blocks: React.ReactNode[] = [];
      let i = 0;
      while (i < lines.length) {
        const ln = lines[i].trimEnd();
        if (!ln.trim()) { i++; continue; }
        // Section titles like "1) Summary" or any Title line
        const isTitle = /^\d+\)\s+/.test(ln) || /^(Summary|Overview|Personal details|Key points|Example\(s\)|Cast|Release & reception|Location & key facts|History & landmarks|Pros \/ cons)/i.test(ln);
        if (isTitle) {
          blocks.push(<div key={`${keyPrefix}-title-${i}`} className="section-title"><strong>{ln}</strong></div>);
          i++; continue;
        }
        // Collect consecutive bullet lines starting with '- '
        if (/^-\s+/.test(ln)) {
          const items: string[] = [];
          while (i < lines.length && /^-\s+/.test(lines[i])) {
            items.push(lines[i].replace(/^-\s+/, ''));
            i++;
          }
          blocks.push(
            <ul key={`${keyPrefix}-ul-${i}`} className="bullets">
              {items.map((it, idx) => (<li key={`${keyPrefix}-li-${i}-${idx}`}>{it}</li>))}
            </ul>
          );
          continue;
        }
        // Paragraph fallback
        blocks.push(<p key={`${keyPrefix}-p-${i}`}>{ln}</p>);
        i++;
      }
      return <>{blocks}</>;
    };
    return (
      <>
        {parts.map((p, idx) => p.type === 'code' ? (
          <div key={idx} className="code-card">
            <div className="code-header">
              <div className="lang">{p.lang}</div>
              <button className="copy" onClick={() => onCopy(p.content)}>Copy code</button>
            </div>
            <pre><code>{p.content}</code></pre>
          </div>
        ) : (
          <span key={idx}>{renderText(p.content, String(idx))}</span>
        ))}
      </>
    );
  }
  return (
    <div className="chat chat-list" style={{ width: '100%' }}>
      <div className={`messages ${isEmpty ? 'empty' : ''}`} ref={messagesRef}>
      {isEmpty && (
        <div className="msg bot">
          <div className="bubble bot">
            <div className="section-title"><strong>Safebot</strong></div>
            <p>Welcome! Ask anything. I’ll answer in clean, step-wise points and show code in copyable blocks.</p>
          </div>
        </div>
      )}
      {messages.map((m: Message, i: number) => {
        const isBot = m.role === 'bot';
        const isRegen = isBot && m.response_id && regenBusyId === m.response_id;
        return (
          <div
            key={i}
            className={`msg ${isBot ? 'bot' : 'user'} ${isRegen ? 'regen' : ''}`}
          >
            <div className={`bubble ${isBot ? 'bot' : 'user'}`}>{renderContent(m.text)}</div>
            {isBot && (
              <div className="row" style={{ gap: 8 }}>
                {m.response_id && <StarRating responseId={m.response_id} onRate={onRate} />}
              </div>
            )}
          </div>
        );
      })}
        <div ref={bottomRef} />
      </div>

      {pendingForFeedback ? (
        <div className="card">
          <div className="small">Enter feedback to guide future similar answers (stored separately). You can also skip.</div>
          <div className="row" style={{ marginTop: 8, width: '100%' }}>
            <input
              className="input"
              placeholder="Your feedback..."
              value={feedbackText}
              onChange={(e: React.ChangeEvent<HTMLInputElement>) => setFeedbackText(e.target.value)}
            />
            <button className="button" onClick={submitFeedback}>Submit</button>
            <button className="button" style={{ background: '#374151' }} onClick={skipFeedback}>Skip</button>
          </div>
        </div>
      ) : (
        <div className="row input-bar" style={{ width: '100%' }}>
          <input
            className="input"
            placeholder="Ask a question..."
            value={input}
            onChange={(e: React.ChangeEvent<HTMLInputElement>) => setInput(e.target.value)}
            onKeyDown={(e: React.KeyboardEvent<HTMLInputElement>) => e.key === 'Enter' ? send() : undefined}
          />
          <button className="button" onClick={send}>Send</button>
        </div>
      )}
    </div>
  );
}
