export function isValidHttpUrl(value) {
  try {
    const parsed = new URL(value.trim());
    return parsed.protocol === "http:" || parsed.protocol === "https:";
  } catch {
    return false;
  }
}

export function isValidAlias(value) {
  if (!value || !value.trim()) return true;
  return /^[a-zA-Z0-9][a-zA-Z0-9_-]{2,49}$/.test(value.trim());
}
