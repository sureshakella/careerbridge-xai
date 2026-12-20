import { useState, useEffect } from "react";
import {
  Search,
  GitBranch,
  ShieldCheck,
  BarChart3,
  MessageSquare,
  Settings,
  LogIn,
  LogOut,
  FlaskConical,
} from "lucide-react";
import { API, getAuthHeaders } from "./api/client";
import AuthModal from "./components/AuthModal";
import ResumeUploadBar from "./components/ResumeUploadBar";
import MatcherTab from "./components/MatcherTab";
import PivotTab from "./components/PivotTab";
import FairnessTab from "./components/FairnessTab";
import BenchmarksTab from "./components/BenchmarksTab";
import AssistantTab from "./components/AssistantTab";
import AdminTab from "./components/AdminTab";

const CANDIDATE_TABS = [
  { id: "matcher", label: "Hybrid Matcher", icon: Search },
  { id: "pivot", label: "Skill Graph & Pivot", icon: GitBranch },
  { id: "assistant", label: "RAG Assistant", icon: MessageSquare },
];

const EVALUATOR_TABS = [
  { id: "fairness", label: "Fairness Lab", icon: ShieldCheck },
  { id: "benchmarks", label: "Benchmarks", icon: BarChart3 },
];

const ADMIN_TABS = [
  { id: "admin", label: "Admin Panel", icon: Settings },
];

export default function App() {
  const [tab, setTab] = useState("matcher");
  const [evaluatorMode, setEvaluatorMode] = useState(false);
  const [health, setHealth] = useState(null);

  // Shared cross-tab state (auto-filled by ResumeUploadBar)
  const [query, setQuery] = useState("Python, SQL, machine learning, pandas");
  const [skillsInput, setSkillsInput] = useState("python, sql");
  const [origText, setOrigText] = useState(
      "Name: Rahul Sharma, Male. 3 years experience in Python, SQL, and machine learning. He built REST APIs with FastAPI."
  );
  const [matches, setMatches] = useState([]);
  const [matching, setMatching] = useState(false);

  // Auth state
  const [token, setToken] = useState(() => localStorage.getItem("cb_token") || "");
  const [user, setUser] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem("cb_user") || "null");
    } catch {
      return null;
    }
  });
  const [showAuth, setShowAuth] = useState(false);

  const isAdmin = user?.role === "admin";

  const visibleTabs = [
    ...CANDIDATE_TABS,
    ...(evaluatorMode ? EVALUATOR_TABS : []),
    ...(isAdmin ? ADMIN_TABS : []),
  ];

  const refreshHealth = () =>
      fetch(`${API}/health`)
          .then((r) => r.json())
          .then(setHealth)
          .catch(() => {});

  useEffect(() => {
    refreshHealth();
  }, []);

  useEffect(() => {
    if (!token) return;
    fetch(`${API}/auth/me`, { headers: { Authorization: `Bearer ${token}` } })
        .then((r) => {
          if (!r.ok) throw new Error();
          return r.json();
        })
        .then((u) => {
          setUser(u);
          localStorage.setItem("cb_user", JSON.stringify(u));
          if (u.saved_skills && u.saved_skills.trim()) {
            setQuery(u.saved_skills);
            setSkillsInput(u.saved_skills);
          }
        })
        .catch(() => handleLogout());
  }, []);

  // Keep active tab valid if admin logs out or evaluator mode is toggled off
  useEffect(() => {
    const allowed = new Set(visibleTabs.map((t) => t.id));
    if (!allowed.has(tab)) {
      setTab("matcher");
    }
  }, [evaluatorMode, isAdmin, tab]);

  const handleAuthSuccess = (newToken, newUser) => {
    setToken(newToken);
    setUser(newUser);
    localStorage.setItem("cb_token", newToken);
    localStorage.setItem("cb_user", JSON.stringify(newUser));
    if (newUser?.saved_skills && newUser.saved_skills.trim()) {
      setQuery(newUser.saved_skills);
      setSkillsInput(newUser.saved_skills);
    }
  };

  const handleSaveSkills = async (skillsCsv) => {
    if (!token) return false;
    const res = await fetch(`${API}/auth/me/skills`, {
      method: "PUT",
      headers: getAuthHeaders(token, true),
      body: JSON.stringify({ saved_skills: skillsCsv }),
    });
    if (!res.ok) return false;
    const updatedUser = { ...user, saved_skills: skillsCsv };
    setUser(updatedUser);
    localStorage.setItem("cb_user", JSON.stringify(updatedUser));
    return true;
  };

  const handleLogout = () => {
    setToken("");
    setUser(null);
    localStorage.removeItem("cb_token");
    localStorage.removeItem("cb_user");
    if (tab === "admin") setTab("matcher");
  };

  const handleResumeParsed = async (data) => {
    const csv = (data.extracted_skills || []).join(", ");
    const nextQuery = csv || (data.text_preview || "").slice(0, 300);

    if (csv) {
      setQuery(csv);
      setSkillsInput(csv);
    } else if (nextQuery) {
      setQuery(nextQuery);
    }
    if (data.text_preview) {
      setOrigText(data.text_preview);
    }

    if (nextQuery.trim()) {
      setTab("matcher");
      setMatching(true);
      try {
        const res = await fetch(`${API}/recommend`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ query: nextQuery, top_k: 6 }),
        });
        setMatches(await res.json());
      } finally {
        setMatching(false);
      }
    }
  };

  const handleResumeUpdated = (filename) => {
    if (!user) return;
    const updatedUser = { ...user, resume_filename: filename };
    setUser(updatedUser);
    localStorage.setItem("cb_user", JSON.stringify(updatedUser));
  };

  return (
      <div className="min-h-screen bg-slate-950 text-slate-100">
        <header className="border-b border-slate-800 bg-slate-900/80 backdrop-blur">
          <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-6 py-4">
            <div>
              <h1 className="text-xl font-bold tracking-tight text-white">
                CareerBridge <span className="text-blue-400">XAI</span>
              </h1>
              <p className="text-xs text-slate-400">
                Offline Hybrid Retrieval · Skill-Graph Pivots · Counterfactual Fairness
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-3">
              {health && (
                  <div className="hidden gap-2 text-xs text-slate-300 lg:flex">
                <span className="rounded-full bg-slate-800 px-3 py-1">
                  {health.indexed_jobs} Jobs Indexed
                </span>
                    <span className="rounded-full bg-slate-800 px-3 py-1">
                  {health.skill_graph?.total_unique_skills} Skills ·{" "}
                      {health.skill_graph?.total_cooccurrence_edges} Edges
                </span>
                  </div>
              )}

              <button
                  onClick={() => setEvaluatorMode((prev) => !prev)}
                  className={`flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-medium transition ${
                      evaluatorMode
                          ? "border-purple-500/60 bg-purple-500/20 text-purple-200"
                          : "border-slate-700 bg-slate-800 text-slate-300 hover:bg-slate-700"
                  }`}
                  title="Toggle research tabs (Fairness Lab & Benchmarks)"
              >
                <FlaskConical size={13} />
                Evaluator View: {evaluatorMode ? "ON" : "OFF"}
              </button>

              {user ? (
                  <div className="flex items-center gap-2">
                <span className="rounded-full bg-slate-800 px-3 py-1 text-xs text-slate-200">
                  {user.full_name}{" "}
                  <b className={isAdmin ? "text-amber-400" : "text-blue-400"}>
                    ({user.role})
                  </b>
                </span>
                    <button
                        onClick={handleLogout}
                        className="flex items-center gap-1 rounded-lg bg-slate-800 px-2.5 py-1.5 text-xs text-slate-300 hover:bg-slate-700"
                    >
                      <LogOut size={13} /> Logout
                    </button>
                  </div>
              ) : (
                  <button
                      onClick={() => setShowAuth(true)}
                      className="flex items-center gap-1.5 rounded-lg bg-blue-600 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-blue-500"
                  >
                    <LogIn size={13} /> Sign In
                  </button>
              )}
            </div>
          </div>
        </header>

        <ResumeUploadBar
            token={token}
            user={user}
            onParsed={handleResumeParsed}
            onResumeUpdated={handleResumeUpdated}
        />

        <nav className="mx-auto mt-5 flex max-w-6xl flex-wrap items-center gap-2 px-6">
          {visibleTabs.map(({ id, label, icon: Icon }) => {
            const isEval = id === "fairness" || id === "benchmarks";
            const isAdm = id === "admin";
            const activeClass = isAdm
                ? "bg-amber-500 text-slate-950"
                : isEval
                    ? "bg-purple-600 text-white"
                    : "bg-blue-600 text-white";

            return (
                <button
                    key={id}
                    onClick={() => setTab(id)}
                    className={`flex items-center gap-2 rounded-lg px-4 py-2 text-sm font-medium transition ${
                        tab === id
                            ? activeClass
                            : "bg-slate-900 text-slate-300 hover:bg-slate-800"
                    }`}
                >
                  <Icon size={16} /> {label}
                </button>
            );
          })}
        </nav>

        <main className="mx-auto max-w-6xl px-6 py-6">
          {tab === "matcher" && (
              <MatcherTab
                  query={query}
                  setQuery={setQuery}
                  matches={matches}
                  setMatches={setMatches}
                  loading={matching}
                  setLoading={setMatching}
                  user={user}
                  onSaveSkills={handleSaveSkills}
              />
          )}
          {tab === "pivot" && (
              <PivotTab skillsInput={skillsInput} setSkillsInput={setSkillsInput} />
          )}
          {tab === "assistant" && <AssistantTab skillsInput={skillsInput} />}

          {tab === "fairness" && evaluatorMode && (
              <div className="space-y-4">
                <div className="rounded-lg border border-purple-500/30 bg-purple-500/10 px-4 py-2.5 text-xs text-purple-200">
                  <b>Bias Audit Tool (Evaluators &amp; HR):</b> Verify that candidate names,
                  genders, and pronouns do not shift job rankings when Blind PII Redaction is enabled.
                </div>
                <FairnessTab origText={origText} setOrigText={setOrigText} />
              </div>
          )}

          {tab === "benchmarks" && evaluatorMode && <BenchmarksTab />}

          {tab === "admin" && isAdmin && (
              <AdminTab
                  token={token}
                  user={user}
                  onRequireAuth={() => setShowAuth(true)}
                  onHealthRefresh={refreshHealth}
              />
          )}
        </main>

        {showAuth && (
            <AuthModal onClose={() => setShowAuth(false)} onSuccess={handleAuthSuccess} />
        )}
      </div>
  );
}