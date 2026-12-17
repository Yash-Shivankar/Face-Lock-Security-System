import { configureStore, createListenerMiddleware, isAnyOf } from "@reduxjs/toolkit";
import { setupListeners } from "@reduxjs/toolkit/query";
import { useDispatch, useSelector } from "react-redux";
import { api } from "../services/api";
import { authReducer, loggedOut, persistAuth, tokensReceived } from "./authSlice";

// Side effects of auth changes live in one listener instead of in components:
// tokens are saved to localStorage, and signing out wipes every cached API response.
const authListener = createListenerMiddleware();
authListener.startListening({
  matcher: isAnyOf(tokensReceived, loggedOut),
  effect: (action, { getState, dispatch }) => {
    persistAuth((getState() as { auth: Parameters<typeof persistAuth>[0] }).auth);
    if (loggedOut.match(action)) dispatch(api.util.resetApiState());
  },
});

export const store = configureStore({
  reducer: { auth: authReducer, [api.reducerPath]: api.reducer },
  middleware: (getDefault) => getDefault().prepend(authListener.middleware).concat(api.middleware),
});

setupListeners(store.dispatch); // refetch on window focus / reconnect

export type RootState = ReturnType<typeof store.getState>;
export type AppDispatch = typeof store.dispatch;
export const useAppDispatch = useDispatch.withTypes<AppDispatch>();
export const useAppSelector = useSelector.withTypes<RootState>();
export const signOut = () => store.dispatch(loggedOut());
