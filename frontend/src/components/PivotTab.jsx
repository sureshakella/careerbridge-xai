import { useState } from "react";
import { API } from "../api/client";

export default function PivotTab({ skillsInput, setSkillsInput }) {
    const [targetRole, setTargetRole] = useState("Developer");
    const [adjacent, setAdjacent] = useState([]);
    const [pivot, setPivot] = useState(null);
    const [loading, setLoading] = useState(false);

    const runGraph = async () => {
        setLoading(true);
        try {
            const skills = skillsInput.split(",").map((s) => s.trim()).filter(Boolean);
            const [adjRes, pivRes] = await Promise.all([
                fetch(`${API}/skills/adjacent`, {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ skills, top_k: 8 }),
                }),
                fetch(`${API}/skills/pivot`, {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ current_skills: skills, target_role: targetRole, top_k_skills: 6 }),
                }),
            ]);
            const adjData = await adjRes.json();
            setAdjacent(adjData.inferred_adjacent_skills || []);
            setPivot(await pivRes.json());
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="space-y-6">
            <div className="grid gap-3 rounded-xl border border-slate-800 bg-slate-900 p-4 md:grid-cols-3">
                <input
                    value={skillsInput}
                    onChange={(e) => setSkillsInput(e.target.value)}
                    placeholder="Current skills (comma separated)"
                    className="rounded-lg border border-slate-700 bg-slate-950 px-4 py-2.5 text-sm text-white"
                />
                <input
                    value={targetRole}
                    onChange={(e) => setTargetRole(e.target.value)}
                    placeholder="Target role (e.g. Developer)"
                    className="rounded-lg border border-slate-700 bg-slate-950 px-4 py-2.5 text-sm text-white"
                />
                <button
                    onClick={runGraph}
                    disabled={loading}
                    className="rounded-lg bg-blue-600 px-6 py-2.5 text-sm font-semibold text-white hover:bg-blue-500 disabled:opacity-50"
                >
                    {loading ? "Analyzing..." : "Analyze Graph"}
                </button>
            </div>

            <div className="grid gap-6 md:grid-cols-2">
                <div className="rounded-xl border border-slate-800 bg-slate-900 p-5">
                    <h3 className="mb-3 font-semibold text-white">Inferred Adjacent Skills (Cold-Start)</h3>
                    <div className="space-y-2">
                        {adjacent.map((item) => (
                            <div key={item.skill} className="flex items-center justify-between rounded-lg bg-slate-950 px-3 py-2 text-sm">
                                <span className="font-medium text-blue-300">{item.skill}</span>
                                <span className="text-xs text-slate-400">
                  co-occurs: {item.cooccurrence_score} · {item.job_frequency} jobs
                </span>
                            </div>
                        ))}
                    </div>
                </div>

                {pivot && (
                    <div className="rounded-xl border border-slate-800 bg-slate-900 p-5">
                        <h3 className="mb-1 font-semibold text-white">Pivot Bridge → {pivot.target_role}</h3>
                        <p className="mb-3 text-xs text-slate-400">
                            Based on {pivot.matching_jobs_found} matching job postings
                        </p>
                        <div className="space-y-2">
                            {pivot.recommended_skills_to_learn?.map((item) => (
                                <div key={item.skill} className="flex items-center justify-between rounded-lg bg-slate-950 px-3 py-2 text-sm">
                                    <span className="font-medium text-amber-300">Learn: {item.skill}</span>
                                    <span className="text-xs text-slate-400">{item.coverage_pct}% of target roles</span>
                                </div>
                            ))}
                        </div>
                    </div>
                )}
            </div>
        </div>
    );
}