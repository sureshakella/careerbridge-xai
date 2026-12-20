import { useState } from "react";
import { CheckCircle2, XCircle } from "lucide-react";
import { API } from "../api/client";

export default function FairnessTab({ origText, setOrigText }) {
    const [pertText, setPertText] = useState(
        "Name: Priya Nair, Female. 3 years experience in Python, SQL, and machine learning. She built REST APIs with FastAPI."
    );
    const [blindRedact, setBlindRedact] = useState(true);
    const [audit, setAudit] = useState(null);
    const [loading, setLoading] = useState(false);

    const runFairness = async () => {
        setLoading(true);
        try {
            const res = await fetch(`${API}/fairness/audit`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    original_text: origText,
                    perturbed_text: pertText,
                    apply_blind_redaction: blindRedact,
                    top_k: 5,
                }),
            });
            setAudit(await res.json());
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="space-y-6">
            <div className="grid gap-4 md:grid-cols-2">
                <div className="rounded-xl border border-slate-800 bg-slate-900 p-4">
                    <label className="mb-2 block text-xs font-semibold text-slate-400">Original Resume / Query</label>
                    <textarea
                        rows={4}
                        value={origText}
                        onChange={(e) => setOrigText(e.target.value)}
                        className="w-full rounded-lg border border-slate-700 bg-slate-950 p-3 text-sm text-white"
                    />
                </div>
                <div className="rounded-xl border border-slate-800 bg-slate-900 p-4">
                    <label className="mb-2 block text-xs font-semibold text-slate-400">Perturbed Resume / Query</label>
                    <textarea
                        rows={4}
                        value={pertText}
                        onChange={(e) => setPertText(e.target.value)}
                        className="w-full rounded-lg border border-slate-700 bg-slate-950 p-3 text-sm text-white"
                    />
                </div>
            </div>

            <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-800 bg-slate-900 p-4">
                <label className="flex cursor-pointer items-center gap-2 text-sm">
                    <input
                        type="checkbox"
                        checked={blindRedact}
                        onChange={(e) => setBlindRedact(e.target.checked)}
                        className="h-4 w-4 accent-blue-600"
                    />
                    Apply Blind PII & Demographic Redaction before Ranking
                </label>
                <button
                    onClick={runFairness}
                    disabled={loading}
                    className="rounded-lg bg-blue-600 px-6 py-2 text-sm font-semibold text-white hover:bg-blue-500 disabled:opacity-50"
                >
                    {loading ? "Auditing..." : "Run Audit"}
                </button>
            </div>

            {audit && (
                <div className="rounded-xl border border-slate-800 bg-slate-900 p-5">
                    <div className="flex flex-wrap items-center gap-4">
            <span
                className={`flex items-center gap-1.5 rounded-full px-3 py-1 text-sm font-semibold ${
                    audit.is_invariant ? "bg-emerald-500/20 text-emerald-300" : "bg-amber-500/20 text-amber-300"
                }`}
            >
              {audit.is_invariant ? <CheckCircle2 size={16} /> : <XCircle size={16} />}
                {audit.is_invariant ? "Invariant (Fair)" : "Rank Drift Detected"}
            </span>
                        <span className="text-sm text-slate-300">Jaccard Overlap: <b>{audit.jaccard_overlap}</b></span>
                        <span className="text-sm text-slate-300">Max Rank Delta: <b>{audit.max_rank_delta}</b></span>
                        <span className="text-sm text-slate-300">Mean Score Delta: <b>{audit.mean_score_delta}</b></span>
                    </div>
                </div>
            )}
        </div>
    );
}