import { useCallback, useState } from "react";

export function useCopy(timeoutMs = 2000) {
  const [copiedKey, setCopiedKey] = useState(null);

  const copy = useCallback(
    async (text, key = "default") => {
      try {
        await navigator.clipboard.writeText(text);
      } catch {
        // Fallback for non-HTTPS or older browsers
        const textarea = document.createElement("textarea");
        textarea.value = text;
        textarea.style.position = "fixed";
        textarea.style.opacity = "0";
        document.body.appendChild(textarea);
        textarea.select();
        document.execCommand("copy");
        document.body.removeChild(textarea);
      }
      setCopiedKey(key);
      window.setTimeout(() => {
        setCopiedKey((current) => (current === key ? null : current));
      }, timeoutMs);
    },
    [timeoutMs]
  );

  return { copiedKey, copy };
}
