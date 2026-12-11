/*
 * Copyright (c) 2026 MVdW-Software
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */

import { createHash } from "node:crypto";
import type { Store } from "./store.js";

export interface Cached {
  status: number;
  headers: Record<string, string>;
  body: Buffer;
  storedAt: number;
  /** Freshness lifetime in seconds. */
  maxAge: number;
}

/**
 * Who a cached answer belongs to. `player` is a verified player (shared by their devices) or a typed player name that
 * `security.allow-player-names` lets an unpaired client choose, `token` a verified token without a player, `unverified`
 * a token the proxy cannot check (no `MCD_JWT_SECRET`).
 */
export type ScopeKind = "anonymous" | "player" | "token" | "unverified";

/** Response headers that are kept; everything else the plugin sends is dropped. */
export const PASS_HEADERS = ["content-type", "cache-control", "etag", "vary", "content-language", "www-authenticate", "retry-after"];

/**
 * Headers the cache key already covers (scope, canonical language, typed player) or that the proxy never sends.
 * `X-MCDashboard-Player` is in the plugin's `Vary` on servers with `security.allow-player-names`; without it here,
 * every answer to such a server would be refused by `freshness` and caching would silently be off.
 */
const KEYED_VARY = new Set(["authorization", "accept-language", "accept-encoding", "x-mcdashboard-player", "x-mcdashboard-accept"]);

/**
 * The optional tile kinds an app says it can draw (`X-MCDashboard-Accept`), reduced to the ones the plugin knows, so the
 * cache and the plugin only ever see `actions` or nothing, never an arbitrary client string.
 */
export function canonicalAccept(header: string | undefined): string {
  return header !== undefined && header.slice(0, 256).split(",").some((t) => t.trim().toLowerCase() === "actions") ? "actions" : "";
}

/** Longest accepted `X-MCDashboard-Player`: a Minecraft name has 16 characters, a UUID 36. */
export const MAX_PLAYER_HEADER = 64;

/**
 * The typed player name as it belongs in the cache key: trimmed and lowercased, because the plugin resolves names
 * without regard to case, so `Steve` and `steve` are one player and must share one entry.
 */
export function canonicalPlayer(header: string | undefined): string {
  return (header ?? "").trim().toLowerCase();
}

export function pick(headers: Record<string, string | string[] | undefined>): Record<string, string> {
  const out: Record<string, string> = {};
  for (const h of PASS_HEADERS) {
    const v = headers[h];
    // Node refuses such values in writeHead; a cached entry with one would fail on every hit.
    if (typeof v === "string" && !/[^\t\x20-\x7e\x80-\xff]/.test(v)) out[h] = v;
  }
  return out;
}

/**
 * Freshness for a response, or null when it must not be stored.
 *
 * - Anonymous requests store only `public` answers; scoped ones (verified tokens and typed player names) also `private`
 *   answers, under their own scope.
 * - An answer for a token the proxy cannot verify is never stored: a random bearer token would otherwise let anyone
 *   fill the shared cache one entry at a time. Set `MCD_JWT_SECRET` to cache authenticated answers.
 * - Errors are remembered for `negativeTtlS`: `404` in any scope, `401` only where it cannot belong to another
 *   device's token, never `403` (the plugin answers it for a User-Agent it refuses, so one client could poison it
 *   for all), and nothing for unverified tokens.
 */
export function freshness(status: number, headers: Record<string, string>, kind: ScopeKind, negativeTtlS: number): number | null {
  const cc = (headers["cache-control"] ?? "").toLowerCase();
  if (/(^|,\s*)(no-store|no-cache)\b/.test(cc)) return null;
  const vary = (headers.vary ?? "").toLowerCase().split(",").map((v) => v.trim()).filter(Boolean);
  if (!vary.every((v) => KEYED_VARY.has(v))) return null;
  const isPrivate = /(^|,\s*)private\b/.test(cc);
  const isPublic = /(^|,\s*)public\b/.test(cc);
  if (isPrivate && kind === "anonymous") return null;
  if (status === 200) {
    if (kind === "unverified") return null;
    const m = /(?:^|,\s*)(?:s-maxage|max-age)=(\d+)/.exec(cc);
    if (!m || !(isPrivate || isPublic)) return null;
    const age = Number(m[1]);
    return age > 0 ? age : null;
  }
  if (negativeTtlS === 0 || kind === "unverified") return null;
  if (status === 404 || (status === 401 && kind !== "player")) return negativeTtlS;
  return null;
}

export class ResponseCache {
  constructor(private readonly store: Store, private readonly staleIfErrorS: number, private readonly maxBody: number) {}

  /**
   * `scope` is "" for anonymous requests, or the identity of the caller (`p:<player>`, `t:<token hash>` or the typed
   * name `n:<player>`); `player` is the canonical typed name from `X-MCDashboard-Player`.
   */
  static key(path: string, query: string, languages: string, scope = "", player = "", accept = ""): string {
    // `accept` is the canonical X-MCDashboard-Accept: an app that can draw action tiles gets different dashboards.
    const tail = accept ? `|${accept}` : "";
    return "c:" + createHash("sha256").update(`${path}?${query}|${languages}|${scope}|${player}${tail}`).digest("base64url").slice(0, 32);
  }

  async get(key: string): Promise<Cached | null> {
    const raw = await this.store.get(key);
    if (!raw) return null;
    try {
      const j = JSON.parse(raw.toString("utf8")) as Omit<Cached, "body"> & { body: string };
      return { ...j, body: Buffer.from(j.body, "base64") };
    } catch {
      return null;
    }
  }

  async put(key: string, entry: Cached): Promise<void> {
    if (entry.body.length > this.maxBody) return;
    const payload = Buffer.from(JSON.stringify({ ...entry, body: entry.body.toString("base64") }));
    await this.store.set(key, payload, (entry.maxAge + this.staleIfErrorS) * 1000);
  }

  static age(e: Cached, now = Date.now()): number {
    return Math.max(0, Math.floor((now - e.storedAt) / 1000));
  }

  static fresh(e: Cached, now = Date.now()): boolean {
    return ResponseCache.age(e, now) < e.maxAge;
  }

  /** Stale copies may be served while the plugin is failing, for a bounded time. */
  usableStale(e: Cached, now = Date.now()): boolean {
    return ResponseCache.age(e, now) < e.maxAge + this.staleIfErrorS;
  }
}
