import { useRef } from "react";
import { QRCodeCanvas } from "qrcode.react";
import { Check, Copy, Download, X } from "lucide-react";
import { useCopy } from "../hooks/useCopy";

export function QRCodeModal({ open, onClose, shortUrl, shortCode }) {
  const canvasRef = useRef(null);
  const { copiedKey, copy } = useCopy();

  if (!open || !shortUrl) return null;

  const handleDownloadPng = () => {
    const canvas = canvasRef.current?.querySelector("canvas");
    if (!canvas) return;
    const pngUrl = canvas.toDataURL("image/png");
    const link = document.createElement("a");
    link.href = pngUrl;
    link.download = `sniplink-${shortCode || "qr"}.png`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4 backdrop-blur-sm"
      onClick={onClose}
    >
      <div
        className="card w-full max-w-sm p-6 shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="mb-4 flex items-center justify-between">
          <div>
            <h3 className="text-lg font-bold text-slate-900 dark:text-white">QR Code</h3>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Scan or download for print &amp; sharing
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

        <div
          ref={canvasRef}
          className="mx-auto flex w-fit items-center justify-center rounded-2xl border border-slate-200 bg-white p-5 shadow-inner"
        >
          <QRCodeCanvas value={shortUrl} size={208} level="H" includeMargin />
        </div>

        <div className="mt-4 rounded-xl bg-slate-50 px-3 py-2 text-center font-mono text-xs text-slate-600 dark:bg-slate-800/70 dark:text-slate-300">
          {shortUrl}
        </div>

        <div className="mt-5 grid grid-cols-2 gap-2.5">
          <button
            type="button"
            onClick={() => copy(shortUrl, "qr")}
            className="btn-secondary"
          >
            {copiedKey === "qr" ? (
              <>
                <Check className="h-4 w-4 text-emerald-500" /> Copied
              </>
            ) : (
              <>
                <Copy className="h-4 w-4" /> Copy Link
              </>
            )}
          </button>
          <button type="button" onClick={handleDownloadPng} className="btn-primary">
            <Download className="h-4 w-4" /> Download PNG
          </button>
        </div>
      </div>
    </div>
  );
}
