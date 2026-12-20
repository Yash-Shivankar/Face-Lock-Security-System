// Centralized API store: every backend call is declared here once (RTK Query).
// Components use the generated hooks; caching, loading/error state, de-duplication and
// cache invalidation (tags) are handled in one place instead of in each page.
import { createApi, fetchBaseQuery, type BaseQueryFn, type FetchArgs, type FetchBaseQueryError } from "@reduxjs/toolkit/query/react";
import { loggedOut, tokensReceived, userLoaded } from "../store/authSlice";
import type { RootState } from "../store";
import type {
  AccessEvent, CardDesign, ImportResult, Application, ApplicationInput, AuditEntry, AuthorizeInfo, AuthorizeResult, Challenge, Member,
  Organization, Page, UnlockPayload, User, VerifyResult,
} from "../types";

type OidcParams = Record<string, string>;

const rawBaseQuery = fetchBaseQuery({
  baseUrl: "/api",
  prepareHeaders: (headers, { getState }) => {
    const token = (getState() as RootState).auth.access;
    if (token) headers.set("Authorization", `Bearer ${token}`);
    return headers;
  },
});

// On 401, try the refresh token once, then retry; if that fails, sign out.
let refreshing: Promise<boolean> | null = null;
const baseQuery: BaseQueryFn<string | FetchArgs, unknown, FetchBaseQueryError> = async (args, api, extra) => {
  let result = await rawBaseQuery(args, api, extra);
  const refresh = (api.getState() as RootState).auth.refresh;
  if (result.error?.status === 401 && refresh) {
    refreshing ??= (async () => {
      const r = await rawBaseQuery({ url: "/auth/refresh/", method: "POST", body: { refresh } }, api, extra);
      const access = (r.data as { access?: string } | undefined)?.access;
      if (access) api.dispatch(tokensReceived({ access }));
      else api.dispatch(loggedOut());
      return !!access;
    })().finally(() => { refreshing = null; });
    if (await refreshing) result = await rawBaseQuery(args, api, extra);
  }
  return result;
};

const blobToDataUrl = (b: Blob) =>
  new Promise<string>((res, rej) => { const r = new FileReader(); r.onload = () => res(String(r.result)); r.onerror = rej; r.readAsDataURL(b); });

export const api = createApi({
  reducerPath: "api",
  baseQuery,
  tagTypes: ["Me", "Org", "Member", "Events", "Audit", "App", "CardDesign"],
  endpoints: (b) => ({
    // ---- auth
    login: b.mutation<{ access: string; refresh: string }, { username: string; password: string }>({
      query: (body) => ({ url: "/auth/login/", method: "POST", body }),
      async onQueryStarted(_, { dispatch, queryFulfilled }) {
        const { data } = await queryFulfilled;
        dispatch(tokensReceived(data));
        dispatch(api.util.invalidateTags(["Me"]));
      },
    }),
    registerPersonal: b.mutation<{ access: string; refresh: string; user: User },
      { username: string; password: string; email: string; full_name: string; consent: boolean }>({
      query: (body) => ({ url: "/auth/register/personal/", method: "POST", body }),
      async onQueryStarted(_, { dispatch, queryFulfilled }) {
        const { data } = await queryFulfilled;
        dispatch(tokensReceived(data));
        dispatch(userLoaded(data.user));
      },
    }),
    registerOrganization: b.mutation<{ access: string; refresh: string; user: User },
      { username: string; password: string; email: string; organization_name: string; consent: boolean }>({
      query: (body) => ({ url: "/auth/register/organization/", method: "POST", body }),
      async onQueryStarted(_, { dispatch, queryFulfilled }) {
        const { data } = await queryFulfilled;
        dispatch(tokensReceived(data));
        dispatch(userLoaded(data.user));
      },
    }),
    me: b.query<User, void>({
      query: () => "/auth/me/",
      providesTags: ["Me"],
      async onQueryStarted(_, { dispatch, queryFulfilled }) {
        try { dispatch(userLoaded((await queryFulfilled).data)); } catch { /* handled by baseQuery */ }
      },
    }),

    // ---- organization
    getOrganization: b.query<Organization, void>({ query: () => "/organization/", providesTags: ["Org"] }),
    updateOrganization: b.mutation<Organization, Partial<Pick<Organization, "unlock_mode" | "match_threshold" | "name">>>({
      query: (body) => ({ url: "/organization/", method: "PATCH", body }),
      invalidatesTags: ["Org", "Events"],
    }),

    // ---- members
    listMembers: b.query<Page<Member>, { q?: string; page?: number }>({
      query: ({ q = "", page = 1 }) => ({ url: "/members/", params: { q, page } }),
      providesTags: (r) => [
        ...(r?.results.map((m) => ({ type: "Member" as const, id: m.id })) ?? []),
        { type: "Member", id: "LIST" },
      ],
    }),
    getMember: b.query<Member, number>({ query: (id) => `/members/${id}/`, providesTags: (_r, _e, id) => [{ type: "Member", id }] }),
    createMember: b.mutation<Member, { member_no: string; full_name: string; email?: string; consent: boolean }>({
      query: (body) => ({ url: "/members/", method: "POST", body }),
      invalidatesTags: [{ type: "Member", id: "LIST" }, "Events"],
    }),
    importMembers: b.mutation<ImportResult, { csv: string; consent: boolean }>({
      query: (body) => ({ url: "/members/import/", method: "POST", body }),
      invalidatesTags: [{ type: "Member", id: "LIST" }, "Events", "Audit"],
    }),
    deleteMember: b.mutation<void, number>({
      query: (id) => ({ url: `/members/${id}/`, method: "DELETE" }),
      invalidatesTags: (_r, _e, id) => [{ type: "Member", id }, { type: "Member", id: "LIST" }, "Events", "Audit"],
    }),
    enrollFaces: b.mutation<{ templates: number }, { id: number; images: string[] }>({
      query: ({ id, images }) => ({ url: `/enrollment/${id}/`, method: "POST", body: { images, replace: true } }),
      invalidatesTags: (_r, _e, { id }) => [{ type: "Member", id }, { type: "Member", id: "LIST" }, "Audit"],
    }),
    createEnrolLink: b.mutation<{ token: string; path: string; expires_in: number }, number>({
      query: (id) => ({ url: `/enrollment/${id}/link/`, method: "POST" }),
      invalidatesTags: ["Audit"],
    }),
    getEnrolLink: b.query<{ full_name: string; member_no: string; organization: string }, string>({
      query: (token) => `/enrollment/self/${token}/`,
    }),
    selfEnroll: b.mutation<{ templates: number }, { token: string; consent: boolean; images: string[] }>({
      query: ({ token, ...body }) => ({ url: `/enrollment/self/${token}/`, method: "POST", body }),
    }),
    deleteBiometrics: b.mutation<{ deleted: number }, number>({
      query: (id) => ({ url: `/enrollment/${id}/`, method: "DELETE" }),
      invalidatesTags: (_r, _e, id) => [{ type: "Member", id }, { type: "Member", id: "LIST" }, "Audit"],
    }),
    // The card is a PNG; it is converted to a data URL so the Redux cache only holds serializable values.
    issueCard: b.mutation<string, number>({
      query: (id) => ({ url: `/cards/${id}/issue/`, method: "POST", responseHandler: async (r) => (r.ok ? blobToDataUrl(await r.blob()) : r.json()) }),
      invalidatesTags: ["Audit"],
    }),
    revokeCards: b.mutation<{ revoked: number }, number>({
      query: (id) => ({ url: `/cards/${id}/revoke/`, method: "POST" }),
      invalidatesTags: ["Audit"],
    }),

    // ---- ID card design (one per organization / personal account)
    getCardDesign: b.query<CardDesign, void>({ query: () => "/cards/design/", providesTags: ["CardDesign"] }),
    updateCardDesign: b.mutation<CardDesign, Partial<Omit<CardDesign, "has_logo">>>({
      query: (body) => ({ url: "/cards/design/", method: "PATCH", body }),
      invalidatesTags: ["CardDesign", "Audit"],
    }),
    setCardLogo: b.mutation<CardDesign, string>({
      query: (logo) => ({ url: "/cards/design/logo/", method: "PUT", body: { logo } }),
      invalidatesTags: ["CardDesign", "Audit"],
    }),
    removeCardLogo: b.mutation<CardDesign, void>({
      query: () => ({ url: "/cards/design/logo/", method: "DELETE" }),
      invalidatesTags: ["CardDesign", "Audit"],
    }),
    // Renders the unsaved draft on the server with the real card renderer, so the preview is exactly what gets issued.
    previewCard: b.mutation<string, { design: Partial<CardDesign>; side: "front" | "back" }>({
      query: (body) => ({ url: "/cards/design/preview/", method: "POST", body, responseHandler: async (r) => (r.ok ? blobToDataUrl(await r.blob()) : r.json()) }),
    }),
    // The reverse side of the saved design (no member data on it).
    getCardBack: b.mutation<string, void>({
      query: () => ({ url: "/cards/design/preview/", method: "POST", body: { side: "back" }, responseHandler: async (r) => (r.ok ? blobToDataUrl(await r.blob()) : r.json()) }),
    }),

    // ---- activity
    listEvents: b.query<{ summary: { granted: number; denied: number; members: number }; events: AccessEvent[] }, string | void>({
      query: (result) => ({ url: "/access-events/", params: result ? { result } : undefined }),
      providesTags: ["Events"],
    }),
    listAudit: b.query<AuditEntry[], void>({ query: () => "/audit/", providesTags: ["Audit"] }),

    // ---- applications protected by FaceLock
    listApplications: b.query<Application[], void>({
      query: () => "/applications/",
      providesTags: (r) => [...(r?.map((a) => ({ type: "App" as const, id: a.id })) ?? []), { type: "App", id: "LIST" }],
    }),
    createApplication: b.mutation<Application, ApplicationInput>({
      query: (body) => ({ url: "/applications/", method: "POST", body }),
      invalidatesTags: [{ type: "App", id: "LIST" }, "Audit"],
    }),
    updateApplication: b.mutation<Application, { id: number } & Partial<ApplicationInput>>({
      query: ({ id, ...body }) => ({ url: `/applications/${id}/`, method: "PATCH", body }),
      invalidatesTags: (_r, _e, { id }) => [{ type: "App", id }, "Audit"],
    }),
    deleteApplication: b.mutation<void, number>({
      query: (id) => ({ url: `/applications/${id}/`, method: "DELETE" }),
      invalidatesTags: (_r, _e, id) => [{ type: "App", id }, { type: "App", id: "LIST" }, "Audit"],
    }),
    rotateSecret: b.mutation<{ client_secret: string }, number>({
      query: (id) => ({ url: `/applications/${id}/rotate-secret/`, method: "POST" }),
      invalidatesTags: ["Audit"],
    }),

    // ---- "Sign in with FaceLock" screen (public: the face / card is the login)
    authorizeInfo: b.query<AuthorizeInfo, OidcParams>({ query: (params) => ({ url: "/oidc/authorize/info/", params }) }),
    authorizeChallenge: b.mutation<Challenge, OidcParams>({
      query: (params) => ({ url: "/oidc/authorize/challenge/", method: "POST", body: { params } }),
    }),
    authorize: b.mutation<AuthorizeResult, { params: OidcParams } & UnlockPayload>({
      query: (body) => ({ url: "/oidc/authorize/", method: "POST", body }),
    }),

    // ---- unlock
    startChallenge: b.mutation<Challenge, void>({ query: () => ({ url: "/verify/challenge/", method: "POST" }) }),
    verify: b.mutation<VerifyResult, { challenge_id?: string; frames?: string[]; card_image?: string; qr_token?: string }>({
      query: (body) => ({ url: "/verify/", method: "POST", body }),
      invalidatesTags: ["Events"],
    }),
  }),
});

export const {
  useLoginMutation, useRegisterPersonalMutation, useRegisterOrganizationMutation, useMeQuery,
  useGetOrganizationQuery, useUpdateOrganizationMutation,
  useListMembersQuery, useGetMemberQuery, useCreateMemberMutation, useCreateEnrolLinkMutation, useGetEnrolLinkQuery, useSelfEnrollMutation, useImportMembersMutation, useDeleteMemberMutation,
  useGetCardDesignQuery, useUpdateCardDesignMutation, useSetCardLogoMutation, useRemoveCardLogoMutation, usePreviewCardMutation, useGetCardBackMutation,
  useEnrollFacesMutation, useDeleteBiometricsMutation, useIssueCardMutation, useRevokeCardsMutation,
  useListEventsQuery, useListAuditQuery, useStartChallengeMutation, useVerifyMutation,
  useListApplicationsQuery, useCreateApplicationMutation, useUpdateApplicationMutation, useDeleteApplicationMutation,
  useRotateSecretMutation, useAuthorizeInfoQuery, useAuthorizeChallengeMutation, useAuthorizeMutation,
} = api;
