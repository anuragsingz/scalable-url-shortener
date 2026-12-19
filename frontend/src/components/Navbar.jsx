import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { BrandLogo } from "./BrandLogo";
import { ThemeToggle } from "./ThemeToggle";

export function Navbar() {
  const { isAuthenticated } = useAuth();

  return (
    <header className="sticky top-0 z-40 border-b border-slate-200/70 bg-white/80 backdrop-blur-md dark:border-slate-800/70 dark:bg-[#090d16]/80">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
        <BrandLogo to="/" />

        <nav className="hidden items-center gap-7 text-sm font-medium text-slate-600 md:flex dark:text-slate-300">
          <a href="#features" className="transition hover:text-brand-600 dark:hover:text-brand-400">
            Features
          </a>
          <a href="#how-it-works" className="transition hover:text-brand-600 dark:hover:text-brand-400">
            How it works
          </a>
          <a href="#stack" className="transition hover:text-brand-600 dark:hover:text-brand-400">
            Tech Stack
          </a>
        </nav>

        <div className="flex items-center gap-2.5">
          <ThemeToggle />
          {isAuthenticated ? (
            <Link to="/dashboard" className="btn-primary py-2">
              Dashboard
            </Link>
          ) : (
            <>
              <Link to="/login" className="btn-secondary hidden py-2 sm:inline-flex">
                Sign in
              </Link>
              <Link to="/register" className="btn-primary py-2">
                Get Started
              </Link>
            </>
          )}
        </div>
      </div>
    </header>
  );
}
