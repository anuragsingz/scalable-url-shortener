import { useEffect, useState } from "react";
import { X } from "lucide-react";
import { getApiErrorMessage } from "../services/api";
import { urlService } from "../services/urlService";
import { toDatetimeLocalValue } from "../utils/format";
import { isValidAlias, isValidHttpUrl } from "../utils/validators";

export function UrlModal({ open, onClose, initialUrl = null, onSaved }) {
  const isEditing = Boolean(initialUrl);
  const [originalUrl, setOriginalUrl] = useState("");
  const [customAlias, setCustomAlias] = useState("");
  const [title, setTitle] = useState("");
  const [expiresAt, setExpiresAt] = useState("");
  const [isActive, setIsActive] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!open) return;
    if (initialUrl) {
      setOriginalUrl(initialUrl.original_url || "");
      setCustomAlias(initialUrl.custom_alias || "");
      setTitle(initialUrl.title || "");
      setExpiresAt(toDatetimeLocalValue(initialUrl.expires_at));
      setIsActive(initialUrl.is_active ?? true);
    } else {
      setOriginalUrl("");
      setCustomAlias("");
      setTitle("");
      setExpiresAt("");
      setIsActive(true);
    }
    setError("");
  }, [open, initialUrl]);

  if (!open) return null;

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");

    if (!isValidHttpUrl(originalUrl)) {
      setError("Please enter a valid URL starting with http:// or https://.");
      return;
    }
    if (!isValidAlias(customAlias)) {
      setError(
        "Custom alias must be 3–50 characters (letters, numbers, hyphens, or underscores)."
      );
      return;
    }

    const payload = {
      original_url: originalUrl.trim(),
      title: title.trim() || null,
      expires_at: expiresAt ? new Date(expiresAt).toISOString() : null,
    };
    if (customAlias.trim()) {
      payload.custom_alias = customAlias.trim();
    }
    if (isEditing) {
      payload.is_active = isActive;
    }

    setSubmitting(true);
    try {
      const saved = isEditing
        ? await urlService.update(initialUrl.id, payload)
        : await urlService.create(payload);
      onSaved?.(saved, isEditing);
      onClose();
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4 backdrop-blur-sm"
      onClick={onClose}
    >
      <div
        className="card w-full max-w-lg p-6 shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="mb-5 flex items-center justify-between">
          <div>
            <h3 className="text-lg font-bold text-slate-900 dark:text-white">
              {isEditing ? "Edit Short URL" : "Create Short URL"}
            </h3>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              {isEditing
                ? "Changes invalidate Redis cache automatically."
                : "Generate a fast, trackable short link."}
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700 dark:hover:bg-slate-800 dark:hover:text-slate-200"
            aria-label="Close modal"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          {error && (
            <div className="rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-sm text-rose-700 dark:border-rose-500/30 dark:bg-rose-500/10 dark:text-rose-300">
              {error}
            </div>
          )}

          <div>
            <label htmlFor="modal-url" className="label-text">
              Destination URL *
            </label>
            <input
              id="modal-url"
              type="url"
              required
              placeholder="https://www.example.com/products/category/smartphones"
              value={originalUrl}
              onChange={(e) => setOriginalUrl(e.target.value)}
              className="input-field"
            />
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="modal-alias" className="label-text">
                Custom Alias (Optional)
              </label>
              <input
                id="modal-alias"
                type="text"
                placeholder="spring-launch"
                value={customAlias}
                onChange={(e) => setCustomAlias(e.target.value)}
                className="input-field font-mono"
              />
            </div>

            <div>
              <label htmlFor="modal-title" className="label-text">
                Label / Title (Optional)
              </label>
              <input
                id="modal-title"
                type="text"
                placeholder="Product Launch Page"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                className="input-field"
              />
            </div>
          </div>

          <div>
            <label htmlFor="modal-expires" className="label-text">
              Expiration Date (Optional)
            </label>
            <input
              id="modal-expires"
              type="datetime-local"
              value={expiresAt}
              onChange={(e) => setExpiresAt(e.target.value)}
              className="input-field"
            />
          </div>

          {isEditing && (
            <label className="flex cursor-pointer items-center justify-between rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 dark:border-slate-700 dark:bg-slate-800/60">
              <div>
                <p className="text-sm font-medium text-slate-900 dark:text-white">
                  Link Active
                </p>
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  Paused links return HTTP 410 Gone until re-enabled.
                </p>
              </div>
              <input
                type="checkbox"
                checked={isActive}
                onChange={(e) => setIsActive(e.target.checked)}
                className="h-4 w-4 rounded border-slate-300 text-brand-600 focus:ring-brand-500"
              />
            </label>
          )}

          <div className="flex justify-end gap-2.5 pt-2">
            <button type="button" onClick={onClose} className="btn-secondary">
              Cancel
            </button>
            <button type="submit" disabled={submitting} className="btn-primary">
              {submitting
                ? isEditing
                  ? "Saving…"
                  : "Creating…"
                : isEditing
                ? "Save Changes"
                : "Create Short URL"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
