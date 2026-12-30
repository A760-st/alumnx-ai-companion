"use client";

import React, { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import {
  BarChart3,
  Bookmark,
  Briefcase,
  Compass,
  Copy,
  ExternalLink,
  FileText,
  Frown,
  LayoutDashboard,
  LogOut,
  Meh,
  MessageSquare,
  MessageSquarePlus,
  Paperclip,
  RefreshCw,
  Search,
  Send,
  Settings,
  Smile,
  Sparkles,
  Target,
  Trash2,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  AnalyticsSummary,
  api,
  Conversation,
  JobRecommendation,
  Message,
  SourceRef,
  TokenUsageSummary,
} from "@/lib/api";

type NavSection =
  | "overview"
  | "assistant"
  | "resumes"
  | "jobs"
  | "skills"
  | "roadmap"
  | "analytics"
  | "settings";

export default function DashboardPage() {
  const router = useRouter();
  const [section, setSection] = useState<NavSection>("assistant");
  const [userEmail, setUserEmail] = useState("User");
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [convSearch, setConvSearch] = useState("");
  const [activeConvId, setActiveConvId] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [chatInput, setChatInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [sources, setSources] = useState<SourceRef[]>([]);
  const [lastTokens, setLastTokens] = useState<TokenUsageSummary | null>(null);

  // Resume & Jobs state
  const [resumeId, setResumeId] = useState<string | null>(null);
  const [resumeFilename, setResumeFilename] = useState<string | null>(null);
  const [candidateProfile, setCandidateProfile] = useState<Record<string, unknown> | null>(null);
  const [editableSkills, setEditableSkills] = useState("");
  const [jobs, setJobs] = useState<JobRecommendation[]>([]);
  const [selectedJob, setSelectedJob] = useState<JobRecommendation | null>(null);
  const [savedJobs, setSavedJobs] = useState<JobRecommendation[]>([]);
  const [jobFilter, setJobFilter] = useState<"all" | "saved">("all");
  const [keywordQuery, setKeywordQuery] = useState("");
  const [mcpNotice, setMcpNotice] = useState<string | null>(null);
  const [roadmap, setRoadmap] = useState<
    { priority_skill: string; why_it_matters: string; learning_activity: string; practical_project: string; status: string }[]
  >([]);

  // Analytics & Health
  const [analytics, setAnalytics] = useState<AnalyticsSummary | null>(null);
  const [observability, setObservability] = useState<Record<string, unknown> | null>(null);
  const [health, setHealth] = useState<{
    status: string;
    database: string;
    gemini_configured: boolean;
    mcp_configured: boolean;
  } | null>(null);

  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const messagesEndRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    api.getMe().then((me) => setUserEmail(me.email)).catch(() => null);
    api.getConversations().then((list) => {
      setConversations(list);
      if (list.length > 0) {
        setActiveConvId(list[0].id);
        api.getMessages(list[0].id).then(setMessages).catch(() => setMessages([]));
      }
    }).catch(() => null);
    api.getHealth().then(setHealth).catch(() => null);
    api.getAnalytics().then(setAnalytics).catch(() => null);
    api.getObservability().then(setObservability).catch(() => null);
  }, []);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  async function selectConversation(id: string) {
    setActiveConvId(id);
    setSection("assistant");
    try {
      const msgs = await api.getMessages(id);
      setMessages(msgs);
    } catch {
      setMessages([]);
    }
  }

  async function handleSend(promptText?: string) {
    const text = (promptText ?? chatInput).trim();
    if (!text || loading) return;
    if (!promptText) setChatInput("");
    setLoading(true);
    try {
      const res = await api.sendMessage(text, activeConvId || undefined);
      if (!activeConvId) {
        setActiveConvId(res.conversation_id);
        api.getConversations().then(setConversations).catch(() => null);
      }
      setMessages((prev) => [...prev, res.user_message, res.assistant_message]);
      setSources(res.sources || []);
      setLastTokens(res.token_usage);
    } catch (err) {
      alert(err instanceof Error ? err.message : "Failed to send message");
    } finally {
      setLoading(false);
    }
  }

  async function handleResumeUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setLoading(true);
    setMcpNotice(null);
    try {
      const res = await api.uploadResume(file, activeConvId || undefined);
      setResumeId(res.resume_id);
      setResumeFilename(res.filename);
      setCandidateProfile(res.candidate_profile);
      const skills = (res.candidate_profile.skills as string[] | undefined) || [];
      setEditableSkills(skills.join(", "));
      setJobs(res.job_recommendations || []);
      if (res.job_recommendations?.length) setSelectedJob(res.job_recommendations[0]);
      if (res.mcp_error) setMcpNotice(res.mcp_error);
      setSection("resumes");
    } catch (err) {
      alert(err instanceof Error ? err.message : "Resume upload failed");
    } finally {
      setLoading(false);
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  }

  async function handleSaveProfile() {
    if (!resumeId) return;
    const skillsList = editableSkills.split(",").map((s) => s.trim()).filter(Boolean);
    try {
      await api.updateResumeProfile(resumeId, {
        candidate_name: String(candidateProfile?.candidate_name || ""),
        skills: skillsList,
        programming_languages: (candidateProfile?.programming_languages as string[]) || [],
        frameworks: (candidateProfile?.frameworks as string[]) || [],
        summary: String(candidateProfile?.summary || ""),
      });
      setCandidateProfile((prev) => (prev ? { ...prev, skills: skillsList } : prev));
      alert("Profile updated.");
    } catch (err) {
      alert(err instanceof Error ? err.message : "Failed to update profile");
    }
  }

  async function handleDeleteResume() {
    if (!resumeId) return;
    try {
      await api.deleteResume(resumeId);
      setResumeId(null);
      setResumeFilename(null);
      setCandidateProfile(null);
      setJobs([]);
      setSelectedJob(null);
    } catch (err) {
      alert(err instanceof Error ? err.message : "Failed to delete resume");
    }
  }

  async function handleKeywordSearch() {
    if (!keywordQuery.trim()) return;
    setLoading(true);
    setMcpNotice(null);
    try {
      const res = await api.searchJobsByKeyword(keywordQuery.trim());
      if (res.error) setMcpNotice(res.error);
      const mapped: JobRecommendation[] = (res.jobs || []).map((j, i) => ({
        id: String(j.id || i),
        job_title: String(j.title || j.job_title || "Role"),
        company: String(j.company || "Alumnx Partner"),
        job_url: String(j.url || j.job_url || "#"),
        match_score: 0,
        matching_skills: [],
        missing_skills: (j.skills as string[]) || [],
        reasoning: String(j.description || "Returned by Alumnx Jobs MCP keyword search.").slice(0, 240),
      }));
      setJobs(mapped);
      if (mapped.length > 0) setSelectedJob(mapped[0]);
    } catch (err) {
      setMcpNotice(err instanceof Error ? err.message : "Job search failed");
    } finally {
      setLoading(false);
    }
  }

  async function handleGenerateRoadmap(job: JobRecommendation) {
    try {
      const res = await api.generateCareerRoadmap(job.job_title, job.missing_skills || []);
      setRoadmap(res.roadmap);
      setSection("roadmap");
    } catch (err) {
      alert(err instanceof Error ? err.message : "Failed to generate roadmap");
    }
  }

  function handleLogout() {
    localStorage.removeItem("alumnx_token");
    localStorage.removeItem("alumnx_user_email");
    localStorage.removeItem("alumnx_user_name");
    router.push("/");
  }

  const navItems: { id: NavSection; label: string; icon: React.ComponentType<{ className?: string }> }[] = [
    { id: "overview", label: "Overview", icon: LayoutDashboard },
    { id: "assistant", label: "AI Assistant", icon: MessageSquare },
    { id: "resumes", label: "Resumes", icon: FileText },
    { id: "jobs", label: "Discover Jobs", icon: Briefcase },
    { id: "skills", label: "Skill Gap Analysis", icon: Target },
    { id: "roadmap", label: "Career Roadmap", icon: Compass },
    { id: "analytics", label: "Analytics", icon: BarChart3 },
    { id: "settings", label: "Settings", icon: Settings },
  ];

  const filteredConversations = conversations.filter((c) =>
    c.title.toLowerCase().includes(convSearch.toLowerCase())
  );
  const displayedJobs = jobFilter === "saved" ? savedJobs : jobs;

  return (
    <div className="flex h-screen w-full bg-[#FFFFFF] text-[#202124] overflow-hidden">
      <input
        ref={fileInputRef}
        type="file"
        accept=".pdf,.docx"
        onChange={handleResumeUpload}
        className="hidden"
      />

      {/* PANEL A — Slim Vertical Navigation Rail (~76px) */}
      <aside className="w-[76px] flex-shrink-0 bg-[#F7F7F7] border-r border-[#E7E7E7] flex flex-col items-center py-3 justify-between">
        <div className="flex flex-col items-center gap-2 w-full px-2">
          <div
            className="h-10 w-10 rounded-xl bg-[#20A66A] text-white flex items-center justify-center mb-2"
            title="Alumnx AI Companion"
          >
            <Sparkles className="h-5 w-5" />
          </div>
          {navItems.map((item) => {
            const active = section === item.id;
            return (
              <button
                key={item.id}
                onClick={() => setSection(item.id)}
                title={item.label}
                className={`h-10 w-10 rounded-xl flex items-center justify-center transition ${
                  active
                    ? "bg-[#E7F8EE] text-[#20A66A]"
                    : "text-[#667085] hover:bg-[#F3F5F4] hover:text-[#202124]"
                }`}
              >
                <item.icon className="h-5 w-5" />
              </button>
            );
          })}
        </div>

        <div className="flex flex-col items-center gap-2">
          <div
            title={userEmail}
            className="h-9 w-9 rounded-full bg-[#20A66A] text-white text-xs font-bold flex items-center justify-center uppercase"
          >
            {userEmail.slice(0, 2)}
          </div>
          <button
            onClick={handleLogout}
            title="Logout"
            className="h-9 w-9 rounded-xl text-[#667085] hover:bg-[#F3F5F4] hover:text-red-600 flex items-center justify-center"
          >
            <LogOut className="h-4 w-4" />
          </button>
        </div>
      </aside>

      {/* PANEL B — Secondary Navigation & Content List */}
      <section className="w-80 lg:w-[380px] flex-shrink-0 bg-[#FFFFFF] border-r border-[#E7E7E7] flex flex-col">
        <div className="h-14 px-4 border-b border-[#E7E7E7] flex items-center justify-between">
          <span className="font-bold text-base text-[#20A66A]">
            {navItems.find((n) => n.id === section)?.label}
          </span>
          {section === "assistant" && (
            <button
              onClick={() => {
                setActiveConvId(null);
                setMessages([]);
              }}
              title="New Conversation"
              className="h-8 w-8 rounded-lg bg-[#E7F8EE] text-[#20A66A] flex items-center justify-center hover:bg-[#d4f2e1]"
            >
              <MessageSquarePlus className="h-4 w-4" />
            </button>
          )}
          {section === "resumes" && (
            <button
              onClick={() => fileInputRef.current?.click()}
              className="px-3 py-1.5 rounded-lg bg-[#20A66A] text-white text-xs font-medium"
            >
              Upload
            </button>
          )}
        </div>

        {/* Panel B Content by Section */}
        {section === "assistant" && (
          <>
            <div className="p-3 border-b border-[#E7E7E7]">
              <div className="relative">
                <Search className="h-4 w-4 absolute left-3 top-2.5 text-[#667085]" />
                <input
                  value={convSearch}
                  onChange={(e) => setConvSearch(e.target.value)}
                  placeholder="Search or start a conversation"
                  className="w-full pl-9 pr-3 py-2 rounded-full bg-[#F7F7F7] text-xs focus:outline-none"
                />
              </div>
            </div>
            <div className="flex-1 overflow-y-auto divide-y divide-[#F3F5F4]">
              {filteredConversations.length === 0 ? (
                <div className="p-6 text-center text-xs text-[#667085]">No conversations yet.</div>
              ) : (
                filteredConversations.map((c) => (
                  <button
                    key={c.id}
                    onClick={() => selectConversation(c.id)}
                    className={`w-full text-left px-4 py-3 flex items-center justify-between transition ${
                      activeConvId === c.id ? "bg-[#E7F8EE]" : "hover:bg-[#F3F5F4]"
                    }`}
                  >
                    <div className="min-w-0 pr-2">
                      <div className="text-sm font-medium text-[#202124] truncate">{c.title}</div>
                      <div className="text-[11px] text-[#667085] mt-0.5">
                        {new Date(c.updated_at).toLocaleDateString()}
                      </div>
                    </div>
                  </button>
                ))
              )}
            </div>
          </>
        )}

        {section === "resumes" && (
          <div className="flex-1 overflow-y-auto p-3 space-y-2">
            {!resumeFilename ? (
              <div className="p-6 text-center text-xs text-[#667085]">
                No resumes uploaded yet. Click Upload above.
              </div>
            ) : (
              <div className="p-3 rounded-xl bg-[#E7F8EE] border border-[#20A66A]/30">
                <div className="text-sm font-semibold text-[#202124] truncate">{resumeFilename}</div>
                <div className="text-xs text-[#20A66A] mt-0.5">Processed · Active</div>
              </div>
            )}
          </div>
        )}

        {section === "jobs" && (
          <>
            <div className="p-3 border-b border-[#E7E7E7] space-y-2">
              <div className="flex gap-1.5">
                <input
                  value={keywordQuery}
                  onChange={(e) => setKeywordQuery(e.target.value)}
                  onKeyDown={(e) => e.key === "Enter" && handleKeywordSearch()}
                  placeholder="Search Alumnx Jobs..."
                  className="flex-1 px-3 py-2 rounded-full bg-[#F7F7F7] text-xs focus:outline-none"
                />
                <button
                  onClick={handleKeywordSearch}
                  className="px-3 py-1.5 rounded-full bg-[#20A66A] text-white text-xs font-medium"
                >
                  Go
                </button>
              </div>
              <div className="flex gap-2">
                <button
                  onClick={() => setJobFilter("all")}
                  className={`px-3 py-1 rounded-full text-xs font-medium ${
                    jobFilter === "all" ? "bg-[#E7F8EE] text-[#20A66A]" : "bg-[#F7F7F7] text-[#667085]"
                  }`}
                >
                  All ({jobs.length})
                </button>
                <button
                  onClick={() => setJobFilter("saved")}
                  className={`px-3 py-1 rounded-full text-xs font-medium ${
                    jobFilter === "saved" ? "bg-[#E7F8EE] text-[#20A66A]" : "bg-[#F7F7F7] text-[#667085]"
                  }`}
                >
                  Saved ({savedJobs.length})
                </button>
              </div>
            </div>
            <div className="flex-1 overflow-y-auto divide-y divide-[#F3F5F4]">
              {displayedJobs.length === 0 ? (
                <div className="p-6 text-center text-xs text-[#667085]">No jobs to display.</div>
              ) : (
                displayedJobs.map((job) => (
                  <button
                    key={job.id}
                    onClick={() => setSelectedJob(job)}
                    className={`w-full text-left px-4 py-3 transition ${
                      selectedJob?.id === job.id ? "bg-[#E7F8EE]" : "hover:bg-[#F3F5F4]"
                    }`}
                  >
                    <div className="text-sm font-medium text-[#202124] truncate">{job.job_title}</div>
                    <div className="text-xs text-[#667085] truncate">{job.company}</div>
                  </button>
                ))
              )}
            </div>
          </>
        )}

        {section !== "assistant" && section !== "resumes" && section !== "jobs" && (
          <div className="p-4 text-xs text-[#667085] space-y-2">
            <div className="font-medium text-[#202124]">Workspace Summary</div>
            <div>Conversations: {conversations.length}</div>
            <div>Active Resume: {resumeFilename || "None"}</div>
            <div>Saved Jobs: {savedJobs.length}</div>
          </div>
        )}
      </section>

      {/* PANEL C — Main Workspace */}
      <main className="flex-1 flex flex-col bg-[#F7F7F7] min-w-0">
        {section === "assistant" && (
          <>
            <header className="h-14 px-5 bg-[#FFFFFF] border-b border-[#E7E7E7] flex items-center justify-between">
              <div>
                <div className="text-sm font-semibold text-[#202124]">Alumnx AI Assistant</div>
                <div className="text-[11px] text-[#667085]">Grounded in Official Alumnx Knowledge Base</div>
              </div>
              {lastTokens && (
                <div className="text-xs text-[#667085]">
                  {lastTokens.total_tokens} tokens · ${lastTokens.estimated_cost_usd.toFixed(6)}
                </div>
              )}
            </header>

            <div className="flex-1 overflow-y-auto p-5 space-y-3">
              {messages.length === 0 ? (
                <div className="h-full flex flex-col items-center justify-center text-center max-w-md mx-auto space-y-3">
                  <div className="h-12 w-12 rounded-2xl bg-[#E7F8EE] text-[#20A66A] flex items-center justify-center">
                    <Sparkles className="h-6 w-6" />
                  </div>
                  <h2 className="text-lg font-semibold text-[#202124]">Your AI companion is ready.</h2>
                  <p className="text-xs text-[#667085]">
                    Ask about Alumnx, explore opportunities, or get help with your career journey.
                  </p>
                  <div className="flex flex-wrap justify-center gap-2 pt-2">
                    {[
                      "What programmes does Alumnx offer?",
                      "Who founded Alumnx AI Labs?",
                      "What is the AI FDE Accelerator?",
                    ].map((q) => (
                      <button
                        key={q}
                        onClick={() => handleSend(q)}
                        className="px-3 py-1.5 rounded-full bg-[#FFFFFF] border border-[#E7E7E7] text-xs hover:border-[#20A66A]"
                      >
                        {q}
                      </button>
                    ))}
                  </div>
                </div>
              ) : (
                messages.map((m) => (
                  <div key={m.id} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
                    <div
                      className={`max-w-[72%] rounded-xl px-4 py-2.5 text-sm shadow-xs ${
                        m.role === "user"
                          ? "bg-[#E7F8EE] text-[#202124]"
                          : "bg-[#FFFFFF] border border-[#E7E7E7] text-[#202124]"
                      }`}
                    >
                      <p className="whitespace-pre-wrap leading-relaxed">{m.content}</p>
                      <div className="mt-1.5 flex items-center justify-between gap-4 text-[10px] text-[#667085]">
                        <span>{new Date(m.created_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}</span>
                        {m.role === "assistant" && (
                          <div className="flex items-center gap-2">
                            <button onClick={() => navigator.clipboard.writeText(m.content)} title="Copy">
                              <Copy className="h-3 w-3 hover:text-[#20A66A]" />
                            </button>
                            {activeConvId && (
                              <>
                                <button onClick={() => api.submitFeedback(activeConvId, m.id, "happy")}>
                                  <Smile className="h-3 w-3 hover:text-[#20A66A]" />
                                </button>
                                <button onClick={() => api.submitFeedback(activeConvId, m.id, "neutral")}>
                                  <Meh className="h-3 w-3 hover:text-amber-500" />
                                </button>
                                <button onClick={() => api.submitFeedback(activeConvId, m.id, "not_happy")}>
                                  <Frown className="h-3 w-3 hover:text-red-500" />
                                </button>
                              </>
                            )}
                          </div>
                        )}
                      </div>
                    </div>
                  </div>
                ))
              )}
              {loading && <div className="text-xs text-[#20A66A] animate-pulse">Typing...</div>}
              <div ref={messagesEndRef} />
            </div>

            {sources.length > 0 && (
              <div className="px-4 py-2 bg-[#FFFFFF] border-t border-[#E7E7E7] text-[11px] text-[#667085] flex flex-wrap gap-2">
                <span className="font-semibold text-[#202124]">Sources:</span>
                {sources.map((s, i) => (
                  <span key={i} className="px-2 py-0.5 rounded bg-[#F7F7F7] border border-[#E7E7E7]">
                    {s.title} {s.section ? `· ${s.section}` : ""}
                  </span>
                ))}
              </div>
            )}

            <div className="p-3 bg-[#FFFFFF] border-t border-[#E7E7E7] flex items-center gap-2">
              <button
                onClick={() => fileInputRef.current?.click()}
                className="p-2.5 rounded-full hover:bg-[#F3F5F4] text-[#667085]"
                title="Upload Resume"
              >
                <Paperclip className="h-4 w-4" />
              </button>
              <input
                value={chatInput}
                onChange={(e) => setChatInput(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && !e.shiftKey) {
                    e.preventDefault();
                    handleSend();
                  }
                }}
                placeholder="Type a message"
                className="flex-1 px-4 py-2 rounded-full bg-[#F7F7F7] text-sm focus:outline-none"
              />
              <button
                onClick={() => handleSend()}
                disabled={loading}
                className="p-2.5 rounded-full bg-[#20A66A] text-white disabled:opacity-50"
              >
                <Send className="h-4 w-4" />
              </button>
            </div>
          </>
        )}

        {section === "overview" && (
          <div className="p-6 overflow-y-auto space-y-6">
            <h1 className="text-xl font-bold text-[#202124]">Workspace Overview</h1>
            <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
              <div className="p-4 rounded-xl bg-[#FFFFFF] border border-[#E7E7E7]">
                <div className="text-xs text-[#667085]">Conversations</div>
                <div className="text-2xl font-bold mt-1">{conversations.length}</div>
              </div>
              <div className="p-4 rounded-xl bg-[#FFFFFF] border border-[#E7E7E7]">
                <div className="text-xs text-[#667085]">Active Resume</div>
                <div className="text-sm font-semibold mt-2 truncate">{resumeFilename || "None"}</div>
              </div>
              <div className="p-4 rounded-xl bg-[#FFFFFF] border border-[#E7E7E7]">
                <div className="text-xs text-[#667085]">Saved Jobs</div>
                <div className="text-2xl font-bold text-[#20A66A] mt-1">{savedJobs.length}</div>
              </div>
              <div className="p-4 rounded-xl bg-[#FFFFFF] border border-[#E7E7E7]">
                <div className="text-xs text-[#667085]">Roadmap Goals</div>
                <div className="text-2xl font-bold mt-1">{roadmap.length}</div>
              </div>
            </div>
          </div>
        )}

        {section === "resumes" && (
          <div className="p-6 overflow-y-auto space-y-4">
            <h1 className="text-xl font-bold text-[#202124]">Resume Intelligence</h1>
            {!candidateProfile ? (
              <div className="p-8 rounded-xl bg-[#FFFFFF] border border-[#E7E7E7] text-center text-sm text-[#667085]">
                Upload a PDF or DOCX resume from the left panel to view and edit your profile.
              </div>
            ) : (
              <div className="p-5 rounded-xl bg-[#FFFFFF] border border-[#E7E7E7] space-y-4">
                <div className="flex items-center justify-between">
                  <div>
                    <div className="font-semibold">{resumeFilename}</div>
                    <div className="text-xs text-[#667085]">
                      Candidate: {String(candidateProfile.candidate_name || "N/A")}
                    </div>
                  </div>
                  <button
                    onClick={handleDeleteResume}
                    className="px-3 py-1.5 rounded-lg bg-red-50 text-red-600 text-xs font-medium flex items-center gap-1"
                  >
                    <Trash2 className="h-3.5 w-3.5" /> Delete
                  </button>
                </div>
                <div>
                  <label className="block text-xs font-medium text-[#667085] mb-1">
                    Skills (comma-separated)
                  </label>
                  <input
                    value={editableSkills}
                    onChange={(e) => setEditableSkills(e.target.value)}
                    className="w-full px-3 py-2 rounded-lg border border-[#E7E7E7] text-sm"
                  />
                </div>
                <button
                  onClick={handleSaveProfile}
                  className="px-4 py-2 rounded-lg bg-[#20A66A] text-white text-xs font-medium"
                >
                  Save Profile Changes
                </button>
              </div>
            )}
          </div>
        )}

        {section === "jobs" && (
          <div className="p-6 overflow-y-auto space-y-4">
            {mcpNotice && (
              <div className="p-3 rounded-xl bg-amber-50 border border-amber-200 text-amber-800 text-xs">
                {mcpNotice}
              </div>
            )}
            {!selectedJob ? (
              <div className="p-8 rounded-xl bg-[#FFFFFF] border border-[#E7E7E7] text-center text-sm text-[#667085]">
                Select a job from the list to view full details, match explanation, and application link.
              </div>
            ) : (
              <div className="p-6 rounded-xl bg-[#FFFFFF] border border-[#E7E7E7] space-y-4">
                <div className="flex items-start justify-between">
                  <div>
                    <h2 className="text-lg font-bold text-[#202124]">{selectedJob.job_title}</h2>
                    <div className="text-sm text-[#667085]">{selectedJob.company}</div>
                  </div>
                  <button
                    onClick={() => setSavedJobs((prev) => [...prev, selectedJob])}
                    className="px-3 py-1.5 rounded-lg bg-[#E7F8EE] text-[#20A66A] text-xs font-medium flex items-center gap-1"
                  >
                    <Bookmark className="h-3.5 w-3.5" /> Save
                  </button>
                </div>
                <p className="text-sm text-[#202124] leading-relaxed">{selectedJob.reasoning}</p>
                <div className="flex items-center gap-4 pt-2">
                  <a
                    href={selectedJob.job_url}
                    target="_blank"
                    rel="noreferrer"
                    className="px-4 py-2 rounded-lg bg-[#20A66A] text-white text-xs font-medium inline-flex items-center gap-1"
                  >
                    Apply Now <ExternalLink className="h-3.5 w-3.5" />
                  </a>
                  <button
                    onClick={() => handleGenerateRoadmap(selectedJob)}
                    className="text-xs font-semibold text-[#20A66A] hover:underline"
                  >
                    Generate Career Roadmap →
                  </button>
                </div>
              </div>
            )}
          </div>
        )}

        {section === "skills" && (
          <div className="p-6 overflow-y-auto space-y-4">
            <h1 className="text-xl font-bold text-[#202124]">Skill Gap Analysis</h1>
            <div className="p-5 rounded-xl bg-[#FFFFFF] border border-[#E7E7E7] text-sm text-[#667085]">
              {candidateProfile
                ? `Demonstrated skills: ${(candidateProfile.skills as string[] | undefined)?.join(", ") || "None"}`
                : "Upload a resume to analyze your skills."}
            </div>
          </div>
        )}

        {section === "roadmap" && (
          <div className="p-6 overflow-y-auto space-y-4">
            <h1 className="text-xl font-bold text-[#202124]">Career Roadmap</h1>
            {roadmap.length === 0 ? (
              <div className="p-8 rounded-xl bg-[#FFFFFF] border border-[#E7E7E7] text-center text-sm text-[#667085]">
                Select a job in Discover Jobs and click &ldquo;Generate Career Roadmap&rdquo;.
              </div>
            ) : (
              roadmap.map((step, i) => (
                <div key={i} className="p-4 rounded-xl bg-[#FFFFFF] border border-[#E7E7E7] space-y-1">
                  <div className="font-semibold text-sm">{step.priority_skill}</div>
                  <div className="text-xs text-[#667085]">{step.why_it_matters}</div>
                  <div className="text-xs text-[#202124]">Project: {step.practical_project}</div>
                </div>
              ))
            )}
          </div>
        )}

        {section === "analytics" && (
          <div className="p-6 overflow-y-auto space-y-5">
            <div className="flex items-center justify-between">
              <h1 className="text-xl font-bold text-[#202124]">Analytics & Observability</h1>
              <button
                onClick={() => {
                  api.getAnalytics().then(setAnalytics).catch(() => null);
                  api.getObservability().then(setObservability).catch(() => null);
                }}
                className="px-3 py-1.5 rounded-lg bg-[#FFFFFF] border border-[#E7E7E7] text-xs font-medium flex items-center gap-1"
              >
                <RefreshCw className="h-3.5 w-3.5" /> Refresh
              </button>
            </div>
            {!analytics ? (
              <div className="p-8 rounded-xl bg-[#FFFFFF] border border-[#E7E7E7] text-sm text-[#667085]">
                No analytics data available yet.
              </div>
            ) : (
              <>
                <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
                  <div className="p-4 rounded-xl bg-[#FFFFFF] border border-[#E7E7E7]">
                    <div className="text-xs text-[#667085]">Conversations</div>
                    <div className="text-2xl font-bold mt-1">{analytics.total_conversations}</div>
                  </div>
                  <div className="p-4 rounded-xl bg-[#FFFFFF] border border-[#E7E7E7]">
                    <div className="text-xs text-[#667085]">Messages</div>
                    <div className="text-2xl font-bold mt-1">{analytics.total_messages}</div>
                  </div>
                  <div className="p-4 rounded-xl bg-[#FFFFFF] border border-[#E7E7E7]">
                    <div className="text-xs text-[#667085]">Total Tokens</div>
                    <div className="text-2xl font-bold text-[#20A66A] mt-1">
                      {analytics.tokens.total_tokens}
                    </div>
                  </div>
                  <div className="p-4 rounded-xl bg-[#FFFFFF] border border-[#E7E7E7]">
                    <div className="text-xs text-[#667085]">Estimated Cost</div>
                    <div className="text-2xl font-bold mt-1">
                      ${analytics.tokens.estimated_cost_usd.toFixed(5)}
                    </div>
                  </div>
                </div>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="p-4 rounded-xl bg-[#FFFFFF] border border-[#E7E7E7]">
                    <h3 className="text-xs font-semibold mb-3">Human-Provided Feedback</h3>
                    <div className="h-48">
                      <ResponsiveContainer width="100%" height="100%">
                        <BarChart data={analytics.human_feedback_distribution}>
                          <CartesianGrid strokeDasharray="3 3" stroke="#E7E7E7" />
                          <XAxis dataKey="rating" />
                          <YAxis />
                          <Tooltip />
                          <Bar dataKey="count" fill="#20A66A" radius={[4, 4, 0, 0]} />
                        </BarChart>
                      </ResponsiveContainer>
                    </div>
                  </div>
                  <div className="p-4 rounded-xl bg-[#FFFFFF] border border-[#E7E7E7]">
                    <h3 className="text-xs font-semibold mb-3">AI-Inferred Sentiment</h3>
                    <div className="h-48">
                      <ResponsiveContainer width="100%" height="100%">
                        <BarChart data={analytics.ai_sentiment_distribution}>
                          <CartesianGrid strokeDasharray="3 3" stroke="#E7E7E7" />
                          <XAxis dataKey="sentiment" />
                          <YAxis />
                          <Tooltip />
                          <Bar dataKey="count" fill="#202124" radius={[4, 4, 0, 0]} />
                        </BarChart>
                      </ResponsiveContainer>
                    </div>
                  </div>
                </div>
                {observability && (
                  <div className="p-4 rounded-xl bg-[#FFFFFF] border border-[#E7E7E7] text-xs text-[#667085]">
                    Observability: {String(observability.total_logged_stages || 0)} logged stages ·{" "}
                    {String(observability.success_rate_pct || 0)}% success rate · Avg latency{" "}
                    {String(observability.avg_stage_latency_ms || 0)} ms
                  </div>
                )}
              </>
            )}
          </div>
        )}

        {section === "settings" && (
          <div className="p-6 overflow-y-auto space-y-4">
            <h1 className="text-xl font-bold text-[#202124]">Settings & Service Status</h1>
            <div className="p-5 rounded-xl bg-[#FFFFFF] border border-[#E7E7E7] space-y-2 text-sm max-w-md">
              <div>User: <strong>{userEmail}</strong></div>
              <div>Backend: <strong>{health?.status || "Unknown"}</strong></div>
              <div>Database: <strong>{health?.database || "Unknown"}</strong></div>
              <div>Gemini: <strong>{health?.gemini_configured ? "Connected" : "Not configured"}</strong></div>
              <div>Alumnx MCP: <strong>{health?.mcp_configured ? "Connected" : "Not configured"}</strong></div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
