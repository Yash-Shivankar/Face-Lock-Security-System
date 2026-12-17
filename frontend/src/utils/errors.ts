import type { FetchBaseQueryError } from "@reduxjs/toolkit/query";
import type { SerializedError } from "@reduxjs/toolkit";

// Turn an RTK Query error into one readable sentence (API returns {error, detail} or field errors).
export function errorText(e: FetchBaseQueryError | SerializedError | undefined | unknown): string {
  if (!e) return "";
  const err = e as FetchBaseQueryError & SerializedError;
  if ("status" in err && err.data && typeof err.data === "object") {
    const d = err.data as Record<string, unknown>;
    if (typeof d.detail === "string") return d.detail;
    const first = Object.entries(d)[0];
    if (first) return `${first[0]}: ${Array.isArray(first[1]) ? first[1].join(" ") : String(first[1])}`;
  }
  if ("status" in err && err.status === "FETCH_ERROR") return "Server unreachable";
  return err.message ?? "Request failed";
}
