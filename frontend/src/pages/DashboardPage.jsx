import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  ArrowUpRight,
  BarChart3,
  Check,
  Clock,
  Copy,
  Link2,
  MousePointerClick,
  Plus,
  QrCode,
  Users,
} from "lucide-react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Layout } from "../components/Layout";
import { QRCodeModal } from "../components/QRCodeModal";
import { StatCard } from "../components/StatCard";
import { StatusBadge } from "../components/StatusBadge";
import { UrlModal } from "../components/UrlModal";
import { useToast } from "../components/Toast";
import { useTheme } from "../context/ThemeContext";
import { useCopy } from "../hooks/useCopy";
import { getApiErrorMessage } from "../services/api";
import { analyticsService } from "../services/analyticsService";
import { formatDate, formatNumber, truncateUrl } from "../utils/format";

export function DashboardPage() {
  const { isDark } = useTheme();
  const { copiedKey, copy } = useCopy();
  const toast = useToast();

  const [overview, setOverview] = useState(null);
  const [granularity, setGranularity] = useState("day");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [createOpen, setCreateOpen] = useState(false);
  const [qrTarget, setQrTarget] = useState(null);

  const loadOverview = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const data = await analyticsService.getOverview({
        granularity,
        days: granularity === "day" ? 14 : 30,
      });
      setOverview(data);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [granularity]);

  useEffect(() => {
    loadOverview();
  }, [loadOverview]);

  useEffect(() => {
    const handler = () => loadOverview();
    window.addEventListener("sniplink:url-changed", handler);
    return () => window.removeEventListener("sniplink:url-changed", handler);
  }, [loadOverview]);

  const axisColor = isDark ? "#94a3b8" : "#64748b";
  const gridColor = isDark ? "#1e293b" : "#e2e8f0";

  return (
    <Layout
      title="Dashboard"
      subtitle="Monitor your shortened links, redirects, and traffic performance."
      actions={
        <button type="button" onClick={() => setCreateOpen(true)} className="btn-primary">
          <Plus className="h-4 w-4" /> Shorten URL
        </button>
      }
    >
      {error && (
        <div className="mb-6 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700 dark:border-rose-500/30 dark:bg-rose-500/10 dark:text-rose-300">
          {error}
        </div>
      )}

      {/* KPI Grid */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          label="Total Links"
          value={loading ? "—" : formatNumber(overview?.total_urls ?? 0)}
          subtitle={
            overview
              ? `${overview.active_urls} active • ${overview.expired_urls} expired`
              : "Loading…"
          }
          icon={Link2}
          accent="brand"
        />
        <StatCard
          label="Total Clicks"
          value={loading ? "—" : formatNumber(overview?.total_clicks ?? 0)}
          subtitle={
            overview ? `${formatNumber(overview.clicks_this_week)} in last 7 days` : "Loading…"
          }
          icon={MousePointerClick}
          accent="emerald"
        />
        <StatCard
          label="Unique Visitors"
          value={loading ? "—" : formatNumber(overview?.unique_visitors ?? 0)}
          subtitle="Daily privacy-hashed estimate"
          icon={Users}
          accent="sky"
        />
        <StatCard
          label="Clicks Today"
          value={loading ? "—" : formatNumber(overview?.clicks_today ?? 0)}
          subtitle={
            overview ? `${formatNumber(overview.clicks_this_month)} last 30 days` : "Loading…"
          }
          icon={Activity}
          accent="amber"
        />
      </div>

      {/* Traffic Trend Chart */}
      <div className="card mt-6 p-5 sm:p-6">
        <div className="mb-5 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 className="text-base font-bold text-slate-900 dark:text-white">
              Click Activity
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Recorded redirects across all your active links
            </p>
          </div>
          <div className="inline-flex rounded-xl border border-slate-200 bg-slate-50 p-1 dark:border-slate-700 dark:bg-slate-800/70">
            {[
              { id: "day", label: "Daily" },
              { id: "week", label: "Weekly" },
              { id: "month", label: "Monthly" },
            ].map((opt) => (
              <button
                key={opt.id}
                type="button"
                onClick={() => setGranularity(opt.id)}
                className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                  granularity === opt.id
                    ? "bg-white text-slate-900 shadow-sm dark:bg-slate-900 dark:text-white"
                    : "text-slate-500 hover:text-slate-900 dark:text-slate-400 dark:hover:text-white"
                }`}
              >
                {opt.label}
              </button>
            ))}
          </div>
        </div>

        <div className="h-72 w-full">
          {loading ? (
            <div className="flex h-full items-center justify-center text-sm text-slate-400">
              Loading chart…
            </div>
          ) : (
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart
                data={overview?.timeline || []}
                margin={{ top: 10, right: 12, left: -16, bottom: 0 }}
              >
                <defs>
                  <linearGradient id="dashClicksFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#6366f1" stopOpacity={0.32} />
                    <stop offset="95%" stopColor="#6366f1" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke={gridColor} vertical={false} />
                <XAxis
                  dataKey="label"
                  tick={{ fontSize: 11, fill: axisColor }}
                  tickLine={false}
                  axisLine={false}
                />
                <YAxis
                  allowDecimals={false}
                  tick={{ fontSize: 11, fill: axisColor }}
                  tickLine={false}
                  axisLine={false}
                />
                <Tooltip
                  contentStyle={{
                    backgroundColor: isDark ? "#0f172a" : "#ffffff",
                    borderColor: isDark ? "#334155" : "#e2e8f0",
                    borderRadius: "12px",
                    fontSize: "12px",
                  }}
                />
                <Area
                  type="monotone"
                  dataKey="clicks"
                  name="Total clicks"
                  stroke="#6366f1"
                  strokeWidth={2.5}
                  fill="url(#dashClicksFill)"
                />
                <Area
                  type="monotone"
                  dataKey="unique_visitors"
                  name="Unique visitors"
                  stroke="#10b981"
                  strokeWidth={2}
                  fillOpacity={0}
                />
              </AreaChart>
            </ResponsiveContainer>
          )}
        </div>
      </div>

      {/* Popular & Recent Links */}
      <div className="mt-6 grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Top Performing */}
        <div className="card p-5 sm:p-6">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-base font-bold text-slate-900 dark:text-white">
              Most Popular Links
            </h2>
            <Link
              to="/analytics"
              className="inline-flex items-center gap-1 text-xs font-semibold text-brand-600 hover:text-brand-700 dark:text-brand-400"
            >
              View analytics <ArrowUpRight className="h-3.5 w-3.5" />
            </Link>
          </div>

          {!overview?.top_urls?.length ? (
            <EmptyBox
              title="No links yet"
              subtitle="Create your first shortened URL to track clicks here."
              onAction={() => setCreateOpen(true)}
            />
          ) : (
            <div className="divide-y divide-slate-100 dark:divide-slate-800">
              {overview.top_urls.map((u) => (
                <div key={u.id} className="flex items-center justify-between gap-3 py-3">
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <a
                        href={u.short_url}
                        target="_blank"
                        rel="noreferrer"
                        className="font-mono text-sm font-semibold text-brand-600 hover:underline dark:text-brand-400"
                      >
                        /{u.short_code}
                      </a>
                      <StatusBadge isActive={u.is_active} isExpired={u.is_expired} />
                    </div>
                    <p className="mt-0.5 truncate text-xs text-slate-500 dark:text-slate-400">
                      {u.title || truncateUrl(u.original_url, 48)}
                    </p>
                  </div>
                  <div className="flex shrink-0 items-center gap-2">
                    <span className="rounded-lg bg-slate-100 px-2.5 py-1 text-xs font-bold tabular-nums text-slate-700 dark:bg-slate-800 dark:text-slate-200">
                      {formatNumber(u.click_count)} clicks
                    </span>
                    <Link
                      to={`/analytics/${u.id}`}
                      className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-brand-600 dark:hover:bg-slate-800"
                      title="Link analytics"
                    >
                      <BarChart3 className="h-4 w-4" />
                    </Link>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Recent Links */}
        <div className="card p-5 sm:p-6">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-base font-bold text-slate-900 dark:text-white">
              Recent Links
            </h2>
            <Link
              to="/urls"
              className="inline-flex items-center gap-1 text-xs font-semibold text-brand-600 hover:text-brand-700 dark:text-brand-400"
            >
              Manage all <ArrowUpRight className="h-3.5 w-3.5" />
            </Link>
          </div>

          {!overview?.recent_urls?.length ? (
            <EmptyBox
              title="Nothing created yet"
              subtitle="Links you shorten will appear right here with quick copy & QR tools."
              onAction={() => setCreateOpen(true)}
            />
          ) : (
            <div className="divide-y divide-slate-100 dark:divide-slate-800">
              {overview.recent_urls.map((u) => (
                <div key={u.id} className="flex items-center justify-between gap-3 py-3">
                  <div className="min-w-0">
                    <a
                      href={u.short_url}
                      target="_blank"
                      rel="noreferrer"
                      className="font-mono text-sm font-semibold text-slate-900 hover:text-brand-600 dark:text-white dark:hover:text-brand-400"
                    >
                      /{u.short_code}
                    </a>
                    <p className="mt-0.5 flex items-center gap-1.5 truncate text-xs text-slate-500 dark:text-slate-400">
                      <Clock className="h-3 w-3 shrink-0" />
                      {formatDate(u.created_at)}
                    </p>
                  </div>
                  <div className="flex shrink-0 items-center gap-1">
                    <button
                      type="button"
                      onClick={() => copy(u.short_url, `rec-${u.id}`)}
                      className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700 dark:hover:bg-slate-800 dark:hover:text-slate-200"
                      title="Copy short URL"
                    >
                      {copiedKey === `rec-${u.id}` ? (
                        <Check className="h-4 w-4 text-emerald-500" />
                      ) : (
                        <Copy className="h-4 w-4" />
                      )}
                    </button>
                    <button
                      type="button"
                      onClick={() => setQrTarget(u)}
                      className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700 dark:hover:bg-slate-800 dark:hover:text-slate-200"
                      title="QR code"
                    >
                      <QrCode className="h-4 w-4" />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      <UrlModal
        open={createOpen}
        onClose={() => setCreateOpen(false)}
        onSaved={(saved) => {
          toast.success(`Shortened /${saved.short_code}`);
          loadOverview();
        }}
      />

      <QRCodeModal
        open={Boolean(qrTarget)}
        onClose={() => setQrTarget(null)}
        shortUrl={qrTarget?.short_url}
        shortCode={qrTarget?.short_code}
      />
    </Layout>
  );
}

function EmptyBox({ title, subtitle, onAction }) {
  return (
    <div className="rounded-xl border border-dashed border-slate-200 px-4 py-8 text-center dark:border-slate-800">
      <p className="text-sm font-semibold text-slate-700 dark:text-slate-300">{title}</p>
      <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">{subtitle}</p>
      <button type="button" onClick={onAction} className="btn-secondary mt-4 px-3.5 py-2 text-xs">
        <Plus className="h-3.5 w-3.5" /> Create Link
      </button>
    </div>
  );
}
