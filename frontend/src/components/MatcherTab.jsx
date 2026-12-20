import { useState } from "react";
import { ExternalLink, BookmarkCheck, Briefcase, IndianRupee } from "lucide-react";
import { API, getAuthHeaders } from "../api/client";

export default function MatcherTab({
                                       query,
                                       setQuery,
                                       matches,
                                       setMatches,
                                       loading,
                                       setLoading,
                                       user,
                                       onSaveSkills,
                                   }) {
    const [saveMsg, setSaveMsg] = useState("");
    const [saving, setSaving] = useState(false);

    const runSearch = async () => {
        if (!query.trim()) return;
        setLoading(true);
        try {
            const res = await fetch(`${API}/recommend`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ query, top_k: 6 }),
            });
            setMatches(await res.json());
        } finally {
            setLoading(false);
        }
    };

    const handleSave = async () => {
        if (!query.trim() || !onSaveSkills) return;
        setSaving(true);
        setSaveMsg("");
        try {
            const ok = await onSaveSkills(query);
            setSaveMsg(ok ? "Saved to profile!" : "Could not save skills.");
            setTimeout(() => setSaveMsg(""), 3000);
        } finally {
            setSaving(false);
        }
    };

    return (
        <div className="space-y-6">
            <div className="space-y-2 rounded-xl border border-slate-800 bg-slate-900 p-4">
                <div className="flex flex-wrap gap-3">
                    <input
                        value={query}
                        onChange={(e) => setQuery(e.target.value)}
                        placeholder="Edit skills, role, or resume keywords..."
                        className="min-w-[240px] flex-1 rounded-lg border border-slate-700 bg-slate-950 px-4 py-2.5 text-sm text-white focus:border-blue-500 focus:outline-none"
                    />
                    <button
                        onClick={runSearch}
                        disabled={loading}
                        className="rounded-lg bg-blue-600 px-6 py-2.5 text-sm font-semibold text-white hover:bg-blue-500 disabled:opacity-50"
                    >
                        {loading ? "Matching..." : "Match Jobs"}
                    </button>
                    {user && (
                        <button
                            onClick={handleSave}
                            disabled={saving}
                            className="flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-800 px-4 py-2.5 text-sm font-medium text-slate-200 hover:bg-slate-700 disabled:opacity-50"
                            title="Save these skills to your account for future logins"
                        >
                            <BookmarkCheck size={15} className="text-emerald-400" />
                            {saving ? "Saving..." : "Save to Profile"}
                        </button>
                    )}
                </div>
                <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-400">
          <span>
            Not quite right? Add or remove skills above and click{" "}
              <b className="text-slate-200">Match Jobs</b> to re-rank.
          </span>
                    {saveMsg && <span className="font-medium text-emerald-400">{saveMsg}</span>}
                </div>
            </div>

            {loading && matches.length === 0 && (
                <div className="rounded-xl border border-slate-800 bg-slate-900 p-6 text-center text-sm text-slate-400">
                    Finding your best matching jobs...
                </div>
            )}

            <div className="grid gap-4 md:grid-cols-2">
                {matches.map((job) => (
                    <div
                        key={job.id}
                        className="flex flex-col justify-between rounded-xl border border-slate-800 bg-slate-900 p-5"
                    >
                        <div>
                            <div className="flex items-start justify-between gap-2">
                                <div>
                                    <h3 className="font-semibold text-white">{job.role}</h3>
                                    <p className="text-sm text-slate-400">
                                        {job.company} · {job.location}
                                    </p>
                                </div>
                                <span className="shrink-0 rounded-md bg-blue-500/20 px-2.5 py-1 text-xs font-semibold text-blue-300">
                  RRF {job.hybrid_rrf_score}
                </span>
                            </div>

                            {/* Salary & Experience */}
                            <div className="mt-3 flex flex-wrap gap-3 text-xs text-slate-300">
                <span className="flex items-center gap-1 rounded bg-slate-950 px-2 py-1">
                  <Briefcase size={12} className="text-slate-400" />
                    {job.experience_required || "Not Specified"}
                </span>
                                <span className="flex items-center gap-1 rounded bg-slate-950 px-2 py-1">
                  <IndianRupee size={12} className="text-slate-400" />
                                    {job.salary || "Not Disclosed"}
                </span>
                            </div>

                            <div className="mt-3 flex flex-wrap gap-3 text-xs text-slate-400">
                                <span>Dense: {job.dense_score}</span>
                                <span>BM25: {job.bm25_score}</span>
                                <span>Coverage: {(job.skill_coverage * 100).toFixed(0)}%</span>
                            </div>

                            <div className="mt-4 space-y-2">
                                {job.matched_skills?.length > 0 && (
                                    <div className="flex flex-wrap gap-1.5">
                                        {job.matched_skills.map((s) => (
                                            <span
                                                key={s}
                                                className="rounded bg-emerald-500/20 px-2 py-0.5 text-xs text-emerald-300"
                                            >
                        ✓ {s}
                      </span>
                                        ))}
                                    </div>
                                )}
                                {job.missing_skills?.length > 0 && (
                                    <div className="flex flex-wrap gap-1.5">
                                        {job.missing_skills.map((s) => (
                                            <span
                                                key={s}
                                                className="rounded bg-rose-500/20 px-2 py-0.5 text-xs text-rose-300"
                                            >
                        + {s}
                      </span>
                                        ))}
                                    </div>
                                )}
                            </div>
                        </div>

                        {job.apply_link && (
                            <div className="mt-4 border-t border-slate-800/80 pt-3">
                                <a
                                    href={job.apply_link}
                                    target="_blank"
                                    rel="noopener noreferrer"
                                    className="inline-flex items-center gap-1.5 rounded-lg bg-slate-800 px-3.5 py-1.5 text-xs font-semibold text-blue-300 transition hover:bg-blue-600 hover:text-white"
                                >
                                    Apply Now
                                    <ExternalLink size={13} />
                                </a>
                            </div>
                        )}
                    </div>
                ))}
            </div>
        </div>
    );
}