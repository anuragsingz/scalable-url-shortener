import { Link } from "react-router-dom";
import { ArrowLeft, Link2Off } from "lucide-react";
import { BrandLogo } from "../components/BrandLogo";

export function NotFoundPage() {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-slate-50 px-4 text-center dark:bg-[#090d16]">
      <div className="mb-8">
        <BrandLogo to="/" />
      </div>
      <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-brand-50 text-brand-600 dark:bg-brand-500/15 dark:text-brand-400">
        <Link2Off className="h-8 w-8" />
      </div>
      <h1 className="mt-6 text-6xl font-extrabold tracking-tight text-slate-900 dark:text-white">
        404
      </h1>
      <p className="mt-2 text-lg font-semibold text-slate-800 dark:text-slate-200">
        Page or short link not found
      </p>
      <p className="mt-2 max-w-md text-sm text-slate-500 dark:text-slate-400">
        The page you requested doesn&apos;t exist, may have been deleted, or the short URL
        has expired.
      </p>
      <div className="mt-7 flex items-center gap-3">
        <Link to="/" className="btn-primary">
          <ArrowLeft className="h-4 w-4" /> Back Home
        </Link>
        <Link to="/dashboard" className="btn-secondary">
          Dashboard
        </Link>
      </div>
    </div>
  );
}
