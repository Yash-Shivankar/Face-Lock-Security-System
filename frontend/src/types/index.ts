export type AccountType = "personal" | "organization";

export interface User {
  id: number;
  username: string;
  role: "admin" | "operator";
  organization_id: number | null;
  organization_name: string | null;
  account_type: AccountType | null;
  member_id: number | null;
}

export interface Organization {
  id: number;
  kind: AccountType;
  name: string;
  slug: string;
  unlock_mode: "face" | "card" | "both";
  match_threshold: number;
}

export interface Member {
  id: number;
  member_no: string;
  full_name: string;
  email?: string;
  is_active: boolean;
  consent_at: string | null;
  enrolled: boolean;
}

export interface AccessEvent {
  id: number;
  member: string | null;
  member_no: string | null;
  method: string;
  result: "granted" | "denied";
  trust: string;
  score: number | null;
  reason: string;
  created_at: string;
}

export interface Challenge {
  challenge_id: string;
  direction: "left" | "right";
  expires_in: number;
}

export interface VerifyResult {
  granted: boolean;
  reason: string;
  method: string;
  trust: string;
  score: number | null;
  member: { id: number; member_no: string; full_name: string } | null;
}

export interface AuditEntry {
  id: number;
  action: string;
  actor: string | null;
  detail: Record<string, unknown>;
  created_at: string;
}

export interface Page<T> {
  count: number;
  page: number;
  page_size: number;
  results: T[];
}

export type UnlockMode = "face" | "card" | "both";
export type Trust = "low" | "medium" | "high";

export interface Application {
  id: number;
  name: string;
  client_id: string;
  client_secret?: string | null; // only present right after create / rotate
  is_confidential: boolean;
  redirect_uris: string[];
  unlock_mode: "inherit" | UnlockMode;
  min_trust: Trust;
  allow_all_members: boolean;
  allowed_members: { id: number; member_no: string; full_name: string }[];
  is_active: boolean;
  created_at: string;
}

export interface ApplicationInput {
  name: string;
  redirect_uris: string[];
  is_confidential?: boolean;
  unlock_mode?: Application["unlock_mode"];
  min_trust?: Trust;
  allow_all_members?: boolean;
  allowed_member_ids?: number[];
  is_active?: boolean;
}

export interface AuthorizeInfo {
  application: string;
  organization: string;
  organization_kind: AccountType;
  mode: UnlockMode;
  required_trust: Trust;
  redirect_host: string;
}

export interface AuthorizeResult {
  granted: boolean;
  reason?: string;
  member?: string;
  trust?: Trust;
  redirect_to?: string;
}

export interface UnlockPayload {
  challenge_id?: string;
  frames?: string[];
  card_image?: string;
}

export interface ImportResult {
  created: number;
  skipped: number;
  errors: { line: number; error: string }[];
}

export type CardTemplate = "classic" | "modern" | "minimal" | "bold";

// Everything a tenant can change about its ID cards. The signed QR is deliberately not part of it.
export interface CardDesign {
  template: CardTemplate;
  primary_color: string;
  accent_color: string;
  background_color: string;
  text_color: string;
  header_text: string;
  card_title: string;
  footer_text: string;
  show_org_name: boolean;
  show_photo: boolean;
  show_member_no: boolean;
  show_expiry: boolean;
  show_back: boolean;
  back_text: string;
  has_logo: boolean;
}
