import { useState } from "react";
import { API } from "../api/client";

export default function AuthModal({ onClose, onSuccess }) {
    const [mode, setMode] = useState("login");
    const [form, setForm] = useState({ email: "", full_name: "", password: "" });
    const [error, setError] = useState("");
    const [loading, setLoading] = useState(false);

    const handleSubmit = async (e) => {
        e.preventDefault();
        setError("");
        setLoading(true);
        try {
            const endpoint = mode === "login" ? "/auth/login" : "/auth/register";
            const payload =
                mode === "login" ? { email: form.email, password: form.password } : form;
            const res = await fetch(`${API}${endpoint}`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(payload),
            });
            const data = await res.json();
            if (!res.ok) {
                setError(data.detail || "Authentication failed.");
                return;
            }
            onSuccess(data.access_token, data.user);
            onClose();
        } catch {
            setError("Could not reach authentication server.");
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm">
            <div className="w-full max-w-md rounded-2xl border border-slate-800 bg-slate-900 p-6 shadow-2xl">
                <div className="mb-4 flex items-center justify-between">
                    <h2 className="text-lg font-bold text-white">
                        {mode === "login" ? "Sign In to CareerBridge" : "Create Account"}
                    </h2>
                    <button onClick={onClose} className="text-xs text-slate-400 hover:text-white">
                        ✕ Close
                    </button>
                </div>

                <div className="mb-4 flex rounded-lg bg-slate-950 p-1 text-xs">
                    {["login", "register"].map((m) => (
                        <button
                            key={m}
                            type="button"
                            onClick={() => { setMode(m); setError(""); }}
                            className={`flex-1 rounded-md py-1.5 font-semibold capitalize ${
                                mode === m ? "bg-blue-600 text-white" : "text-slate-400"
                            }`}
                        >
                            {m}
                        </button>
                    ))}
                </div>

                {error && (
                    <div className="mb-3 rounded-lg bg-rose-500/20 px-3 py-2 text-xs text-rose-300">
                        {error}
                    </div>
                )}

                <form onSubmit={handleSubmit} className="space-y-3">
                    {mode === "register" && (
                        <input
                            required
                            value={form.full_name}
                            onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                            placeholder="Full Name"
                            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-sm text-white"
                        />
                    )}
                    <input
                        required
                        type="email"
                        value={form.email}
                        onChange={(e) => setForm({ ...form, email: e.target.value })}
                        placeholder="Email address"
                        className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-sm text-white"
                    />
                    <input
                        required
                        type="password"
                        value={form.password}
                        onChange={(e) => setForm({ ...form, password: e.target.value })}
                        placeholder="Password"
                        className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-sm text-white"
                    />
                    <button
                        type="submit"
                        disabled={loading}
                        className="w-full rounded-lg bg-blue-600 py-2.5 text-sm font-semibold text-white hover:bg-blue-500 disabled:opacity-50"
                    >
                        {loading ? "Please wait..." : mode === "login" ? "Sign In" : "Create Account"}
                    </button>
                </form>

                {mode === "login" && (
                    <p className="mt-4 text-center text-xs text-slate-500">
                        Local Admin default: <code className="text-slate-300">admin@careerbridge.local</code> /{" "}
                        <code className="text-slate-300">admin123</code>
                    </p>
                )}
            </div>
        </div>
    );
}