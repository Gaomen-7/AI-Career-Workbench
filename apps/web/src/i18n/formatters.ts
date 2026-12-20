import { DATE_PATTERN, INSTANT_PATTERN } from "./config";
import { t } from "./index";

function isLeapYear(year: number): boolean {
  return (year % 4 === 0 && year % 100 !== 0) || year % 400 === 0;
}

function daysInMonth(year: number, month: number): number {
  if (month === 2) return isLeapYear(year) ? 29 : 28;
  if ([4, 6, 9, 11].includes(month)) return 30;
  return 31;
}

function warnField(field: string): void {
  if (process.env.NODE_ENV !== "production") {
    console.warn("invalid formatter input", field);
  }
}

export function formatCalendarDate(
  date: string | null,
  precision: "day" | "month" | null,
): string {
  if (date == null || precision == null) return t("common.unknownDate");
  if (typeof date !== "string") return t("common.invalidDate");
  const match = DATE_PATTERN.exec(date);
  if (!match) {
    warnField("calendarDate");
    return t("common.invalidDate");
  }
  const year = Number(match[1]);
  const month = Number(match[2]);
  const day = Number(match[3]);
  if (year < 1000 || year > 9999 || month < 1 || month > 12) {
    warnField("calendarDate");
    return t("common.invalidDate");
  }
  if (day < 1 || day > daysInMonth(year, month)) {
    warnField("calendarDate");
    return t("common.invalidDate");
  }
  if (precision === "month") {
    if (day !== 1) {
      warnField("calendarDate");
      return t("common.invalidDate");
    }
    return `${String(year).padStart(4, "0")}/${String(month).padStart(2, "0")}`;
  }
  return `${String(year).padStart(4, "0")}/${String(month).padStart(2, "0")}/${String(day).padStart(2, "0")}`;
}

export function formatDateRange(
  start: string | null,
  startPrecision: "day" | "month" | null,
  end: string | null,
  endPrecision: "day" | "month" | null,
  isCurrent: boolean,
): string {
  const hasStart = start != null && startPrecision != null;
  const hasEnd = end != null && endPrecision != null;
  if (hasStart) {
    const startText = formatCalendarDate(start, startPrecision);
    if (isCurrent) return t("common.dateRangeOpen", { start: startText });
    if (hasEnd) {
      return t("common.dateRange", { start: startText, end: formatCalendarDate(end, endPrecision) });
    }
    return t("common.dateRangeEndUnknown", { start: startText });
  }
  if (isCurrent) return t("common.dateRangeStartUnknownOpen");
  if (hasEnd) {
    return t("common.dateRangeStartUnknown", { end: formatCalendarDate(end, endPrecision) });
  }
  return t("common.dateRangeBothUnknown");
}

export function formatInstant(iso: string | null | undefined): string {
  if (iso == null) return t("common.unknownValue");
  if (typeof iso !== "string" || iso === "") {
    warnField("instant");
    return t("common.invalidTime");
  }
  const match = INSTANT_PATTERN.exec(iso);
  if (!match) {
    warnField("instant");
    return t("common.invalidTime");
  }
  const year = Number(match[1]);
  const month = Number(match[2]);
  const day = Number(match[3]);
  const hour = Number(match[4]);
  const minute = Number(match[5]);
  const second = Number(match[6]);
  const fraction = match[7] ?? "";
  const offset = match[8];
  if (
    year < 1000 ||
    year > 9999 ||
    month < 1 ||
    month > 12 ||
    day < 1 ||
    day > daysInMonth(year, month) ||
    hour > 23 ||
    minute > 59 ||
    second > 59
  ) {
    warnField("instant");
    return t("common.invalidTime");
  }
  let offsetMinutes = 0;
  if (offset !== "Z") {
    const sign = offset.startsWith("-") ? -1 : 1;
    const oh = Number(offset.slice(1, 3));
    const om = Number(offset.slice(4, 6));
    if (oh > 14 || om > 59 || (oh === 14 && om !== 0)) {
      warnField("instant");
      return t("common.invalidTime");
    }
    offsetMinutes = sign * (oh * 60 + om);
  }
  const millis = Number((fraction + "000").slice(0, 3));
  const dt = new Date(0);
  dt.setUTCFullYear(year, month - 1, day);
  dt.setUTCHours(hour, minute, second, millis);
  const epoch = dt.getTime() - offsetMinutes * 60_000;
  const local = new Date(epoch);
  if (Number.isNaN(local.getTime())) {
    warnField("instant");
    return t("common.invalidTime");
  }
  return new Intl.DateTimeFormat("zh-CN", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hour12: false,
    hourCycle: "h23",
  }).format(local);
}

const UNIX_SECONDS_PATTERN = /^-?(0|[1-9][0-9]*)$/;
const UNIX_SECONDS_MIN = -8640000000000n;
const UNIX_SECONDS_MAX = 8640000000000n;

export function formatUnixSeconds(seconds: string | number | null | undefined): string | null {
  if (seconds === null || seconds === undefined) return null;
  let normalized: string;
  if (typeof seconds === "string") {
    if (!UNIX_SECONDS_PATTERN.test(seconds)) return null;
    normalized = seconds;
  } else if (typeof seconds === "number") {
    if (!Number.isSafeInteger(seconds)) return null;
    normalized = String(seconds);
  } else {
    return null;
  }
  let sec: bigint;
  try {
    sec = BigInt(normalized);
  } catch {
    return null;
  }
  if (sec < UNIX_SECONDS_MIN || sec > UNIX_SECONDS_MAX) return null;
  const ms = Number(sec) * 1000;
  if (!Number.isFinite(ms)) return null;
  const date = new Date(ms);
  if (Number.isNaN(date.getTime())) return null;
  return new Intl.DateTimeFormat("zh-CN", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hour12: false,
    hourCycle: "h23",
  }).format(date);
}

export function formatBytes(bytes: number | null): string {
  if (bytes === null || typeof bytes !== "number" || !Number.isFinite(bytes) || bytes < 0) {
    return t("common.unknownValue");
  }
  if (bytes < 1024) {
    const value = new Intl.NumberFormat("zh-CN", {
      minimumFractionDigits: 0,
      maximumFractionDigits: 0,
    }).format(bytes);
    return `${value} ${t("units.byte")}`;
  }
  if (bytes < 1024 * 1024) {
    const value = new Intl.NumberFormat("zh-CN", {
      minimumFractionDigits: 1,
      maximumFractionDigits: 1,
    }).format(bytes / 1024);
    return `${value} ${t("units.kib")}`;
  }
  const value = new Intl.NumberFormat("zh-CN", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(bytes / (1024 * 1024));
  return `${value} ${t("units.mib")}`;
}

export function formatNumber(value: number | null): string {
  if (value === null) return t("common.unknownValue");
  if (typeof value !== "number" || !Number.isFinite(value)) return t("common.unknownValue");
  return new Intl.NumberFormat("zh-CN").format(value);
}
