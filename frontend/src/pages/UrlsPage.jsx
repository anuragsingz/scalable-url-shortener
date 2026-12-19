import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  BarChart3,
  Check,
  ChevronLeft,
  ChevronRight,
  Copy,
  ExternalLink,
  Pencil,
  Plus,
  QrCode,
  Search,
  Trash2,
} from "lucide-react";
import { ConfirmModal } from "../components/ConfirmModal";
import { Layout } from "../components/Layout";
import { QRCodeModal } from "../components/QRCodeModal";
import { StatusBadge } from "../components/StatusBadge";
import { useToast } from "../components/Toast";
import { UrlModal } from "../components/UrlModal";
import { useCopy } from "../hooks/useCopy";
import { useDebounce } from "../hooks/useDebounce";
import { getApiErrorMessage } from "../services/api";
import { urlService } from "../services/urlService";
import { formatDate, formatNumber, truncateUrl } from "../utils/format";

export function UrlsPage() {
  const toast = useToast();
  const { copiedKey, copy } = useCopy();

  const [data, setData] = useState({ items: [], total: 0, page: 1, page_size: 10, total_pages: 1 });
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("all");
  const [sortBy, setSortBy] = useState("created_at");
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [modalOpen, setModalOpen] = useState(false);
  const [editingUrl, setEditingUrl] = useState(null);
  const [qrTarget, setQrTarget] = useState(null);
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [deleting, setDeleting] = useState(false);

  const debouncedSearch = useDebounce(search, 300);

  const fetchUrls = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const res = await urlService.list({
        search: debouncedSearch || undefined,
        status: statusFilter,
        sort_by: sortBy,
        sort_order: "desc",
        page,
        page_size: 10,
      });
      setData(res);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [debouncedSearch, statusFilter, sortBy, page]);

  useEffect(() => {
    fetchUrls();
  }, [fetchUrls]);

  useEffect(() => {
    setPage(1);
  }, [debouncedSearch, statusFilter, sortBy]);

  useEffect(() => {
    const handler = () => fetchUrls();
    window.addEventListener("sniplink:url-changed", handler);
    return () => window.removeEventListener("sniplink:url-changed", handler);
  }, [fetchUrls]);

  const handleConfirmDelete = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    try {
      await urlService.remove(deleteTarget.id);
      toast.success(`Deleted /${deleteTarget.short_code}`);
      setDeleteTarget(null);
      fetchUrls();
    } catch (err) {
      toast.error(getApiErrorMessage(err));
    } finally {
      setDeleting(false);
    }
  };

  return (
    <Layout
      title="My Links"
      subtitle="Search, filter, edit, share QR codes, or remove your shortened URLs."
      actions={
        <button
          type="button"
          onClick={() => {
            setEditingUrl(null);
            setModalOpen(true);
          }}
          className="btn-primary"
        >
          <Plus className="h-4 w-4" /> New Short URL
        </button>
      }
    >
      {/* Filters toolbar */}
      <div className="card mb-5 flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="relative flex-1">
          <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by alias, short code, title, or destination URL…"
            className="input-field pl-10"
          />
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="input-field w-auto py-2"
            aria-label="Filter by status"
          >
            <option value="all">All statuses</option>
            <option value="active">Active</option>
            <option value="expired">Expired</option>
            <option value="inactive">Paused</option>
          </select>

          <select
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value)}
            className="input-field w-auto py-2"
            aria-label="Sort links"
          >
            <option value="created_at">Newest first</option>
            <option value="click_count">Most clicked</option>
            <option value="expires_at">Expiration date</option>
          </select>
        </div>
      </div>

      {error && (
        <div className="mb-5 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700 dark:border-rose-500/30 dark:bg-rose-500/10 dark:text-rose-300">
          {error}
        </div>
      )}

      {/* Table */}
      <div className="card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200/80 bg-slate-50/80 text-xs font-semibold uppercase tracking-wide text-slate-500 dark:border-slate-800 dark:bg-slate-900/80 dark:text-slate-400">
              <tr>
                <th className="px-5 py-3.5">Short Link</th>
                <th className="px-5 py-3.5">Destination</th>
                <th className="px-5 py-3.5">Status</th>
                <th className="px-5 py-3.5 text-right">Clicks</th>
                <th className="px-5 py-3.5">Expires</th>
                <th className="px-5 py-3.5 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800/80">
              {loading ? (
                <tr>
                  <td colSpan={6} className="px-5 py-12 text-center text-slate-400">
                    Loading links…
                  </td>
                </tr>
              ) : data.items.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-5 py-12 text-center">
                    <p className="font-semibold text-slate-700 dark:text-slate-300">
                      No matching links found
                    </p>
                    <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                      Try adjusting your filters or create a new short URL.
                    </p>
                  </td>
                </tr>
              ) : (
                data.items.map((u) => (
                  <tr
                    key={u.id}
                    className="transition hover:bg-slate-50/70 dark:hover:bg-slate-800/40"
                  >
                    <td className="whitespace-nowrap px-5 py-4">
                      <div className="flex items-center gap-2">
                        <a
                          href={u.short_url}
                          target="_blank"
                          rel="noreferrer"
                          className="font-mono font-semibold text-brand-600 hover:underline dark:text-brand-400"
                        >
                          /{u.short_code}
                        </a>
                        <button
                          type="button"
                          onClick={() => copy(u.short_url, `tbl-${u.id}`)}
                          className="rounded-md p-1 text-slate-400 hover:bg-slate-200/70 hover:text-slate-700 dark:hover:bg-slate-700 dark:hover:text-slate-200"
                          title="Copy short URL"
                        >
                          {copiedKey === `tbl-${u.id}` ? (
                            <Check className="h-3.5 w-3.5 text-emerald-500" />
                          ) : (
                            <Copy className="h-3.5 w-3.5" />
                          )}
                        </button>
                      </div>
                      {u.title && (
                        <p className="mt-0.5 max-w-[200px] truncate text-xs text-slate-500 dark:text-slate-400">
                          {u.title}
                        </p>
                      )}
                    </td>
                    <td className="max-w-xs px-5 py-4">
                      <a
                        href={u.original_url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex max-w-full items-center gap-1 truncate text-slate-600 hover:text-slate-900 dark:text-slate-300 dark:hover:text-white"
                        title={u.original_url}
                      >
                        <span className="truncate">{truncateUrl(u.original_url, 46)}</span>
                        <ExternalLink className="h-3 w-3 shrink-0 opacity-60" />
                      </a>
                      <p className="mt-0.5 text-xs text-slate-400">
                        Created {formatDate(u.created_at)}
                      </p>
                    </td>
                    <td className="whitespace-nowrap px-5 py-4">
                      <StatusBadge isActive={u.is_active} isExpired={u.is_expired} />
                    </td>
                    <td className="whitespace-nowrap px-5 py-4 text-right font-semibold tabular-nums text-slate-900 dark:text-white">
                      {formatNumber(u.click_count)}
                    </td>
                    <td className="whitespace-nowrap px-5 py-4 text-xs text-slate-500 dark:text-slate-400">
                      {formatDate(u.expires_at)}
                    </td>
                    <td className="whitespace-nowrap px-5 py-4 text-right">
                      <div className="inline-flex items-center gap-1">
                        <Link
                          to={`/analytics/${u.id}`}
                          className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-brand-600 dark:hover:bg-slate-800"
                          title="Analytics"
                        >
                          <BarChart3 className="h-4 w-4" />
                        </Link>
                        <button
                          type="button"
                          onClick={() => setQrTarget(u)}
                          className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700 dark:hover:bg-slate-800 dark:hover:text-slate-200"
                          title="QR Code"
                        >
                          <QrCode className="h-4 w-4" />
                        </button>
                        <button
                          type="button"
                          onClick={() => {
                            setEditingUrl(u);
                            setModalOpen(true);
                          }}
                          className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700 dark:hover:bg-slate-800 dark:hover:text-slate-200"
                          title="Edit"
                        >
                          <Pencil className="h-4 w-4" />
                        </button>
                        <button
                          type="button"
                          onClick={() => setDeleteTarget(u)}
                          className="rounded-lg p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600 dark:hover:bg-rose-500/10 dark:hover:text-rose-400"
                          title="Delete"
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination */}
        {data.total > 0 && (
          <div className="flex flex-col items-center justify-between gap-3 border-t border-slate-200/80 px-5 py-3.5 text-xs text-slate-500 sm:flex-row dark:border-slate-800 dark:text-slate-400">
            <p>
              Showing page <strong className="text-slate-900 dark:text-white">{data.page}</strong>{" "}
              of <strong className="text-slate-900 dark:text-white">{data.total_pages}</strong> (
              {formatNumber(data.total)} total links)
            </p>
            <div className="flex items-center gap-2">
              <button
                type="button"
                disabled={page <= 1}
                onClick={() => setPage((p) => Math.max(1, p - 1))}
                className="btn-secondary px-3 py-1.5 text-xs"
              >
                <ChevronLeft className="h-3.5 w-3.5" /> Prev
              </button>
              <button
                type="button"
                disabled={page >= data.total_pages}
                onClick={() => setPage((p) => Math.min(data.total_pages, p + 1))}
                className="btn-secondary px-3 py-1.5 text-xs"
              >
                Next <ChevronRight className="h-3.5 w-3.5" />
              </button>
            </div>
          </div>
        )}
      </div>

      <UrlModal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        initialUrl={editingUrl}
        onSaved={(saved, wasEdit) => {
          toast.success(wasEdit ? `Updated /${saved.short_code}` : `Created /${saved.short_code}`);
          fetchUrls();
        }}
      />

      <QRCodeModal
        open={Boolean(qrTarget)}
        onClose={() => setQrTarget(null)}
        shortUrl={qrTarget?.short_url}
        shortCode={qrTarget?.short_code}
      />

      <ConfirmModal
        open={Boolean(deleteTarget)}
        title="Delete short URL?"
        message={`This permanently removes /${deleteTarget?.short_code}, invalidates its Redis cache entry, and deletes its click analytics.`}
        loading={deleting}
        onConfirm={handleConfirmDelete}
        onClose={() => setDeleteTarget(null)}
      />
    </Layout>
  );
}
