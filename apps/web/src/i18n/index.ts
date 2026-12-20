import zhCN from "./messages/zh-CN.json";
import { SAFE_CODE_PATTERN, SAFE_ERROR_CODE_PATTERN, SAFE_REQUEST_ID_PATTERN } from "./config";
import type { EnumGroup, EnumOption, ErrorCode, MessageKey, MessageValue, ParamsFor, ParamsOf } from "./types";

type Messages = Record<string, unknown>;

const catalog = zhCN as unknown as Messages;
const enumCatalog = zhCN.enums as Record<string, ReadonlyArray<{ value: string; label: string }>>;
const enumMaps = new Map<string, Map<string, string>>();
for (const [group, entries] of Object.entries(enumCatalog)) {
  const map = new Map<string, string>();
  for (const entry of entries) map.set(entry.value, entry.label);
  enumMaps.set(group, map);
}

function lookup(key: string): string | undefined {
  const parts = key.split(".");
  let current: unknown = catalog;
  for (const part of parts) {
    if (typeof current !== "object" || current === null) return undefined;
    if (!Object.prototype.hasOwnProperty.call(current, part)) return undefined;
    current = (current as Record<string, unknown>)[part];
  }
  return typeof current === "string" ? current : undefined;
}

function hasMessage(key: string): boolean {
  return lookup(key) !== undefined;
}

function render(template: string, params: Record<string, string | number> | undefined): string {
  const used = new Set<string>();
  const text = template.replace(/\{([A-Za-z0-9_]+)\}/g, (_match, name: string) => {
    used.add(name);
    if (params && Object.prototype.hasOwnProperty.call(params, name)) {
      const value = params[name];
      if (typeof value === "string" || typeof value === "number") return String(value);
    }
    if (process.env.NODE_ENV !== "production") {
      console.error("missing message param", name);
    }
    return `{${name}}`;
  });
  if (process.env.NODE_ENV !== "production" && params !== undefined) {
    for (const name of Object.keys(params)) {
      if (!used.has(name)) console.error("extra message param", name);
    }
  }
  return text;
}

export function t<K extends MessageKey>(
  key: K,
  ...args: ParamsOf<MessageValue<K>> extends never ? [] : [params: ParamsFor<K>]
): string {
  const template = lookup(key);
  if (template === undefined) {
    if (process.env.NODE_ENV !== "production") console.warn("unknown message key", key);
    return key;
  }
  const params = args[0] as Record<string, string | number> | undefined;
  if (params !== undefined) {
    for (const [name, value] of Object.entries(params)) {
      if (typeof value !== "string" && typeof value !== "number") {
        if (process.env.NODE_ENV !== "production") console.error("invalid message param", name);
      }
    }
  }
  return render(template, params);
}

export function enumOptions<G extends EnumGroup>(group: G): readonly EnumOption<G>[] {
  return (zhCN.enums[group] ?? []) as unknown as readonly EnumOption<G>[];
}

export function enumLabel(group: EnumGroup, raw: string | null | undefined): string {
  if (typeof raw !== "string" || !SAFE_CODE_PATTERN.test(raw)) {
    return t("common.unknownValue");
  }
  const label = enumMaps.get(group)?.get(raw);
  if (label !== undefined) return label;
  if (process.env.NODE_ENV !== "production") console.warn("unknown enum value", group, raw);
  return t("common.unknownValueWithCode", { code: raw });
}

function errorMessageForCode(code: string): string {
  if (!SAFE_ERROR_CODE_PATTERN.test(code)) return t("errors.unknown");
  const codes = zhCN.errors.codes as Record<string, string>;
  if (Object.prototype.hasOwnProperty.call(codes, code)) return codes[code as ErrorCode];
  return t("errors.unknownWithCode", { code });
}

export interface ApiErrorDisplay {
  title: string;
  detail?: string;
  requestId?: string;
}

export function formatApiError(error: unknown): ApiErrorDisplay {
  if (error instanceof Error && error.name === "ApiError") {
    const apiError = error as Error & { code?: unknown; status?: unknown; requestId?: unknown };
    const code = typeof apiError.code === "string" ? apiError.code : "";
    let title: string;
    if (!SAFE_ERROR_CODE_PATTERN.test(code)) {
      title = t("errors.unknown");
    } else {
      const httpMatch = /^http_(\d{3})$/.exec(code);
      if (httpMatch) {
        const status = Number(httpMatch[1]);
        title = status >= 100 && status <= 599 ? t("errors.httpStatus", { status }) : t("errors.unknownWithCode", { code });
      } else {
        title = errorMessageForCode(code);
      }
    }
    const result: ApiErrorDisplay = { title };
    if (typeof apiError.requestId === "string" && SAFE_REQUEST_ID_PATTERN.test(apiError.requestId)) {
      result.requestId = apiError.requestId;
    }
    return result;
  }
  if (error instanceof Error) {
    if (error.name === "TimeoutError" || error.name === "AbortError") {
      return { title: t("errors.timeout") };
    }
    if (error instanceof TypeError) return { title: t("errors.network") };
  }
  return { title: t("errors.unexpected") };
}

export { hasMessage };
export {
  formatCalendarDate,
  formatDateRange,
  formatInstant,
  formatUnixSeconds,
  formatBytes,
  formatNumber,
} from "./formatters";
export type { MessageKey, ParamsFor, EnumGroup, EnumOption, ErrorCode } from "./types";
