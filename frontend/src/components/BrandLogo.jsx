import { Link2 } from "lucide-react";
import { Link } from "react-router-dom";

export function BrandLogo({ to = "/", size = "md" }) {
  const iconBox = size === "sm" ? "h-8 w-8 rounded-lg" : "h-9 w-9 rounded-xl";
  const textSize = size === "sm" ? "text-base" : "text-lg";

  return (
    <Link to={to} className="inline-flex items-center gap-2.5 font-bold tracking-tight">
      <span
        className={`flex ${iconBox} items-center justify-center bg-gradient-to-br from-brand-500 to-indigo-700 text-white shadow-sm`}
      >
        <Link2 className={size === "sm" ? "h-4 w-4" : "h-5 w-5"} strokeWidth={2.4} />
      </span>
      <span className={`${textSize} text-slate-900 dark:text-white`}>
        Snip<span className="text-brand-600 dark:text-brand-400">Link</span>
      </span>
    </Link>
  );
}
