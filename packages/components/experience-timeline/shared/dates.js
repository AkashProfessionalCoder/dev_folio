const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

/** "2023-04" -> "Apr 2023"; "2023" -> "2023"; anything else is shown as written. */
export function formatDate(value) {
  if (!value) return "";
  const match = /^(\d{4})(?:-(\d{2}))?/.exec(value);
  if (!match) return value;
  const [, year, month] = match;
  return month ? `${MONTHS[Number(month) - 1] ?? ""} ${year}`.trim() : year;
}

export function formatRange(start, end) {
  const from = formatDate(start);
  const to = end ? formatDate(end) : "Present";
  return from ? `${from} – ${to}` : to;
}
