import DOMPurify from "isomorphic-dompurify";

const SAFE_RESUME_TAGS = [
  "h1",
  "h2",
  "h3",
  "h4",
  "h5",
  "h6",
  "p",
  "br",
  "hr",
  "ul",
  "ol",
  "li",
  "blockquote",
  "pre",
  "code",
  "strong",
  "b",
  "em",
  "i",
  "u",
  "s",
  "a",
  "span",
  "div",
];

const SAFE_RESUME_ATTR = ["href", "target", "rel", "class", "style"];

const FORBIDDEN_TAGS = [
  "script",
  "style",
  "iframe",
  "object",
  "embed",
  "form",
  "input",
  "textarea",
  "select",
  "button",
  "svg",
  "math",
];

const FORBIDDEN_ATTR = [
  "onerror",
  "onload",
  "onclick",
  "onmouseover",
  "onfocus",
  "onblur",
  "onsubmit",
];

const ALLOWED_URI_REGEXP =
  /^(?:(?:https?|mailto):|[^a-z]|[a-z+.-]+(?:[^a-z+.-:]|$))/i;

let _hookRegistered = false;

function ensureSanitizerHook(): void {
  if (_hookRegistered || typeof DOMPurify.addHook !== "function") {
    return;
  }
  DOMPurify.addHook("afterSanitizeAttributes", (node) => {
    if (node.tagName === "A" && node.getAttribute("target") === "_blank") {
      const existing = (node.getAttribute("rel") || "")
        .split(/\s+/)
        .map((token) => token.trim().toLowerCase())
        .filter(Boolean);
      const merged = new Set(existing);
      merged.add("noopener");
      merged.add("noreferrer");
      node.setAttribute("rel", Array.from(merged).join(" "));
    }
  });
  _hookRegistered = true;
}

export function isSafeLinkUrl(url: string): boolean {
  const trimmed = url.trim();
  if (!trimmed) return false;
  if (trimmed.startsWith("/") || trimmed.startsWith("#")) return true;
  try {
    const parsed = new URL(trimmed);
    return (
      parsed.protocol === "https:" ||
      parsed.protocol === "http:" ||
      parsed.protocol === "mailto:"
    );
  } catch {
    return false;
  }
}

export function buildSafeLinkAttrs(
  url: string,
): { href: string; rel: string } | null {
  if (!isSafeLinkUrl(url)) {
    return null;
  }
  return {
    href: url.trim(),
    rel: "noopener noreferrer",
  };
}

export function sanitize(html: string): string {
  ensureSanitizerHook();
  return DOMPurify.sanitize(html, {
    ALLOWED_TAGS: SAFE_RESUME_TAGS,
    ALLOWED_ATTR: SAFE_RESUME_ATTR,
    FORBID_TAGS: FORBIDDEN_TAGS,
    FORBID_ATTR: FORBIDDEN_ATTR,
    ALLOW_DATA_ATTR: false,
    ALLOWED_URI_REGEXP,
  });
}
