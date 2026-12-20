import { useState } from "react";
import { API } from "../api/client";

export default function AssistantTab({ skillsInput }) {
    const [question, setQuestion] = useState("How can I prepare for a Senior Python or ML Engineer role?");
    const [reply, setReply] = useState(null);
    const [asking, setAsking] = useState(false);

    const runAssistant = async () => {
        if (!question.trim()) return;
        setAsking(true);
        try {
            const skills = skillsInput.split(",").map((s) => s.trim()).filter(Boolean);
            const res = await fetch(`${API}/assistant/ask`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ question, skills, top_k: 3 }),
            });
            setReply(await res.json());
        } finally {
            setAsking(false);
        }
    };

    return (
        <div className="space-y-6">
            <div className="flex gap-3 rounded-xl border border-slate-800 bg-slate-900 p-4">
                <input
                    value={question}
                    onChange={(e) => setQuestion(e.target.value)}
                    placeholder="Ask about interview prep, skill gaps, or role transitions..."
                    className="flex-1 rounded-lg border border-slate-700 bg-slate-950 px-4 py-2.5 text-sm text-white focus:border-blue-500 focus:outline-none"
                />
                <button
                    onClick={runAssistant}
                    disabled={asking}
                    className="rounded-lg bg-blue-600 px-6 py-2.5 text-sm font-semibold text-white hover:bg-blue-500 disabled:opacity-50"
                >
                    {asking ? "Thinking..." : "Ask Assistant"}
                </button>
            </div>

            {reply && (
                <div className="space-y-4">
                    <div className="rounded-xl border border-slate-800 bg-slate-900 p-5">
                        <div className="mb-2 flex items-center justify-between">
                            <h3 className="font-semibold text-white">CareerBridge XAI Response</h3>
                            <span className="rounded-full bg-slate-800 px-2.5 py-0.5 text-xs text-slate-400">
                {reply.mode}
              </span>
                        </div>
                        <p className="text-sm leading-relaxed text-slate-200">{reply.answer}</p>
                        {reply.suggested_adjacent_skills?.length > 0 && (
                            <div className="mt-4 flex flex-wrap gap-1.5">
                                <span className="mr-1 text-xs text-slate-400">Adjacent skills:</span>
                                {reply.suggested_adjacent_skills.map((s) => (
                                    <span key={s} className="rounded bg-blue-500/20 px-2 py-0.5 text-xs text-blue-300">
                    {s}
                  </span>
                                ))}
                            </div>
                        )}
                    </div>

                    {reply.sources?.length > 0 && (
                        <div className="grid gap-3 md:grid-cols-3">
                            {reply.sources.map((src) => (
                                <div key={src.job_id} className="rounded-xl border border-slate-800 bg-slate-900 p-4">
                                    <h4 className="text-sm font-semibold text-white">{src.role}</h4>
                                    <p className="text-xs text-slate-400">
                                        {src.company} · {src.location}
                                    </p>
                                    <div className="mt-3 space-y-1.5 text-xs">
                                        {src.matched_skills?.length > 0 && (
                                            <p className="text-emerald-400">✓ {src.matched_skills.join(", ")}</p>
                                        )}
                                        {src.missing_skills?.length > 0 && (
                                            <p className="text-rose-400">+ {src.missing_skills.join(", ")}</p>
                                        )}
                                    </div>
                                </div>
                            ))}
                        </div>
                    )}
                </div>
            )}
        </div>
    );
}