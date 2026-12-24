/**
 * Client-side checks that mirror the API's, so mistakes show next to the field
 * before an autosave is refused. The API checks again; these are for people.
 */

/** Links must be web, mail or phone links (same rule as services/urls.py). */
export function linkProblem(value: unknown): string | null {
  if (typeof value !== "string" || !value.trim()) return null;
  const v = value.trim();
  if (/^(https?:\/\/|mailto:|tel:|asset:\/\/)/i.test(v)) return null;
  if (/^[\w.-]+\.[a-z]{2,}(\/|$)/i.test(v)) return "Add https:// at the start.";
  return "Use a link that starts with https://, mailto: or tel:.";
}

/** JSON Resume dates: YYYY, YYYY-MM or YYYY-MM-DD with a real month and day. */
export function dateProblem(value: unknown): string | null {
  if (typeof value !== "string" || !value.trim()) return null;
  const m = /^(\d{4})(?:-(\d{2})(?:-(\d{2}))?)?$/.exec(value.trim());
  if (!m) return "Use YYYY-MM, for example 2024-03.";
  const month = m[2] ? Number(m[2]) : 1;
  const day = m[3] ? Number(m[3]) : 1;
  if (month < 1 || month > 12) return "The month must be between 01 and 12.";
  if (day < 1 || day > new Date(Number(m[1]), month, 0).getDate()) return "That day doesn't exist in that month.";
  return null;
}
