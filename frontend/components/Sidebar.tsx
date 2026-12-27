"use client";
import { useEffect, useState } from "react";
import { listConversations, renameConversation, deleteConversation } from "@/lib/api";

type Item = { id: number; title: string; created_at: string; updated_at: string };

export default function Sidebar({ onSelect, activeId, onDeleted }: { onSelect: (id: number) => void; activeId?: number | null; onDeleted?: () => void }) {
  const [items, setItems] = useState<Item[]>([]);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [editTitle, setEditTitle] = useState<string>("");
  const [menuOpenId, setMenuOpenId] = useState<number | null>(null);

  async function refresh() {
    try {
      const rows = await listConversations();
      setItems(rows);
    } catch {}
  }

  useEffect(() => {
    refresh();
    const t = setInterval(refresh, 5000);
    return () => clearInterval(t);
  }, []);

  useEffect(() => {
    const onClickAway = (ev: MouseEvent) => {
      const t = ev.target as HTMLElement | null;
      if (!t) return setMenuOpenId(null);
      // Ignore clicks that originated inside kebab button or menu
      if (t.closest('.kebab') || t.closest('.menu')) return;
      setMenuOpenId(null);
    };
    const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape') setMenuOpenId(null); };
    document.addEventListener('click', onClickAway, true);
    window.addEventListener('keydown', onKey);
    return () => {
      document.removeEventListener('click', onClickAway, true);
      window.removeEventListener('keydown', onKey);
    };
  }, []);

  async function doRename(id: number) {
    const title = editTitle.trim();
    if (!title) { setEditingId(null); return; }
    try {
      await renameConversation(id, title);
      setEditingId(null);
      setEditTitle("");
      setMenuOpenId(null);
      await refresh();
    } catch {}
  }

  async function doDelete(id: number) {
    try {
      await deleteConversation(id);
      setMenuOpenId(null);
      await refresh();
      if (activeId === id && onDeleted) onDeleted();
    } catch {}
  }

  return (
    <div className="list">
      {items.map((it) => (
        <div
          key={it.id}
          className="item"
          title={it.title}
          onClick={(e) => {
            const t = e.target as HTMLElement;
            if (t.closest('.kebab') || t.closest('.menu')) return; // ignore menu clicks
            onSelect(it.id);
          }}
        >
          {editingId === it.id ? (
            <div className="row" style={{ gap: 6 }}>
              <input className="input" style={{ flex: 1 }} value={editTitle} onChange={(e: any) => setEditTitle(e.target.value)} />
              <button className="button" onClick={() => doRename(it.id)}>Save</button>
              <button className="button" style={{ background: '#374151' }} onClick={() => { setEditingId(null); setEditTitle(""); }}>Cancel</button>
            </div>
          ) : (
            <div className="row" style={{ justifyContent: 'space-between', alignItems: 'center' }}>
              <div style={{ flex: 1 }}>
                {it.title}
              </div>
              <div className="kebab" onClick={(e) => { e.stopPropagation(); setMenuOpenId(menuOpenId === it.id ? null : it.id); }} aria-label="menu" title="More">
                ⋯
                {menuOpenId === it.id && (
                  <div className="menu" onClick={(e) => e.stopPropagation()}>
                    <div className="menu-item" onClick={(e) => { e.stopPropagation(); setEditingId(it.id); setEditTitle(it.title); setMenuOpenId(null); }}>Rename</div>
                    <div className="menu-divider" />
                    <div className="menu-item danger" onClick={(e) => { e.stopPropagation(); doDelete(it.id); }}>Delete</div>
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      ))}
    </div>
  );
}
