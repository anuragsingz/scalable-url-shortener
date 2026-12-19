import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi, beforeEach } from "vitest";
import App from "../App";
import { ToastProvider } from "../components/Toast";
import { AuthProvider } from "../context/AuthContext";
import { ThemeProvider } from "../context/ThemeContext";
import { urlService } from "../services/urlService";

vi.mock("../services/urlService", () => ({
  urlService: {
    createPublic: vi.fn(),
    create: vi.fn(),
    list: vi.fn().mockResolvedValue({ items: [], total: 0, page: 1, page_size: 10, total_pages: 1 }),
    get: vi.fn(),
    update: vi.fn(),
    remove: vi.fn(),
  },
}));

function renderApp(route = "/") {
  return render(
    <MemoryRouter initialEntries={[route]}>
      <ThemeProvider>
        <AuthProvider>
          <ToastProvider>
            <App />
          </ToastProvider>
        </AuthProvider>
      </ThemeProvider>
    </MemoryRouter>
  );
}

describe("SnipLink Frontend", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.clearAllMocks();
  });

  it("renders landing page and shortens a public URL", async () => {
    urlService.createPublic.mockResolvedValueOnce({
      original_url: "https://example.com/long/path",
      short_code: "abc1234",
      short_url: "http://localhost:8000/abc1234",
      custom_alias: null,
      expires_at: null,
      created_at: new Date().toISOString(),
    });

    const user = userEvent.setup();
    renderApp("/");

    expect(screen.getByText(/Short links built for/i)).toBeInTheDocument();

    const input = screen.getByLabelText(/Long URL to shorten/i);
    await user.type(input, "https://example.com/long/path");
    await user.click(screen.getByRole("button", { name: /Shorten URL/i }));

    await waitFor(() => {
      expect(urlService.createPublic).toHaveBeenCalledWith({
        original_url: "https://example.com/long/path",
      });
    });

    expect(screen.getByText("http://localhost:8000/abc1234")).toBeInTheDocument();
  });

  it("toggles dark mode cleanly", async () => {
    const user = userEvent.setup();
    renderApp("/");
    const toggle = screen.getByRole("button", { name: /Switch to dark mode/i });
    await user.click(toggle);
    expect(document.documentElement.classList.contains("dark")).toBe(true);
  });

  it("redirects unauthenticated dashboard visitors to login page", async () => {
    renderApp("/dashboard");
    await waitFor(() => {
      expect(screen.getByText(/Sign in to SnipLink/i)).toBeInTheDocument();
    });
  });

  it("renders 404 page for unknown routes", () => {
    renderApp("/some/unknown/page");
    expect(screen.getByText("404")).toBeInTheDocument();
    expect(screen.getByText(/Page or short link not found/i)).toBeInTheDocument();
  });
});
