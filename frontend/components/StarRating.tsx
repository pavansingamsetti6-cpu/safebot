"use client";
import { useState } from "react";

export default function StarRating({ responseId, onRate }: { responseId?: number; onRate: (responseId: number, stars: number) => void }) {
  const [hover, setHover] = useState(0);
  const [selected, setSelected] = useState(0);
  return (
    <div className="stars">
      {[1,2,3,4,5].map((n) => (
        <span
          key={n}
          onMouseEnter={() => setHover(n)}
          onMouseLeave={() => setHover(0)}
          onClick={() => { setSelected(n); if (typeof responseId === 'number') onRate(responseId, n); }}
          style={{ color: (hover || selected) >= n ? '#fbbf24' : '#9ca3af', fontSize: 18 }}
          aria-label={`${n} star`}
          role="button"
        >★</span>
      ))}
    </div>
  );
}
