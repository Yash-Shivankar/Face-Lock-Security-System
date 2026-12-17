import { createSlice, type PayloadAction } from "@reduxjs/toolkit";
import type { User } from "../types";

// Auth lives in Redux so every component and the API layer read one source of truth.
// Tokens are mirrored to localStorage (see store/index.ts) so a page refresh keeps you signed in.
export interface AuthState {
  access: string | null;
  refresh: string | null;
  user: User | null;
}

const STORAGE_KEY = "facelock.auth";

function load(): AuthState {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) {
      const s = JSON.parse(raw) as Partial<AuthState>;
      return { access: s.access ?? null, refresh: s.refresh ?? null, user: null };
    }
  } catch { /* corrupted storage: start signed out */ }
  return { access: null, refresh: null, user: null };
}

const authSlice = createSlice({
  name: "auth",
  initialState: load,
  reducers: {
    tokensReceived(state, action: PayloadAction<{ access: string; refresh?: string }>) {
      state.access = action.payload.access;
      if (action.payload.refresh) state.refresh = action.payload.refresh;
    },
    userLoaded(state, action: PayloadAction<User>) {
      state.user = action.payload;
    },
    loggedOut() {
      return { access: null, refresh: null, user: null };
    },
  },
});

export const { tokensReceived, userLoaded, loggedOut } = authSlice.actions;
export const authReducer = authSlice.reducer;
export const persistAuth = (s: AuthState) =>
  localStorage.setItem(STORAGE_KEY, JSON.stringify({ access: s.access, refresh: s.refresh }));
