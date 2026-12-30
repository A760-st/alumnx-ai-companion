"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import {
  ArrowRight,
  BarChart3,
  Briefcase,
  CheckCircle2,
  Compass,
  FileText,
  Layers,
  MessageSquare,
  ShieldCheck,
  Sparkles,
  Target,
  X,
} from "lucide-react";
import { api } from "@/lib/api";

export default function LandingPage() {
  const router = useRouter();
  const [authOpen, setAuthOpen] = useState(false);
  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [authLoading, setAuthLoading] = useState(false);
  const [authError, setAuthError] = useState<string | null>(null);

  async function handleSignIn(e: React.FormEvent) {
    e.preventDefault();
    if (!email.trim()) return;
    setAuthLoading(true);
    setAuthError(null);
    try {
      const res = await api.login(email.trim(), fullName.trim() || undefined);
      localStorage.setItem("alumnx_token", res.access_token);
      localStorage.setItem("alumnx_user_email", res.email);
      localStorage.setItem("alumnx_user_name", res.full_name || res.email);
      router.push("/dashboard");
    } catch (err) {
      setAuthError(err instanceof Error ? err.message : "Authentication failed");
    } finally {
      setAuthLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-[#F7F8FC] text-[#172033] font-sans">
      {/* Sticky Navigation */}
      <header className="sticky top-0 z-40 bg-white/85 backdrop-blur-md border-b border-slate-200/80">
        <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="h-9 w-9 rounded-xl bg-[#5267E8] flex items-center justify-center text-white shadow-sm">
              <Sparkles className="h-5 w-5" />
            </div>
            <span className="font-bold text-lg tracking-tight text-[#101828]">
              Alumnx AI Companion
            </span>
          </div>

          <nav className="hidden md:flex items-center gap-8 text-sm font-medium text-[#667085]">
            <a href="#features" className="hover:text-[#101828] transition">Features</a>
            <a href="#how-it-works" className="hover:text-[#101828] transition">How it works</a>
            <a href="#capabilities" className="hover:text-[#101828] transition">AI Capabilities</a>
          </nav>

          <div className="flex items-center gap-3">
            <button
              onClick={() => setAuthOpen(true)}
              className="px-4 py-2 text-sm font-medium text-[#101828] hover:text-[#5267E8] transition"
            >
              Sign in
            </button>
            <button
              onClick={() => setAuthOpen(true)}
              className="px-4 py-2 rounded-xl bg-[#5267E8] hover:bg-[#4155d4] text-white text-sm font-semibold shadow-sm transition flex items-center gap-1.5"
            >
              Get Started <ArrowRight className="h-4 w-4" />
            </button>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="max-w-7xl mx-auto px-6 pt-16 pb-24 grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
        <div className="lg:col-span-6 space-y-6">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-[#EDEFFF] text-[#5267E8] text-xs font-semibold">
            <Sparkles className="h-3.5 w-3.5" />
            AI-Powered Career & Knowledge Platform
          </div>
          <h1 className="text-4xl sm:text-5xl font-bold tracking-tight text-[#101828] leading-[1.12]">
            Your Career Journey. Powered by Intelligence.
          </h1>
          <p className="text-lg text-[#667085] leading-relaxed max-w-xl">
            Discover opportunities, understand your strengths, improve your resume, and build a career roadmap with an AI companion that understands your goals.
          </p>
          <div className="flex flex-wrap items-center gap-4 pt-2">
            <button
              onClick={() => setAuthOpen(true)}
              className="px-6 py-3.5 rounded-xl bg-[#5267E8] hover:bg-[#4155d4] text-white font-semibold shadow-md transition flex items-center gap-2"
            >
              Get Started <ArrowRight className="h-4 w-4" />
            </button>
            <a
              href="#features"
              className="px-6 py-3.5 rounded-xl bg-white border border-slate-200 hover:border-[#5267E8] text-[#101828] font-semibold transition"
            >
              Explore Features
            </a>
          </div>
        </div>

        {/* Illustrative Product Preview */}
        <div className="lg:col-span-6">
          <div className="rounded-2xl bg-white border border-slate-200/90 shadow-xl p-6 space-y-4">
            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <div className="flex items-center gap-2">
                <span className="h-2.5 w-2.5 rounded-full bg-[#5267E8]" />
                <span className="text-sm font-semibold text-[#101828]">
                  Alumnx AI Workspace Preview
                </span>
              </div>
              <span className="text-[11px] px-2.5 py-0.5 rounded-full bg-[#EDEFFF] text-[#5267E8] font-medium">
                Illustrative Preview
              </span>
            </div>

            <div className="p-4 rounded-xl bg-[#F7F8FC] border border-slate-200/70 space-y-2">
              <div className="text-xs font-semibold text-[#5267E8]">AI Knowledge Assistant</div>
              <p className="text-sm text-[#172033]">
                Ask grounded questions about Alumnx AI Labs programmes, cohorts, and mentorship with verified Knowledge Base citations.
              </p>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div className="p-3.5 rounded-xl bg-[#F7F8FC] border border-slate-200/70">
                <div className="text-xs text-[#667085]">Resume Intelligence</div>
                <div className="text-sm font-semibold text-[#101828] mt-1">
                  Structured Profile & Gaps
                </div>
              </div>
              <div className="p-3.5 rounded-xl bg-[#F7F8FC] border border-slate-200/70">
                <div className="text-xs text-[#667085]">Alumnx Jobs MCP</div>
                <div className="text-sm font-semibold text-[#101828] mt-1">
                  Explainable Role Matching
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section id="features" className="bg-white py-20 border-y border-slate-200/80">
        <div className="max-w-7xl mx-auto px-6">
          <div className="text-center max-w-2xl mx-auto mb-14">
            <h2 className="text-3xl font-bold text-[#101828]">
              Everything you need to navigate your AI career
            </h2>
            <p className="text-[#667085] mt-3">
              Built on grounded Knowledge Base retrieval, real job-portal integration, and transparent AI analytics.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {[
              {
                icon: MessageSquare,
                title: "AI Knowledge Assistant",
                desc: "Ask questions about Alumnx programmes and opportunities, grounded in the official Knowledge Base with real citations.",
              },
              {
                icon: FileText,
                title: "Smart Resume Intelligence",
                desc: "Upload PDF or DOCX resumes, extract structured skills and experience, and get actionable improvement feedback.",
              },
              {
                icon: Briefcase,
                title: "Intelligent Job Discovery",
                desc: "Discover actual opportunities through Alumnx Jobs MCP, ranked against your profile with clear match explanations.",
              },
              {
                icon: Target,
                title: "Career Gap Analysis",
                desc: "Understand required skills for a role, identify missing evidence, and prioritize what to learn next.",
              },
              {
                icon: Compass,
                title: "Personalized Career Roadmap",
                desc: "Generate practical learning plans with hands-on projects and track your completion progress.",
              },
              {
                icon: BarChart3,
                title: "AI-Powered Analytics",
                desc: "Monitor conversations, human feedback, AI-inferred sentiment, token usage, and service observability.",
              },
            ].map((f) => (
              <div
                key={f.title}
                className="p-6 rounded-2xl bg-[#F7F8FC] border border-slate-200/80 hover:border-[#5267E8]/50 transition"
              >
                <div className="h-10 w-10 rounded-xl bg-[#EDEFFF] text-[#5267E8] flex items-center justify-center mb-4">
                  <f.icon className="h-5 w-5" />
                </div>
                <h3 className="font-semibold text-lg text-[#101828]">{f.title}</h3>
                <p className="text-sm text-[#667085] mt-2 leading-relaxed">{f.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* How It Works */}
      <section id="how-it-works" className="max-w-7xl mx-auto px-6 py-20">
        <div className="text-center max-w-2xl mx-auto mb-14">
          <h2 className="text-3xl font-bold text-[#101828]">How it works</h2>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
          {[
            {
              step: "01",
              title: "Discover yourself",
              desc: "Upload your resume and understand your extracted skills, experience, and strengths.",
            },
            {
              step: "02",
              title: "Explore opportunities",
              desc: "Search real Alumnx job openings and understand your suitability with explainable matching.",
            },
            {
              step: "03",
              title: "Grow intelligently",
              desc: "Follow a personalized career roadmap to close skill gaps and track your readiness.",
            },
          ].map((item) => (
            <div key={item.step} className="p-6 rounded-2xl bg-white border border-slate-200 shadow-sm">
              <span className="text-xs font-bold text-[#5267E8] bg-[#EDEFFF] px-2.5 py-1 rounded-full">
                STEP {item.step}
              </span>
              <h3 className="text-xl font-semibold text-[#101828] mt-4">{item.title}</h3>
              <p className="text-sm text-[#667085] mt-2 leading-relaxed">{item.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* AI Capabilities */}
      <section id="capabilities" className="bg-[#101828] text-white py-20">
        <div className="max-w-7xl mx-auto px-6">
          <div className="max-w-2xl mb-12">
            <h2 className="text-3xl font-bold">Built with production AI engineering</h2>
            <p className="text-slate-300 mt-3">
              Every workflow is backed by deterministic orchestration, strict grounding, and real-time observability.
            </p>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
            {[
              "Retrieval-Augmented Generation (RAG)",
              "Structured Resume Intelligence",
              "Unified AI Intent Orchestration",
              "Official Alumnx Jobs MCP Integration",
              "Explainable Skill-Gap Analysis",
              "End-to-End Token & Cost Observability",
            ].map((cap) => (
              <div key={cap} className="p-5 rounded-xl bg-white/5 border border-white/10 flex items-center gap-3">
                <CheckCircle2 className="h-5 w-5 text-[#5267E8] flex-shrink-0" />
                <span className="text-sm font-medium">{cap}</span>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Final CTA & Footer */}
      <section className="max-w-5xl mx-auto px-6 py-20 text-center space-y-6">
        <h2 className="text-3xl sm:text-4xl font-bold text-[#101828]">
          Your next opportunity starts with understanding your potential.
        </h2>
        <button
          onClick={() => setAuthOpen(true)}
          className="px-7 py-3.5 rounded-xl bg-[#5267E8] hover:bg-[#4155d4] text-white font-semibold shadow-md transition inline-flex items-center gap-2"
        >
          Get Started <ArrowRight className="h-4 w-4" />
        </button>
      </section>

      <footer className="border-t border-slate-200 bg-white py-8">
        <div className="max-w-7xl mx-auto px-6 flex flex-col sm:flex-row items-center justify-between gap-4 text-sm text-[#667085]">
          <div className="flex items-center gap-2 font-semibold text-[#101828]">
            <Layers className="h-4 w-4 text-[#5267E8]" />
            Alumnx AI Companion
          </div>
          <div>Built for the Alumnx AI FDE Talent Hunt · support@alumnx.com</div>
        </div>
      </footer>

      {/* Sign In / Get Started Modal */}
      {authOpen && (
        <div className="fixed inset-0 z-50 bg-black/40 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 shadow-2xl border border-slate-200 space-y-5">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <ShieldCheck className="h-5 w-5 text-[#5267E8]" />
                <h3 className="text-lg font-bold text-[#101828]">Sign in to Alumnx AI</h3>
              </div>
              <button onClick={() => setAuthOpen(false)} className="text-slate-400 hover:text-slate-600">
                <X className="h-5 w-5" />
              </button>
            </div>
            <form onSubmit={handleSignIn} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-[#667085] mb-1">Full Name</label>
                <input
                  type="text"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Adithya S Nayak"
                  className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 text-sm focus:outline-none focus:border-[#5267E8]"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-[#667085] mb-1">Email Address</label>
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@example.com"
                  className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 text-sm focus:outline-none focus:border-[#5267E8]"
                />
              </div>
              {authError && (
                <div className="text-xs text-red-600 bg-red-50 p-2.5 rounded-lg">{authError}</div>
              )}
              <button
                type="submit"
                disabled={authLoading}
                className="w-full py-2.5 rounded-xl bg-[#5267E8] hover:bg-[#4155d4] text-white font-semibold text-sm transition disabled:opacity-50"
              >
                {authLoading ? "Signing in..." : "Continue to Dashboard"}
              </button>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
