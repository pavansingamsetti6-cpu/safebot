"use client";
import { useEffect, useState, useRef } from "react";
import ChatWindow from "@/components/ChatWindow";
import Sidebar from "@/components/Sidebar";

export default function Page() {
  const [conversationId, setConversationId] = useState<number | null>(null);
  const [showSidebar, setShowSidebar] = useState<boolean>(true);
  const first = useRef(true);

  useEffect(() => {
    // Load persisted sidebar state
    try {
      const v = localStorage.getItem("safebot:showSidebar");
      if (v === "false") setShowSidebar(false);
    } catch {}
  }, []);

  useEffect(() => {
    // Persist sidebar state
    if (first.current) { first.current = false; return; }
    try { localStorage.setItem("safebot:showSidebar", String(showSidebar)); } catch {}
  }, [showSidebar]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && (e.key === 'b' || e.key === 'B')) {
        e.preventDefault();
        setShowSidebar(s => !s);
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);
  return (
    <div className="app">
      {/* Floating sidebar toggle */}
      <button
        className="toggle-fab"
        style={{ left: showSidebar ? 308 : 12 }}
        onClick={() => setShowSidebar(s => !s)}
        aria-label={showSidebar ? 'Close sidebar' : 'Open sidebar'}
        title={showSidebar ? 'Close sidebar' : 'Open sidebar'}
      >
        {showSidebar ? '⟨' : '⟩'}
      </button>
      <div className={`sidebar ${showSidebar ? '' : 'collapsed'}`}>
        <button className="button sidebar new" onClick={() => setConversationId(null)}>New Chat</button>
        <div className="title">Chat History</div>
        <Sidebar onSelect={(id: number) => setConversationId(id)} activeId={conversationId ?? null} onDeleted={() => setConversationId(null)} />
      </div>
      <div className="main">
        <div className="main-inner" style={{ width: '100%' }}>
          <div style={{ flex: 1 }}>
            <ChatWindow conversationId={conversationId} onConversationId={(id:number)=> setConversationId(id)} />
          </div>
        </div>
      </div>
    </div>
  );
}

