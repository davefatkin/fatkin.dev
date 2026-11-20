/*
  Cover crop picker for Sveltia CMS. Replaces the plain select for
  image_anchor with one 3:2 thumbnail per option, cut from the post's cover
  the way Hugo's Fill does with that anchor (scale to cover, keep the
  anchored edge). "smart" shows the whole image instead: Hugo's smart crop
  runs at build time and cannot be reproduced exactly here.

  The options come from the field's "options" in config.json, so the list
  stays the one the tests check against layouts/_partials/feature-anchor.html.
  The stored value is the option string, exactly as the select saved it.
*/
(function () {
  const CMS = window.CMS;
  const React = CMS.React;
  const h = React.createElement;
  const { useEffect, useRef, useState } = React;

  const MIME = { webp: "image/webp", jpg: "image/jpeg", jpeg: "image/jpeg", png: "image/png", gif: "image/gif", avif: "image/avif" };

  // Same normalization as feature-anchor.html: "Top-Left" and "top left" match.
  const norm = (s) => String(s).toLowerCase().replace(/[\s_-]/g, "");

  const optionList = (field) => {
    const raw = field.get("options");
    const list = raw && raw.toJS ? raw.toJS() : raw || [];
    return list.map((o) => (typeof o === "object" ? { value: o.value, label: o.label || o.value } : { value: o, label: o }));
  };

  // A committed cover starts out as its repository path, which does not load
  // on the admin's origin, so read it as base64 unless it is already a blob.
  // getAsset may be a new function on every render (the entry prop changes
  // with each keystroke), so only a new path loads the cover again.
  function useCoverSrc(path, getAsset) {
    const [state, setState] = useState({ src: null, failed: false });
    const getAssetRef = useRef(getAsset);
    getAssetRef.current = getAsset;
    const ready = !!getAsset;
    useEffect(() => {
      setState({ src: null, failed: false });
      if (!path || !ready || /\.svg$/i.test(path)) return undefined;
      const asset = getAssetRef.current(path);
      if (!asset) {
        setState({ src: null, failed: true });
        return undefined;
      }
      if (/^(blob|data):/.test(asset.url)) {
        setState({ src: asset.url, failed: false });
        return undefined;
      }
      let live = true;
      const ext = (path.split(".").pop() || "").toLowerCase();
      asset.toBase64().then(
        (b64) => { if (live) setState({ src: `data:${MIME[ext] || "image/webp"};base64,${b64}`, failed: false }); },
        () => { if (live) setState({ src: null, failed: true }); },
      );
      return () => { live = false; };
    }, [path, ready]);
    return state;
  }

  const styles = {
    grid: { display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(132px, 1fr))", gap: "10px", margin: "4px 0" },
    tile: (on) => ({
      display: "flex", flexDirection: "column", gap: "6px", padding: "6px", margin: 0,
      font: "inherit", color: "inherit", textAlign: "left", cursor: "pointer",
      background: on ? "var(--sui-selected-background-color, rgba(26, 115, 232, 0.12))" : "transparent",
      border: "1px solid var(--sui-control-border-color, rgba(128, 128, 128, 0.4))",
      outline: on ? "3px solid var(--sui-primary-accent-color, #1a73e8)" : "none",
      outlineOffset: "-1px", borderRadius: "6px",
    }),
    frame: {
      position: "relative", width: "100%", aspectRatio: "3 / 2", overflow: "hidden", borderRadius: "3px",
      background: "repeating-conic-gradient(rgba(128, 128, 128, 0.18) 0 25%, transparent 0 50%) 0 0 / 12px 12px",
    },
    img: (fit, pos) => ({ position: "absolute", inset: 0, width: "100%", height: "100%", objectFit: fit, objectPosition: pos, display: "block" }),
    label: { fontSize: "0.85em", lineHeight: 1.3 },
    note: { fontSize: "0.85em", opacity: 0.75, margin: "0 0 6px" },
  };

  function CoverCropControl({ value, field, forID, entry, getAsset, onChange }) {
    const path = entry ? entry.getIn(["data", "image"]) : null;
    const { src, failed } = useCoverSrc(path, getAsset);
    const current = norm(value || "smart");
    const options = optionList(field);

    let note = null;
    if (!path) note = "Add a cover image to preview the crops.";
    else if (/\.svg$/i.test(path)) note = "SVG covers are shown uncropped, so any choice looks the same.";
    else if (failed) note = "Could not load the cover, so the crops cannot be shown. The choice still saves.";
    else if (!src) note = "Loading the cover…";

    const tiles = options.map((o, i) => {
      const smart = norm(o.value) === "smart";
      const on = norm(o.value) === current;
      return h("button", {
        key: o.value, type: "button", id: i === 0 ? forID : undefined, "aria-pressed": on,
        style: styles.tile(on), onClick: () => { if (!on) onChange(o.value); },
      },
        h("span", { style: styles.frame },
          src ? h("img", { src, alt: "", style: styles.img(smart ? "contain" : "cover", smart ? "center" : o.value) }) : null),
        h("span", { style: styles.label }, smart ? `${o.label} (Hugo picks)` : o.label));
    });

    return h("div", null,
      note ? h("p", { style: styles.note }, note) : null,
      // Sveltia already wraps each field in a group labeled with its name.
      h("div", { style: styles.grid }, tiles));
  }

  CMS.registerFieldType({ name: "cover-crop", controlComponent: CoverCropControl });
})();
