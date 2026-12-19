import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { ArrowLeft, Globe, Monitor, MousePointerClick, Users } from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Layout } from "../components/Layout";
import { StatCard } from "../components/StatCard";
import { StatusBadge } from "../components/StatusBadge";
import { useTheme } from "../context/ThemeContext";
import { getApiErrorMessage } from "../services/api";
import { analyticsService } from "../services/analyticsService";
import { urlService } from "../services/urlService";
import { formatDateTime, formatNumber, truncateUrl } from "../utils/format";

const PIE_COLORS = ["#6366f1", "#10b981", "#f59e0b", "#0ea5e9", "#ec4899", "#8b5cf6"];

export function AnalyticsPage() {
  const { urlId } = useParams();
  const navigate = useNavigate();
  const { isDark } = useTheme();

  const [granularity, setGranularity] = useState("day");
  const [urlList, setUrlList] = useState([]);
  const [overview, setOverview] = useState(null);
  const [detail, setDetail] = useState(null);
  const [timeline, setTimeline] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadData = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const listRes = await urlService.list({ page: 1, page_size: 50, sort_by: "click_count" });
      setUrlList(listRes.items);

      if (urlId) {
        const [d, t] = await Promise.all([
          analyticsService.getUrlAnalytics(urlId),
          analyticsService.getUrlTimeline(urlId, {
            granularity,
            days: granularity === "day" ? 30 : 30,
          }),
        ]);
        setDetail(d);
        setTimeline(t.points);
        setOverview(null);
      } else {
        const ov = await analyticsService.getOverview({
          granularity,
          days: granularity === "day" ? 30 : 30,
        });
        setOverview(ov);
        setTimeline(ov.timeline);
        setDetail(null);
      }
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [urlId, granularity]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const activeData = detail || overview;
  const axisColor = isDark ? "#94a3b8" : "#64748b";
  const gridColor = isDark ? "#1e293b" : "#e2e8f0";

  return (
    <Layout
      title={detail ? `Analytics: /${detail.short_code}` : "Analytics"}
      subtitle={
        detail
          ? truncateUrl(detail.original_url, 72)
          : "Real-time insights across all your shortened links."
      }
      actions={
        <div className="flex flex-wrap items-center gap-2.5">
          {urlId && (
            <Link to="/analytics" className="btn-secondary py-2 text-xs">
              <ArrowLeft className="h-3.5 w-3.5" /> All Links
            </Link>
          )}
          <select
            value={urlId || ""}
            onChange={(e) =>
              navigate(e.target.value ? `/analytics/${e.target.value}` : "/analytics")
            }
            className="input-field w-auto py-2 text-xs"
            aria-label="Select link for analytics"
          >
            <option value="">All Links Overview</option>
            {urlList.map((u) => (
              <option key={u.id} value={u.id}>
                /{u.short_code} ({u.click_count} clicks)
              </option>
            ))}
          </select>
        </div>
      }
    >
      {error && (
        <div className="mb-6 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700 dark:border-rose-500/30 dark:bg-rose-500/10 dark:text-rose-300">
          {error}
        </div>
      )}

      {/* Top stats */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          label="Total Clicks"
          value={loading ? "—" : formatNumber(activeData?.total_clicks ?? 0)}
          subtitle={detail ? "Lifetime link clicks" : "Across all owned links"}
          icon={MousePointerClick}
          accent="brand"
        />
        <StatCard
          label="Unique Visitors"
          value={loading ? "—" : formatNumber(activeData?.unique_visitors ?? 0)}
          subtitle="Daily-rotated HMAC estimate"
          icon={Users}
          accent="emerald"
        />
        <StatCard
          label="Top Device"
          value={loading ? "—" : activeData?.device_distribution?.[0]?.name || "No data"}
          subtitle={
            activeData?.device_distribution?.[0]
              ? `${activeData.device_distribution[0].percentage}% of clicks`
              : "Waiting for traffic"
          }
          icon={Monitor}
          accent="sky"
        />
        <StatCard
          label="Top Referrer"
          value={loading ? "—" : activeData?.top_referrers?.[0]?.name || "No data"}
          subtitle={
            activeData?.top_referrers?.[0]
              ? `${activeData.top_referrers[0].percentage}% of clicks`
              : "Waiting for traffic"
          }
          icon={Globe}
          accent="amber"
        />
      </div>

      {detail && (
        <div className="card mt-4 flex flex-wrap items-center justify-between gap-3 px-5 py-3 text-xs text-slate-500 dark:text-slate-400">
          <div className="flex items-center gap-2.5">
            <StatusBadge isActive={detail.is_active} isExpired={detail.is_expired} />
            <span>
              Created {formatDateTime(detail.created_at)}
            </span>
          </div>
          <a
            href={detail.short_url}
            target="_blank"
            rel="noreferrer"
            className="font-mono font-semibold text-brand-600 hover:underline dark:text-brand-400"
          >
            {detail.short_url}
          </a>
        </div>
      )}

      {/* Timeline chart */}
      <div className="card mt-6 p-5 sm:p-6">
        <div className="mb-5 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 className="text-base font-bold text-slate-900 dark:text-white">
              Traffic Trends
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Switch between daily (30d), weekly (12w), and monthly (12m) aggregation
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
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={timeline} margin={{ top: 10, right: 12, left: -16, bottom: 0 }}>
              <defs>
                <linearGradient id="analyticsFill" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#6366f1" stopOpacity={0.3} />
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
                name="Clicks"
                stroke="#6366f1"
                strokeWidth={2.5}
                fill="url(#analyticsFill)"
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
        </div>
      </div>

      {/* Breakdowns grid */}
      <div className="mt-6 grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Device distribution */}
        <div className="card p-5 sm:p-6">
          <h2 className="mb-4 text-base font-bold text-slate-900 dark:text-white">
            Device Distribution
          </h2>
          {!activeData?.device_distribution?.length ? (
            <NoTrafficState />
          ) : (
            <div className="grid grid-cols-1 items-center gap-4 sm:grid-cols-2">
              <div className="h-52">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={activeData.device_distribution}
                      dataKey="count"
                      nameKey="name"
                      cx="50%"
                      cy="50%"
                      innerRadius={48}
                      outerRadius={78}
                      paddingAngle={3}
                    >
                      {activeData.device_distribution.map((item, idx) => (
                        <Cell key={item.name} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              <div className="space-y-2.5">
                {activeData.device_distribution.map((item, idx) => (
                  <div key={item.name} className="flex items-center justify-between text-sm">
                    <span className="flex items-center gap-2 capitalize text-slate-700 dark:text-slate-300">
                      <span
                        className="h-2.5 w-2.5 rounded-full"
                        style={{ backgroundColor: PIE_COLORS[idx % PIE_COLORS.length] }}
                      />
                      {item.name}
                    </span>
                    <span className="font-semibold tabular-nums text-slate-900 dark:text-white">
                      {item.count} ({item.percentage}%)
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Browser breakdown */}
        <div className="card p-5 sm:p-6">
          <h2 className="mb-4 text-base font-bold text-slate-900 dark:text-white">
            Browser Breakdown
          </h2>
          {!activeData?.browser_distribution?.length ? (
            <NoTrafficState />
          ) : (
            <div className="h-52">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={activeData.browser_distribution}
                  layout="vertical"
                  margin={{ top: 0, right: 16, left: 8, bottom: 0 }}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke={gridColor} horizontal={false} />
                  <XAxis
                    type="number"
                    allowDecimals={false}
                    tick={{ fontSize: 11, fill: axisColor }}
                    axisLine={false}
                    tickLine={false}
                  />
                  <YAxis
                    type="category"
                    dataKey="name"
                    width={92}
                    tick={{ fontSize: 11, fill: axisColor }}
                    axisLine={false}
                    tickLine={false}
                  />
                  <Tooltip />
                  <Bar dataKey="count" name="Clicks" fill="#6366f1" radius={[0, 6, 6, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        {/* Top referrers */}
        <div className="card p-5 sm:p-6">
          <h2 className="mb-4 text-base font-bold text-slate-900 dark:text-white">
            Top Referrers
          </h2>
          {!activeData?.top_referrers?.length ? (
            <NoTrafficState />
          ) : (
            <div className="space-y-3">
              {activeData.top_referrers.map((item) => (
                <div key={item.name}>
                  <div className="mb-1 flex items-center justify-between text-sm">
                    <span className="truncate font-medium text-slate-700 dark:text-slate-300">
                      {item.name}
                    </span>
                    <span className="shrink-0 font-semibold tabular-nums text-slate-900 dark:text-white">
                      {item.count} ({item.percentage}%)
                    </span>
                  </div>
                  <div className="h-2 overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
                    <div
                      className="h-full rounded-full bg-brand-500"
                      style={{ width: `${Math.max(4, item.percentage)}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Country or Top URLs */}
        <div className="card p-5 sm:p-6">
          <h2 className="mb-4 text-base font-bold text-slate-900 dark:text-white">
            {detail ? "Recent Click Events" : "Top-Performing URLs"}
          </h2>
          {detail ? (
            !detail.recent_clicks?.length ? (
              <NoTrafficState />
            ) : (
              <div className="max-h-64 divide-y divide-slate-100 overflow-y-auto dark:divide-slate-800">
                {detail.recent_clicks.map((ev) => (
                  <div key={ev.id} className="flex items-center justify-between gap-3 py-2.5 text-xs">
                    <div className="min-w-0">
                      <p className="font-medium capitalize text-slate-800 dark:text-slate-200">
                        {ev.device_type} • {ev.browser}
                        {ev.country ? ` • ${ev.country}` : ""}
                      </p>
                      <p className="truncate text-slate-500 dark:text-slate-400">
                        Referrer: {ev.referrer || "Direct"}
                      </p>
                    </div>
                    <span className="shrink-0 text-slate-400">
                      {formatDateTime(ev.clicked_at)}
                    </span>
                  </div>
                ))}
              </div>
            )
          ) : !overview?.top_urls?.length ? (
            <NoTrafficState />
          ) : (
            <div className="divide-y divide-slate-100 dark:divide-slate-800">
              {overview.top_urls.map((u) => (
                <Link
                  key={u.id}
                  to={`/analytics/${u.id}`}
                  className="flex items-center justify-between gap-3 py-2.5 transition hover:text-brand-600 dark:hover:text-brand-400"
                >
                  <div className="min-w-0">
                    <p className="font-mono text-sm font-semibold">/{u.short_code}</p>
                    <p className="truncate text-xs text-slate-500 dark:text-slate-400">
                      {truncateUrl(u.original_url, 44)}
                    </p>
                  </div>
                  <span className="shrink-0 rounded-lg bg-slate-100 px-2.5 py-1 text-xs font-bold tabular-nums text-slate-700 dark:bg-slate-800 dark:text-slate-200">
                    {formatNumber(u.click_count)} clicks
                  </span>
                </Link>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Geolocation transparency notice */}
      {!activeData?.country_distribution?.length ? (
        <p className="mt-6 text-center text-xs text-slate-500 dark:text-slate-400">
          Country analytics are only recorded when a trusted GeoIP edge header (e.g.,{" "}
          <code className="font-mono">GEOIP_HEADER_NAME=CF-IPCountry</code>) is configured.
          No synthetic geolocation data is ever displayed.
        </p>
      ) : (
        <div className="card mt-6 p-5 sm:p-6">
          <h2 className="mb-3 text-base font-bold text-slate-900 dark:text-white">
            Country Distribution
          </h2>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            {activeData.country_distribution.map((c) => (
              <div
                key={c.name}
                className="rounded-xl border border-slate-200/80 px-3.5 py-2.5 dark:border-slate-800"
              >
                <p className="text-sm font-bold text-slate-900 dark:text-white">{c.name}</p>
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  {c.count} clicks ({c.percentage}%)
                </p>
              </div>
            ))}
          </div>
        </div>
      )}
    </Layout>
  );
}

function NoTrafficState() {
  return (
    <div className="rounded-xl border border-dashed border-slate-200 py-10 text-center text-xs text-slate-500 dark:border-slate-800 dark:text-slate-400">
      No click events recorded yet. Share or visit a shortened URL to see live data here.
    </div>
  );
}
