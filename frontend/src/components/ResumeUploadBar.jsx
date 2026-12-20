import { useState } from "react";
import { Upload, Sparkles, Download, Trash2, FileText } from "lucide-react";
import { API, getAuthHeaders } from "../api/client";

export default function ResumeUploadBar({
                                            token,
                                            user,
                                            onParsed,
                                            onResumeUpdated,
                                        }) {
    const [status, setStatus] = useState(null);
    const [uploading, setUploading] = useState(false);
    const [deleting, setDeleting] = useState(false);

    const hasSavedResume = Boolean(user?.resume_filename);

    const handleUpload = async (e) => {
        const file = e.target.files?.[0];
        if (!file) return;
        setUploading(true);
        setStatus(null);
        try {
            const formData = new FormData();
            formData.append("file", file);
            const res = await fetch(`${API}/resume/upload`, {
                method: "POST",
                headers: getAuthHeaders(token, false),
                body: formData,
            });
            const data = await res.json();
            if (!res.ok) {
                setStatus({ error: data.detail || "Upload failed." });
                return;
            }
            setStatus({
                filename: data.filename,
                skills: data.extracted_skills || [],
                saved: Boolean(data.saved_to_profile),
            });
            if (data.saved_to_profile && onResumeUpdated) {
                onResumeUpdated(data.filename);
            }
            onParsed(data);
        } catch {
            setStatus({ error: "Could not reach backend API." });
        } finally {
            setUploading(false);
            e.target.value = "";
        }
    };

    const handleDownload = async () => {
        setStatus(null);
        try {
            const res = await fetch(`${API}/auth/me/resume`, {
                headers: getAuthHeaders(token, false),
            });
            if (!res.ok) {
                const err = await res.json().catch(() => ({}));
                setStatus({ error: err.detail || "Could not download saved resume." });
                return;
            }
            const blob = await res.blob();
            const url = URL.createObjectURL(blob);
            const a = document.createElement("a");
            a.href = url;
            a.download = user.resume_filename || "resume.pdf";
            document.body.appendChild(a);
            a.click();
            a.remove();
            URL.revokeObjectURL(url);
        } catch {
            setStatus({ error: "Could not reach backend API." });
        }
    };

    const handleDelete = async () => {
        setDeleting(true);
        setStatus(null);
        try {
            const res = await fetch(`${API}/auth/me/resume`, {
                method: "DELETE",
                headers: getAuthHeaders(token, false),
            });
            if (!res.ok) {
                const err = await res.json().catch(() => ({}));
                setStatus({ error: err.detail || "Could not delete saved resume." });
                return;
            }
            if (onResumeUpdated) {
                onResumeUpdated("");
            }
            setStatus({ info: "Saved resume deleted from your profile." });
        } catch {
            setStatus({ error: "Could not reach backend API." });
        } finally {
            setDeleting(false);
        }
    };

    return (
        <div className="mx-auto mt-5 max-w-6xl px-6">
            <div className="rounded-xl border border-slate-800 bg-slate-900/80 px-5 py-4">
                <div className="flex flex-wrap items-center justify-between gap-4">
                    <div className="space-y-1">
                        <div className="flex items-center gap-2 text-sm font-semibold text-white">
                            <Sparkles size={15} className="text-blue-400" />
                            <span>Start with your resume</span>
                        </div>
                        <p className="text-xs text-slate-400">
                            Upload a PDF to extract your skills,{" "}
                            <b className="text-slate-200">instantly match jobs</b>, and pre-fill
                            your Skill Graph &amp; Assistant. You can tweak the extracted skills
                            afterward and re-run matching anytime.
                        </p>
                    </div>

                    <div className="flex flex-wrap items-center gap-2">
                        {hasSavedResume && (
                            <>
                <span className="flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-slate-300">
                  <FileText size={13} className="text-emerald-400" />
                  <span className="max-w-[160px] truncate">{user.resume_filename}</span>
                </span>
                                <button
                                    type="button"
                                    onClick={handleDownload}
                                    className="flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-xs font-medium text-slate-200 transition hover:bg-slate-700"
                                    title="Download your saved resume"
                                >
                                    <Download size={13} />
                                    Download
                                </button>
                                <button
                                    type="button"
                                    onClick={handleDelete}
                                    disabled={deleting}
                                    className="flex items-center gap-1.5 rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-xs font-medium text-rose-300 transition hover:bg-rose-500/20 disabled:opacity-50"
                                    title="Delete your saved resume"
                                >
                                    <Trash2 size={13} />
                                    {deleting ? "Deleting..." : "Delete"}
                                </button>
                            </>
                        )}

                        <label className="flex cursor-pointer items-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white transition hover:bg-blue-500">
                            <Upload size={14} />
                            {uploading
                                ? "Parsing & Matching..."
                                : hasSavedResume
                                    ? "Replace Resume (PDF)"
                                    : "Upload Resume (PDF)"}
                            <input
                                type="file"
                                accept=".pdf"
                                onChange={handleUpload}
                                className="hidden"
                                disabled={uploading}
                            />
                        </label>
                    </div>
                </div>

                {status?.error && (
                    <p className="mt-3 text-xs text-rose-400">{status.error}</p>
                )}

                {status?.info && (
                    <p className="mt-3 text-xs text-emerald-400">{status.info}</p>
                )}

                {status?.filename && !status.error && (
                    <div className="mt-3 flex flex-wrap items-center gap-1.5 border-t border-slate-800 pt-3 text-xs">
            <span className="mr-1 text-slate-400">
              Detected from <b className="text-white">{status.filename}</b>
                {status.saved ? " (saved to profile):" : ":"}
            </span>
                        {status.skills.length > 0 ? (
                            status.skills.map((s) => (
                                <span
                                    key={s}
                                    className="rounded-full bg-emerald-500/15 px-2.5 py-0.5 font-medium text-emerald-300"
                                >
                  {s}
                </span>
                            ))
                        ) : (
                            <span className="text-amber-300">
                No verified skills detected—try typing them manually below.
              </span>
                        )}
                    </div>
                )}
            </div>
        </div>
    );
}