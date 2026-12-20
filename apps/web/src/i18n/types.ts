import type { Catalog } from "./messages/zh-CN.types";

type NonEnum = Omit<Catalog, "enums">;
type LeafPaths<T, P extends string = ""> = {
  [K in keyof T]: K extends string
    ? T[K] extends string
      ? P extends "" ? K : `${P}.${K}`
      : LeafPaths<T[K], P extends "" ? K : `${P}.${K}`>
    : never;
}[keyof T];

export type MessageKey = LeafPaths<NonEnum>;

type ValueAt<T, P extends string> = P extends `${infer H}.${infer R}`
  ? H extends keyof T
    ? ValueAt<T[H], R>
    : never
  : P extends keyof T
    ? T[P]
    : never;

export type MessageValue<K extends MessageKey> = Extract<ValueAt<Catalog, K>, string>;
export type ParamsOf<S extends string> = S extends `${string}{${infer P}}${infer R}`
  ? P | ParamsOf<R>
  : never;
export type ParamsFor<K extends MessageKey> = Record<ParamsOf<MessageValue<K>>, string | number>;
export type EnumGroup = keyof Catalog["enums"];
export type EnumValue<G extends EnumGroup> = Catalog["enums"][G][number]["value"];
export type EnumOption<G extends EnumGroup> = Catalog["enums"][G][number];
export type ErrorCode = keyof Catalog["errors"]["codes"];
