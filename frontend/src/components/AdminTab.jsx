import { useState } from "react";
import { Lock, Pencil, RefreshCw, Trash2 } from "lucide-react";
import { API, getAuthHeaders } from "../api/client";

const EMPTY_FORM = {
    company: "",
    role: "",
    skills_required: "",
    location: "Hyderabad",
    experience_required: "0-2 Years",
    salary: "6 LPA",
    description: "",
    apply_link: "https://www.linkedin.com/jobs/",
};

export default function AdminTab({ token, user, onRequireAuth, onHealthRefresh }) {
    const [search, setSearch] = useState("");
    const [jobs, setJobs] = useState([]);
    const [total, setTotal] = useState(0);
    const [editingId, setEditingId] = useState(null);
    const [rebuilding, setRebuilding] = useState(false);
    const [msg, setMsg] = useState("");
    const [jobForm, setJobForm] = useState(EMPTY_FORM);
    const [pendingSkills, setPendingSkills] = useState([]);

    const loadJobs = async (q = search) => {
        const res = await fetch(`${API}/jobs?search=${encodeURIComponent(q)}&limit=25`);
        const data = await res.json();
        setJobs(data.jobs || []);
        setTotal(data.total || 0);
    };

    const saveJob = async (e) => {
        e.preventDefault();
        const url = editingId !== null ? `${API}/jobs/${editingId}` : `${API}/jobs`;
        const method = editingId !== null ? "PUT" : "POST";
        const res = await fetch(url, {
            method,
            headers: getAuthHeaders(token, true),
            body: JSON.stringify(jobForm),
        });
        const data = await res.json().catch(() => ({}));
        if (!res.ok) {
            setMsg(data.detail || `Error (${res.status}): Admin sign-in required.`);
            if (res.status === 401) onRequireAuth();
            return;
        }
        setMsg(editingId !== null ? `Updated job #${editingId}.` : "Added new job.");
        setEditingId(null);
        setJobForm(EMPTY_FORM);
        loadJobs();
    };

    const removeJob = async (id) => {
        const res = await fetch(`${API}/jobs/${id}`, {
            method: "DELETE",
            headers: getAuthHeaders(token, false),
        });
        const data = await res.json().catch(() => ({}));
        if (!res.ok) {
            setMsg(data.detail || `Error (${res.status}): Admin sign-in required.`);
            if (res.status === 401) onRequireAuth();
            return;
        }
        setMsg(`Deleted job #${id}.`);
        loadJobs();
    };

    const triggerRebuild = async () => {
        setRebuilding(true);
        setMsg("Rebuilding FAISS index and Skill Graph...");
        try {
            const res = await fetch(`${API}/admin/rebuild-index`, {
                method: "POST",
                headers: getAuthHeaders(token, false),
            });
            const data = await res.json().catch(() => ({}));
            if (!res.ok) {
                setMsg(data.detail || `Error (${res.status}): Admin sign-in required.`);
                if (res.status === 401) onRequireAuth();
                return;
            }
            setMsg(`Index rebuilt: ${data.indexed_jobs} jobs indexed.`);
            onHealthRefresh();
        } finally {
            setRebuilding(false);
        }
    };

    const startEdit = (job) => {
        setEditingId(job.id);
        setJobForm({
            company: job.company || "",
            role: job.role || "",
            skills_required: job.skills_required || "",
            location: job.location || "",
            experience_required: job.experience_required || "",
            salary: job.salary || "",
            description: job.description || "",
            apply_link: job.apply_link || "",
        });
    };

    const loadPendingSkills = async () => {
        const res = await fetch(`${API}/admin/skills/pending`, {
            headers: getAuthHeaders(token, false),
        });
        if (!res.ok) return;
        const data = await res.json();
        setPendingSkills(data.pending_skills || []);
    };

    const decideSkill = async (skillName, decision) => {
        const res = await fetch(
            `${API}/admin/skills/${encodeURIComponent(skillName)}/decision`,
            {
                method: "POST",
                headers: getAuthHeaders(token, true),
                body: JSON.stringify({ decision }),
            }
        );
        if (!res.ok) {
            const data = await res.json().catch(() => ({}));
            setMsg(data.detail || "Could not update skill.");
            return;
        }
        setMsg(`Marked '${skillName}' as ${decision}.`);
        setPendingSkills((prev) => prev.filter((s) => s.name !== skillName));
    };

    return (
        <div className="space-y-6">
            {(!user || user.role !== "admin") && (
                <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-amber-500/40 bg-amber-500/10 p-4 text-sm text-amber-200">
                    <div className="flex items-center gap-2">
                        <Lock size={16} />
                        <span>
              {user
                  ? `Signed in as ${user.email} (${user.role}). Admin role is required to modify jobs or rebuild the index.`
                  : "Sign in as an Admin (e.g. admin@careerbridge.local) to add, edit, delete jobs, or rebuild the FAISS index."}
            </span>
                    </div>
                    <button
                        onClick={onRequireAuth}
                        className="rounded-lg bg-amber-500 px-3.5 py-1.5 text-xs font-semibold text-slate-950 hover:bg-amber-400"
                    >
                        Admin Sign In
                    </button>
                </div>
            )}

            <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-800 bg-slate-900 p-4">
                <div className="text-sm text-slate-300">
                    Total jobs in DB: <b className="text-white">{total}</b>
                    {msg && <span className="ml-3 text-emerald-400">{msg}</span>}
                </div>
                <div className="flex gap-2">
                    <button
                        onClick={() => loadJobs()}
                        className="rounded-lg bg-slate-800 px-3.5 py-2 text-xs font-semibold text-white hover:bg-slate-700"
                    >
                        Load / Refresh Jobs
                    </button>
                    <button
                        onClick={triggerRebuild}
                        disabled={rebuilding}
                        className="flex items-center gap-1.5 rounded-lg bg-emerald-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-emerald-500 disabled:opacity-50"
                    >
                        <RefreshCw size={14} className={rebuilding ? "animate-spin" : ""} />
                        {rebuilding ? "Rebuilding..." : "Rebuild FAISS Index"}
                    </button>
                </div>
            </div>

            <form onSubmit={saveJob} className="grid gap-3 rounded-xl border border-slate-800 bg-slate-900 p-5 md:grid-cols-2">
                <h3 className="md:col-span-2 text-sm font-semibold text-white">
                    {editingId !== null ? `Edit Job #${editingId}` : "Add New Job"}
                </h3>
                <input required value={jobForm.company} onChange={(e) => setJobForm({ ...jobForm, company: e.target.value })} placeholder="Company" className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white" />
                <input required value={jobForm.role} onChange={(e) => setJobForm({ ...jobForm, role: e.target.value })} placeholder="Role" className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white" />
                <input value={jobForm.skills_required} onChange={(e) => setJobForm({ ...jobForm, skills_required: e.target.value })} placeholder="Skills (comma separated)" className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white" />
                <input value={jobForm.location} onChange={(e) => setJobForm({ ...jobForm, location: e.target.value })} placeholder="Location" className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white" />
                <input value={jobForm.salary} onChange={(e) => setJobForm({ ...jobForm, salary: e.target.value })} placeholder="Salary" className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white" />
                <input value={jobForm.apply_link} onChange={(e) => setJobForm({ ...jobForm, apply_link: e.target.value })} placeholder="Apply Link" className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white" />
                <textarea rows={2} value={jobForm.description} onChange={(e) => setJobForm({ ...jobForm, description: e.target.value })} placeholder="Job Description" className="md:col-span-2 rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white" />
                <div className="md:col-span-2 flex gap-2">
                    <button type="submit" className="rounded-lg bg-blue-600 px-5 py-2 text-sm font-semibold text-white hover:bg-blue-500">
                        {editingId !== null ? "Update Job" : "Add Job"}
                    </button>
                    {editingId !== null && (
                        <button type="button" onClick={() => { setEditingId(null); setJobForm(EMPTY_FORM); }} className="rounded-lg bg-slate-800 px-4 py-2 text-sm text-slate-300 hover:bg-slate-700">
                            Cancel
                        </button>
                    )}
                </div>
            </form>

            <div className="space-y-3 rounded-xl border border-slate-800 bg-slate-900 p-5">
                <div className="flex gap-2">
                    <input
                        value={search}
                        onChange={(e) => setSearch(e.target.value)}
                        placeholder="Search by company, role, or location..."
                        className="flex-1 rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
                    />
                    <button onClick={() => loadJobs(search)} className="rounded-lg bg-slate-800 px-4 py-2 text-sm font-semibold text-white hover:bg-slate-700">
                        Search
                    </button>
                </div>

                {/* Pending Skills Approval Queue */}
                <div className="space-y-3 rounded-xl border border-slate-800 bg-slate-900 p-5">
                    <div className="flex items-center justify-between gap-2">
                        <div>
                            <h3 className="text-sm font-semibold text-white">
                                Pending Skills Queue ({pendingSkills.length})
                            </h3>
                            <p className="text-xs text-slate-400">
                                Approve new terms discovered from resumes/jobs so they enter the live Skill Graph &amp; parser.
                            </p>
                        </div>
                        <button
                            onClick={loadPendingSkills}
                            className="rounded-lg bg-slate-800 px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-700"
                        >
                            Load Pending
                        </button>
                    </div>

                    {pendingSkills.length > 0 && (
                        <div className="overflow-x-auto">
                            <table className="w-full text-left text-xs text-slate-300">
                                <thead className="border-b border-slate-800 text-slate-400">
                                <tr>
                                    <th className="py-2 pr-3">Term</th>
                                    <th className="py-2 pr-3">Source</th>
                                    <th className="py-2 pr-3">Seen</th>
                                    <th className="py-2 text-right">Action</th>
                                </tr>
                                </thead>
                                <tbody>
                                {pendingSkills.map((s) => (
                                    <tr key={s.name} className="border-b border-slate-800/60">
                                        <td className="py-2 pr-3 font-medium text-blue-300">{s.name}</td>
                                        <td className="py-2 pr-3">{s.source}</td>
                                        <td className="py-2 pr-3">{s.seen_count}</td>
                                        <td className="py-2 text-right space-x-2">
                                            <button
                                                onClick={() => decideSkill(s.name, "approved")}
                                                className="rounded bg-emerald-500/20 px-2.5 py-1 text-emerald-300 hover:bg-emerald-500/30"
                                            >
                                                Approve
                                            </button>
                                            <button
                                                onClick={() => decideSkill(s.name, "ignored")}
                                                className="rounded bg-rose-500/20 px-2.5 py-1 text-rose-300 hover:bg-rose-500/30"
                                            >
                                                Ignore
                                            </button>
                                        </td>
                                    </tr>
                                ))}
                                </tbody>
                            </table>
                        </div>
                    )}
                </div>

                <div className="overflow-x-auto">
                    <table className="w-full text-left text-xs text-slate-300">
                        <thead className="border-b border-slate-800 text-slate-400">
                        <tr>
                            <th className="py-2 pr-3">ID</th>
                            <th className="py-2 pr-3">Company</th>
                            <th className="py-2 pr-3">Role</th>
                            <th className="py-2 pr-3">Location</th>
                            <th className="py-2 pr-3">Source</th>
                            <th className="py-2 text-right">Actions</th>
                        </tr>
                        </thead>
                        <tbody>
                        {jobs.map((j) => (
                            <tr key={j.id} className="border-b border-slate-800/60">
                                <td className="py-2 pr-3">{j.id}</td>
                                <td className="py-2 pr-3 font-medium text-white">{j.company}</td>
                                <td className="py-2 pr-3">{j.role}</td>
                                <td className="py-2 pr-3">{j.location}</td>
                                <td className="py-2 pr-3">{j.source || "naukri"}</td>
                                <td className="py-2 text-right">
                                    <button onClick={() => startEdit(j)} className="mr-2 text-blue-400 hover:text-blue-300">
                                        <Pencil size={14} />
                                    </button>
                                    <button onClick={() => removeJob(j.id)} className="text-rose-400 hover:text-rose-300">
                                        <Trash2 size={14} />
                                    </button>
                                </td>
                            </tr>
                        ))}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    );
}