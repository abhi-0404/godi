import { createContext, useCallback, useContext, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { GLOSSARY, STORAGE_KEY, pickLang } from "./i18n.js";

// Language mode: 'en' (English large, Hindi small where it adds authenticity) or 'hi' (Hindi large, English small).
// No library: a context, a few helpers and a toggle.

const LangContext = createContext({ lang: "en", en: true, setLang: () => {}, tx: (hi, en) => en });

function readStored() {
  try {
    return window.localStorage.getItem(STORAGE_KEY);
  } catch (e) {
    return null;
  }
}

function initialLang() {
  if (typeof window === "undefined") return "en";
  const p = pickLang({ search: window.location.search, stored: readStored(), navLang: window.navigator.language });
  if (p.persist) {
    try {
      window.localStorage.setItem(STORAGE_KEY, p.lang);
    } catch (e) {
      /* private mode: the choice just lasts for this visit */
    }
  }
  return p.lang;
}

export function LangProvider({ children }) {
  const [lang, setLangState] = useState(initialLang);

  useEffect(() => {
    document.documentElement.lang = lang;
  }, [lang]);

  const setLang = useCallback((next) => {
    setLangState(next);
    try {
      window.localStorage.setItem(STORAGE_KEY, next);
    } catch (e) {
      /* ignore */
    }
    // Keep a ?lang= param in the address bar in step, otherwise a reload would flip back.
    try {
      const u = new URL(window.location.href);
      if (u.searchParams.has("lang")) {
        u.searchParams.set("lang", next);
        window.history.replaceState(window.history.state, "", u);
      }
    } catch (e) {
      /* ignore */
    }
  }, []);

  const value = useMemo(
    () => ({ lang, en: lang === "en", setLang, tx: (hi, en) => (lang === "en" ? en : hi) }),
    [lang, setLang]
  );
  return <LangContext.Provider value={value}>{children}</LangContext.Provider>;
}

export const useLang = () => useContext(LangContext);

// Bilingual text.
//  hi mode: Hindi, then the English as a small line (sub=false: Hindi only).
//  en mode: English, then (hiSub) the Hindi as a small line where it adds authenticity.
export function B({ hi, en, sub = true, hiSub = false }) {
  const l = useLang();
  if (l.en) {
    return (
      <>
        {en}
        {hiSub && hi ? (
          <>
            {" "}
            <small className="hi-sub" lang="hi">{hi}</small>
          </>
        ) : null}
      </>
    );
  }
  return (
    <>
      {hi}
      {sub && en ? (
        <>
          {" "}
          <small>{en}</small>
        </>
      ) : null}
    </>
  );
}

// "हिंदी | English" switch, in the header on every page.
export function LangToggle() {
  const { lang, setLang } = useLang();
  return (
    <div className="lang-toggle" role="group" aria-label="Language / भाषा">
      <button type="button" lang="hi" aria-pressed={lang === "hi"} className={lang === "hi" ? "on" : ""} onClick={() => setLang("hi")}>
        हिंदी
      </button>
      <span className="lang-sep" aria-hidden="true">|</span>
      <button type="button" lang="en" aria-pressed={lang === "en"} className={lang === "en" ? "on" : ""} onClick={() => setLang("en")}>
        English
      </button>
    </div>
  );
}

// India-specific term with a one-line explainer on hover, focus or tap.
export function Term({ k, children }) {
  const { lang } = useLang();
  const g = GLOSSARY[k];
  const [open, setOpen] = useState(false);
  const [pos, setPos] = useState({ top: 0, left: 8 });
  const ref = useRef(null);
  const text = g ? g[lang] : "";

  useLayoutEffect(() => {
    if (!open || !ref.current) return;
    const r = ref.current.getBoundingClientRect();
    const w = Math.min(280, window.innerWidth - 16);
    setPos({ top: r.bottom + 6, left: Math.max(8, Math.min(r.left, window.innerWidth - w - 8)), width: w });
  }, [open]);

  useEffect(() => {
    if (!open) return undefined;
    const close = () => setOpen(false);
    window.addEventListener("scroll", close, true);
    return () => window.removeEventListener("scroll", close, true);
  }, [open]);

  if (!g) return <>{children}</>;
  return (
    <span
      ref={ref}
      className="term"
      tabIndex={0}
      onMouseEnter={() => setOpen(true)}
      onMouseLeave={() => setOpen(false)}
      onFocus={() => setOpen(true)}
      onBlur={() => setOpen(false)}
      onClick={(e) => {
        e.preventDefault();
        setOpen((o) => !o);
      }}
      onKeyDown={(e) => e.key === "Escape" && setOpen(false)}
    >
      {children}
      <span className="sr"> ({text})</span>
      {open && (
        <span className="term-tip" role="tooltip" style={{ top: pos.top, left: pos.left, width: pos.width }} aria-hidden="true">
          {text}
        </span>
      )}
    </span>
  );
}

// A visible one-line explainer, used where a term first appears on a page.
export function Gloss({ k }) {
  const { lang } = useLang();
  const g = GLOSSARY[k];
  return g ? <small className="gloss" lang={lang}>{g[lang]}</small> : null;
}
