"use client";
import { useEffect, useState } from "react";
import { analyticsApi } from "@/lib/api";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, LineChart, Line } from 'recharts';

type Analytics = {
  ratings_distribution: Record<string, number>;
  common_feedback: string[];
  accuracy_trend: number[];
}

export default function AnalyticsDashboard() {
  const [data, setData] = useState<Analytics | null>(null);

  useEffect(() => {
    (async () => {
      try {
        const res = await analyticsApi();
        setData(res);
      } catch {}
    })();
  }, []);

  if (!data) return <div className="card">Loading analytics...</div>;

  const ratingKeys = Object.keys(data.ratings_distribution);
  const ratings: { rating: string; count: number }[] = ratingKeys.map((k: string) => ({ rating: k, count: data.ratings_distribution[k] || 0 }));
  const trend: { i: number; v: number }[] = data.accuracy_trend.map((v: number, i: number) => ({ i, v }));

  return (
    <div className="card" style={{ display: 'grid', gap: 16 }}>
      <h3>Analytics</h3>
      <div style={{ height: 200 }}>
        <ResponsiveContainer>
          <BarChart data={ratings}>
            <XAxis dataKey="rating" />
            <YAxis />
            <Tooltip />
            <Bar dataKey="count" fill="#60a5fa" />
          </BarChart>
        </ResponsiveContainer>
      </div>
      <div className="small">Common feedback: {data.common_feedback.join(', ') || 'N/A'}</div>
      <div style={{ height: 200 }}>
        <ResponsiveContainer>
          <LineChart data={trend}>
            <XAxis dataKey="i" />
            <YAxis domain={[0, 100]} />
            <Tooltip />
            <Line type="monotone" dataKey="v" stroke="#34d399" dot={false} />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
