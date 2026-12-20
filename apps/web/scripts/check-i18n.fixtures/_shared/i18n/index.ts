// Minimal i18n API stub for checker fixtures (excluded from scanning as src/i18n).
export function t(key: string, params?: Record<string, string | number>): string { void key; void params; return ""; }
export function enumLabel(group: string, raw: string | null | undefined): string { void group; return String(raw ?? ""); }
export function enumOptions(group: string): ReadonlyArray<{ value: string; label: string }> { void group; return []; }
export function formatApiError(error: unknown): { title: string } { void error; return { title: "" }; }
export function formatCalendarDate(date: string | null, precision: "day" | "month" | null): string { void date; void precision; return ""; }
export function formatDateRange(start: string | null, sp: "day" | "month" | null, end: string | null, ep: "day" | "month" | null, current: boolean): string { void start; void sp; void end; void ep; void current; return ""; }
export function formatInstant(iso: string | null | undefined): string { void iso; return ""; }
export function formatUnixSeconds(seconds: string | number | null | undefined): string | null { void seconds; return null; }
export function formatBytes(bytes: number | null): string { void bytes; return ""; }
export function formatNumber(value: number | null): string { void value; return ""; }
export function hasMessage(key: string): boolean { void key; return false; }
