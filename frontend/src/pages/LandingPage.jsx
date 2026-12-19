import { useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  BarChart3,
  Check,
  Clock,
  Copy,
  Database,
  ExternalLink,
  Layers,
  Lock,
  QrCode,
  ShieldCheck,
  Sparkles,
  Zap,
} from "lucide-react";
import { Navbar } from "../components/Navbar";
import { QRCodeModal } from "../components/QRCodeModal";
import { useAuth } from "../context/AuthContext";
import { useCopy } from "../hooks/useCopy";
import { getApiErrorMessage } from "../services/api";
import { urlService } from "../services/urlService";
import { isValidAlias, isValidHttpUrl } from "../utils/validators";

const FEATURES = [
  {
    icon: Zap,
    title: "Redis-Cached Redirects",
    description:
      "Read-through Redis caching with TTL capped by link expiration and negative caching against DB penetration bursts.",
  },
  {
    icon: BarChart3,
    title: "Real-Time Click Analytics",
    description:
      "Privacy-conscious unique visitor estimates, referrers, device & browser breakdowns, and daily/weekly/monthly trend charts.",
  },
  {
    icon: Sparkles,
    title: "Custom Aliases & Base62",
    description:
      "Pick memorable branded slugs or rely on CSPRNG-seeded Base62 codes with DB uniqueness enforcement and collision retries.",
  },
  {
    icon: Clock,
    title: "Expiration & Link Control",
    description:
      "Schedule expiration timestamps, pause/resume links instantly, and invalidate cached entries across nodes in real time.",
  },
  {
    icon: QrCode,
    title: "Instant QR Codes",
    description:
      "Generate crisp high-error-correction QR codes for any shortened link and download ready-to-print PNG assets.",
  },
  {
    icon: ShieldCheck,
    title: "Hardened Security",
    description:
      "Argon2id password hashing, JWT authentication, tiered rate limiting, strict URL scheme validation, and security headers.",
  },
];

const STEPS = [
  {
    step: "01",
    title: "Paste & customize",
    description:
      "Submit any http/https destination URL with an optional custom alias and expiration date.",
  },
  {
    step: "02",
    title: "Store & cache",
    description:
      "PostgreSQL persists the normalized record while Redis warms the short code for sub-millisecond lookups.",
  },
  {
    step: "03",
    title: "Redirect & measure",
    description:
      "Visitors get an instant HTTP 302 redirect while click metadata is recorded asynchronously in the background.",
  },
];

const STACK = [
  { name: "React + Vite", role: "Interactive SPA" },
  { name: "Tailwind CSS", role: "Design System" },
  { name: "Recharts", role: "Analytics Charts" },
  { name: "FastAPI", role: "Async REST API" },
  { name: "PostgreSQL", role: "Primary Store" },
  { name: "Redis", role: "Cache & Rate Limit" },
  { name: "SQLAlchemy + Alembic", role: "ORM & Migrations" },
  { name: "Docker + Nginx", role: "Containers & Proxy" },
];

export function LandingPage() {
  const { isAuthenticated } = useAuth();
  const { copiedKey, copy } = useCopy();

  const [urlInput, setUrlInput] = useState("");
  const [aliasInput, setAliasInput] = useState("");
  const [showAlias, setShowAlias] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);
  const [qrOpen, setQrOpen] = useState(false);

  const handleShorten = async (e) => {
    e.preventDefault();
    setError("");
    setResult(null);

    if (!isValidHttpUrl(urlInput)) {
      setError("Please enter a valid URL starting with https:// or http://");
      return;
    }
    if (!isValidAlias(aliasInput)) {
      setError("Alias must be 3–50 characters (letters, numbers, hyphens, underscores).");
      return;
    }

    const payload = { original_url: urlInput.trim() };
    if (aliasInput.trim()) payload.custom_alias = aliasInput.trim();

    setLoading(true);
    try {
      const created = isAuthenticated
        ? await urlService.create(payload)
        : await urlService.createPublic(payload);
      setResult(created);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-[#090d16]">
      <Navbar />

      {/* Hero Section */}
      <section className="relative overflow-hidden border-b border-slate-200/70 dark:border-slate-800/70">
        <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_top,rgba(99,102,241,0.12),transparent_60%)] dark:bg-[radial-gradient(ellipse_at_top,rgba(99,102,241,0.18),transparent_60%)]" />
        <div className="relative mx-auto max-w-5xl px-4 pb-20 pt-16 text-center sm:px-6 sm:pt-24 lg:px-8">
          <div className="mx-auto mb-6 inline-flex items-center gap-2 rounded-full border border-brand-200 bg-brand-50 px-3.5 py-1 text-xs font-semibold text-brand-700 dark:border-brand-500/30 dark:bg-brand-500/10 dark:text-brand-300">
            <Layers className="h-3.5 w-3.5" />
            FastAPI • PostgreSQL • Redis • Base62
          </div>

          <h1 className="mx-auto max-w-3xl text-4xl font-extrabold tracking-tight text-slate-900 dark:text-white sm:text-6xl">
            Short links built for{" "}
            <span className="bg-gradient-to-r from-brand-600 to-violet-600 bg-clip-text text-transparent dark:from-brand-400 dark:to-violet-400">
              speed &amp; scale
            </span>
          </h1>

          <p className="mx-auto mt-5 max-w-2xl text-base leading-relaxed text-slate-600 dark:text-slate-400 sm:text-lg">
            Transform long URLs into clean, shareable links backed by Redis read-through
            caching, privacy-conscious click analytics, custom aliases, QR codes, and
            production-grade API security.
          </p>

          {/* Working Hero Shortener Form */}
          <div className="card mx-auto mt-10 max-w-2xl p-4 text-left shadow-soft sm:p-5">
            <form onSubmit={handleShorten} className="space-y-3">
              <div className="flex flex-col gap-2.5 sm:flex-row">
                <input
                  type="url"
                  required
                  value={urlInput}
                  onChange={(e) => setUrlInput(e.target.value)}
                  placeholder="https://www.example.com/products/category/electronics/smartphones"
                  className="input-field flex-1 py-3"
                  aria-label="Long URL to shorten"
                />
                <button
                  type="submit"
                  disabled={loading}
                  className="btn-primary shrink-0 px-6 py-3"
                >
                  {loading ? "Shortening…" : "Shorten URL"}
                  {!loading && <ArrowRight className="h-4 w-4" />}
                </button>
              </div>

              <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                <button
                  type="button"
                  onClick={() => setShowAlias((v) => !v)}
                  className="font-medium text-brand-600 hover:text-brand-700 dark:text-brand-400"
                >
                  {showAlias ? "− Hide custom alias" : "+ Add custom alias"}
                </button>
                <span className="text-slate-500 dark:text-slate-400">
                  {isAuthenticated
                    ? "Saved directly to your dashboard"
                    : "Sign in to manage links & view analytics"}
                </span>
              </div>

              {showAlias && (
                <div className="pt-1">
                  <input
                    type="text"
                    value={aliasInput}
                    onChange={(e) => setAliasInput(e.target.value)}
                    placeholder="Optional custom alias (e.g., my-launch)"
                    className="input-field font-mono text-xs"
                    aria-label="Custom alias"
                  />
                </div>
              )}

              {error && (
                <div className="rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-sm text-rose-700 dark:border-rose-500/30 dark:bg-rose-500/10 dark:text-rose-300">
                  {error}
                </div>
              )}
            </form>

            {result && (
              <div className="mt-4 rounded-xl border border-emerald-200 bg-emerald-50/70 p-4 dark:border-emerald-500/30 dark:bg-emerald-500/10">
                <p className="text-xs font-semibold uppercase tracking-wide text-emerald-700 dark:text-emerald-300">
                  Your short link is ready
                </p>
                <div className="mt-2 flex flex-col gap-2.5 sm:flex-row sm:items-center sm:justify-between">
                  <a
                    href={result.short_url}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1.5 break-all font-mono text-sm font-semibold text-slate-900 hover:text-brand-600 dark:text-white dark:hover:text-brand-400"
                  >
                    {result.short_url}
                    <ExternalLink className="h-3.5 w-3.5 shrink-0" />
                  </a>
                  <div className="flex shrink-0 items-center gap-2">
                    <button
                      type="button"
                      onClick={() => copy(result.short_url, "hero")}
                      className="btn-secondary px-3 py-1.5 text-xs"
                    >
                      {copiedKey === "hero" ? (
                        <>
                          <Check className="h-3.5 w-3.5 text-emerald-500" /> Copied
                        </>
                      ) : (
                        <>
                          <Copy className="h-3.5 w-3.5" /> Copy
                        </>
                      )}
                    </button>
                    <button
                      type="button"
                      onClick={() => setQrOpen(true)}
                      className="btn-secondary px-3 py-1.5 text-xs"
                    >
                      <QrCode className="h-3.5 w-3.5" /> QR
                    </button>
                  </div>
                </div>
              </div>
            )}
          </div>

          <div className="mt-8 flex flex-wrap items-center justify-center gap-6 text-xs font-medium text-slate-500 dark:text-slate-400">
            <span className="inline-flex items-center gap-1.5">
              <Lock className="h-3.5 w-3.5 text-emerald-500" /> Argon2id + JWT Auth
            </span>
            <span className="inline-flex items-center gap-1.5">
              <Database className="h-3.5 w-3.5 text-brand-500" /> Indexed PostgreSQL
            </span>
            <span className="inline-flex items-center gap-1.5">
              <Zap className="h-3.5 w-3.5 text-amber-500" /> Redis Cache &amp; Rate Limits
            </span>
          </div>
        </div>
      </section>

      {/* Features */}
      <section id="features" className="mx-auto max-w-7xl px-4 py-20 sm:px-6 lg:px-8">
        <div className="mx-auto max-w-2xl text-center">
          <h2 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
            Engineered like a real production service
          </h2>
          <p className="mt-3 text-slate-600 dark:text-slate-400">
            Clean architecture, real database persistence, Redis caching, and full
            observability from end to end.
          </p>
        </div>

        <div className="mt-12 grid grid-cols-1 gap-5 md:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map(({ icon: Icon, title, description }) => (
            <div
              key={title}
              className="card p-6 transition-all hover:-translate-y-0.5 hover:border-brand-300 dark:hover:border-brand-500/40"
            >
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-50 text-brand-600 dark:bg-brand-500/15 dark:text-brand-400">
                <Icon className="h-5 w-5" />
              </div>
              <h3 className="mt-4 text-base font-bold text-slate-900 dark:text-white">
                {title}
              </h3>
              <p className="mt-2 text-sm leading-relaxed text-slate-600 dark:text-slate-400">
                {description}
              </p>
            </div>
          ))}
        </div>
      </section>

      {/* How it works */}
      <section
        id="how-it-works"
        className="border-y border-slate-200/70 bg-white py-20 dark:border-slate-800/70 dark:bg-slate-950/50"
      >
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="mx-auto max-w-2xl text-center">
            <h2 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
              How SnipLink works
            </h2>
            <p className="mt-3 text-slate-600 dark:text-slate-400">
              Optimized for the read-heavy redirect path without sacrificing accurate analytics.
            </p>
          </div>

          <div className="mt-12 grid grid-cols-1 gap-6 md:grid-cols-3">
            {STEPS.map((item) => (
              <div
                key={item.step}
                className="rounded-2xl border border-slate-200/80 bg-slate-50/70 p-6 dark:border-slate-800 dark:bg-slate-900/50"
              >
                <span className="font-mono text-xs font-bold text-brand-600 dark:text-brand-400">
                  STEP {item.step}
                </span>
                <h3 className="mt-2 text-lg font-bold text-slate-900 dark:text-white">
                  {item.title}
                </h3>
                <p className="mt-2 text-sm leading-relaxed text-slate-600 dark:text-slate-400">
                  {item.description}
                </p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Tech Stack */}
      <section id="stack" className="mx-auto max-w-7xl px-4 py-20 sm:px-6 lg:px-8">
        <div className="mx-auto max-w-2xl text-center">
          <h2 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
            Modern, battle-tested stack
          </h2>
        </div>

        <div className="mt-10 grid grid-cols-2 gap-4 sm:grid-cols-4">
          {STACK.map((item) => (
            <div key={item.name} className="card p-4 text-center">
              <p className="text-sm font-bold text-slate-900 dark:text-white">{item.name}</p>
              <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">{item.role}</p>
            </div>
          ))}
        </div>

        <div className="card mt-16 flex flex-col items-center justify-between gap-6 bg-gradient-to-br from-brand-600 to-indigo-700 p-8 text-center text-white sm:flex-row sm:text-left">
          <div>
            <h3 className="text-2xl font-bold">Ready to track your links?</h3>
            <p className="mt-1 text-sm text-indigo-100">
              Create a free account to organize URLs, set expirations, and explore live analytics.
            </p>
          </div>
          <Link
            to={isAuthenticated ? "/dashboard" : "/register"}
            className="inline-flex shrink-0 items-center gap-2 rounded-xl bg-white px-6 py-3 text-sm font-bold text-brand-700 shadow-sm transition hover:bg-indigo-50"
          >
            {isAuthenticated ? "Open Dashboard" : "Create Free Account"}
            <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-slate-200/80 bg-white py-8 dark:border-slate-800/80 dark:bg-slate-950/80">
        <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-4 px-4 text-xs text-slate-500 sm:flex-row sm:px-6 lg:px-8 dark:text-slate-400">
          <p>© {new Date().getFullYear()} SnipLink — Scalable URL Shortener.</p>
          <div className="flex items-center gap-5">
            <Link to="/login" className="hover:text-brand-600 dark:hover:text-brand-400">
              Sign in
            </Link>
            <Link to="/register" className="hover:text-brand-600 dark:hover:text-brand-400">
              Register
            </Link>
            <a
              href={`${(import.meta.env.VITE_API_URL || "http://localhost:8000").replace(/\/$/, "")}/docs`}
              target="_blank"
              rel="noreferrer"
              className="hover:text-brand-600 dark:hover:text-brand-400"
            >
              API Docs
            </a>
          </div>
        </div>
      </footer>

      <QRCodeModal
        open={qrOpen}
        onClose={() => setQrOpen(false)}
        shortUrl={result?.short_url}
        shortCode={result?.short_code}
      />
    </div>
  );
}
