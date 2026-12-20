import { useEffect, useState } from "react";
import {
    BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer
} from "recharts";
import { API } from "../api/client";

export default function BenchmarksTab() {
    const [benchmarks, setBenchmarks] = useState(null);

    useEffect(() => {
        fetch(`${API}/benchmarks`).then((r) => r.json()).then(setBenchmarks).catch(() => {});
    }, []);

    if (!benchmarks) {
        return (
            <div className="rounded-xl border border-slate-800 bg-slate-900 p-6 text-sm text-slate-400">
                Loading benchmarks... (Make sure docs/benchmarks.json exists.)
            </div>
        );
    }

    return (
        <div className="rounded-xl border border-slate-800 bg-slate-900 p-6">
            <h3 className="mb-1 text-lg font-semibold text-white">Retrieval Evaluation Benchmarks</h3>
            <p className="mb-6 text-xs text-slate-400">
                Evaluated across {benchmarks.num_queries} held-out queries over {benchmarks.corpus_size} jobs
            </p>
            <div className="h-80 w-full">
                <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={benchmarks.models}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                        <XAxis dataKey="name" stroke="#cbd5e1" fontSize={12} />
                        <YAxis domain={[0.8, 1.0]} stroke="#cbd5e1" fontSize={12} />
                        <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155" }} />
                        <Legend />
                        <Bar dataKey="recall@10" fill="#3b82f6" radius={[4, 4, 0, 0]} />
                        <Bar dataKey="ndcg@5" fill="#10b981" radius={[4, 4, 0, 0]} />
                        <Bar dataKey="mrr" fill="#f59e0b" radius={[4, 4, 0, 0]} />
                    </BarChart>
                </ResponsiveContainer>
            </div>
        </div>
    );
}