import { useEffect, useRef, useState } from "react";
import { Notice } from "../components/Notice";
import { useDebounced } from "../hooks/useDebounced";
import {
  useGetCardDesignQuery, usePreviewCardMutation, useRemoveCardLogoMutation, useSetCardLogoMutation, useUpdateCardDesignMutation,
} from "../services/api";
import type { CardDesign, CardTemplate } from "../types";
import { errorText } from "../utils/errors";
import { readFileAsDataUrl } from "../utils/files";

type Draft = Omit<CardDesign, "has_logo">;
const TEMPLATES: { id: CardTemplate; label: string }[] = [
  { id: "classic", label: "Classic" }, { id: "modern", label: "Modern" }, { id: "minimal", label: "Minimal" }, { id: "bold", label: "Bold" },
];
const COLORS: { key: keyof Draft; label: string }[] = [
  { key: "primary_color", label: "Main colour" }, { key: "accent_color", label: "Accent" },
  { key: "background_color", label: "Background" }, { key: "text_color", label: "Text" },
];
const TOGGLES: { key: keyof Draft; label: string }[] = [
  { key: "show_org_name", label: "Show name in header" }, { key: "show_photo", label: "Show photo" },
  { key: "show_member_no", label: "Show member number" }, { key: "show_expiry", label: "Show expiry date" },
];

// Designer for the signed-in tenant's ID cards (an organization, or a personal account).
// The preview is rendered by the server with the same code that issues real cards.
export default function CardDesignPage() {
  const { data: saved } = useGetCardDesignQuery();
  const [save, saving] = useUpdateCardDesignMutation();
  const [setLogo, settingLogo] = useSetCardLogoMutation();
  const [removeLogo] = useRemoveCardLogoMutation();
  const [preview, previewing] = usePreviewCardMutation();
  const [draft, setDraft] = useState<Draft | null>(null);
  const [side, setSide] = useState<"front" | "back">("front");
  const [image, setImage] = useState("");
  const [uploadError, setUploadError] = useState("");
  const latest = useRef(0);

  useEffect(() => { if (saved) { const { has_logo: _h, ...rest } = saved; setDraft(rest); } }, [saved]);
  const debounced = useDebounced(draft, 350);

  useEffect(() => {
    if (!debounced) return;
    const n = ++latest.current;
    preview({ design: debounced, side }).then((r) => { if (n === latest.current && "data" in r && r.data) setImage(r.data); });
  }, [debounced, side, saved?.has_logo, preview]);

  if (!saved || !draft) return <p>Loading…</p>;
  const set = <K extends keyof Draft>(k: K, v: Draft[K]) => setDraft({ ...draft, [k]: v });
  const { has_logo: _x, ...savedDraft } = saved;
  const dirty = JSON.stringify(savedDraft) !== JSON.stringify(draft);

  async function onLogo(file?: File) {
    setUploadError("");
    if (!file) return;
    if (file.size > 2 * 1024 * 1024) { setUploadError("Logo must be 2 MB or smaller"); return; }
    await setLogo(await readFileAsDataUrl(file));
  }

  return (
    <section>
      <h2>ID card design</h2>
      <p className="muted">Make your cards look like yours. The QR code and the face check are not affected by any of this: the QR always keeps its own white panel so cards stay scannable.</p>
      <div className="designer">
        <div className="panel">
          <h3>Template</h3>
          <div className="row">
            {TEMPLATES.map((t) => (
              <button key={t.id} className={draft.template === t.id ? "" : "ghost"} onClick={() => set("template", t.id)}>{t.label}</button>
            ))}
          </div>
          <h3>Colours</h3>
          <div className="colors">
            {COLORS.map((c) => (
              <label key={c.key}>{c.label}
                <input type="color" value={draft[c.key] as string} onChange={(e) => set(c.key, e.target.value as never)} />
              </label>
            ))}
          </div>
          <h3>Logo</h3>
          <div className="row">
            <input type="file" accept="image/png,image/jpeg,image/webp" onChange={(e) => { void onLogo(e.target.files?.[0]); e.target.value = ""; }} />
            {saved.has_logo && <button className="ghost" onClick={() => removeLogo()}>Remove logo</button>}
          </div>
          {settingLogo.isLoading && <p className="muted">Uploading…</p>}
          {(uploadError || settingLogo.error) && <Notice kind="error">{uploadError || errorText(settingLogo.error)}</Notice>}
          <h3>Text</h3>
          <label>Header (blank = your name)
            <input maxLength={60} value={draft.header_text} onChange={(e) => set("header_text", e.target.value)} />
          </label>
          <label>Card title
            <input maxLength={30} value={draft.card_title} onChange={(e) => set("card_title", e.target.value)} />
          </label>
          <label>Footer note
            <input maxLength={120} value={draft.footer_text} onChange={(e) => set("footer_text", e.target.value)} />
          </label>
          <h3>What to show</h3>
          {TOGGLES.map((t) => (
            <label key={t.key} className="check">
              <input type="checkbox" checked={draft[t.key] as boolean} onChange={(e) => set(t.key, e.target.checked as never)} />&nbsp;{t.label}
            </label>
          ))}
          <label className="check">
            <input type="checkbox" checked={draft.show_back} onChange={(e) => set("show_back", e.target.checked)} />&nbsp;Add a back side (rules, contact, return address)
          </label>
          {draft.show_back && (
            <label>Back side text
              <textarea rows={4} maxLength={300} value={draft.back_text} onChange={(e) => set("back_text", e.target.value)} />
            </label>
          )}
          <div className="row">
            <button disabled={!dirty || saving.isLoading} onClick={() => save(draft)}>Save design</button>
            <button className="ghost" disabled={!dirty} onClick={() => setDraft(savedDraft)}>Discard changes</button>
          </div>
          {saving.isSuccess && !dirty && <Notice kind="ok">Saved. New cards use this design; cards already issued are not changed.</Notice>}
          {saving.error && <Notice kind="error">{errorText(saving.error)}</Notice>}
        </div>

        <div className="panel">
          <div className="row">
            <button className={side === "front" ? "" : "ghost"} onClick={() => setSide("front")}>Front</button>
            <button className={side === "back" ? "" : "ghost"} onClick={() => setSide("back")}>Back</button>
            {previewing.isLoading && <span className="muted">updating…</span>}
          </div>
          {image && <img className="card-img" src={image} alt={`Card ${side} preview`} />}
          {previewing.error && <Notice kind="error">{errorText(previewing.error)}</Notice>}
          <p className="muted">Preview uses sample data. The QR here is a placeholder and will not unlock anything.</p>
        </div>
      </div>
    </section>
  );
}
