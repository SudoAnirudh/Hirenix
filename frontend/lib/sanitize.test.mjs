import test from "node:test";
import assert from "node:assert/strict";
import {
  sanitize,
  isSafeLinkUrl,
  buildSafeLinkAttrs,
} from "./sanitize.ts";

test("sanitize strips malicious payloads while preserving TipTap formatting", () => {
  const dirty = `
    <h2 style="text-align: center">Experience</h2>
    <script>alert("xss")</script>
    <style>body { display: none; }</style>
    <img src="x" onerror="alert(1)" />
    <iframe src="https://evil.example"></iframe>
    <a href="javascript:alert(1)" onclick="steal()">Click me</a>
    <p onmouseover="evil()"><strong>Senior Engineer</strong> — <u>Hirenix</u></p>
    <ul><li>Built <em>fast</em> APIs</li></ul>
  `;
  const clean = sanitize(dirty);
  assert.ok(!clean.includes("<script"));
  assert.ok(!clean.includes("<style"));
  assert.ok(!clean.includes("<iframe"));
  assert.ok(!clean.includes("onerror"));
  assert.ok(!clean.includes("onclick"));
  assert.ok(!clean.includes("onmouseover"));
  assert.ok(!clean.includes("javascript:"));
  assert.ok(clean.includes('<h2 style="text-align: center">Experience</h2>'));
  assert.ok(clean.includes("<strong>Senior Engineer</strong>"));
  assert.ok(clean.includes("<u>Hirenix</u>"));
  assert.ok(clean.includes("<ul><li>Built <em>fast</em> APIs</li></ul>"));
});

test("sanitize enforces rel='noopener noreferrer' on target='_blank' links (no rel or unsafe rel) and is idempotent", () => {
  const htmlNoRel = `<a href="https://github.com/SudoAnirudh" target="_blank">GitHub</a>`;
  const cleanNoRel = sanitize(htmlNoRel);
  assert.ok(cleanNoRel.includes('target="_blank"'));
  assert.ok(cleanNoRel.includes("noopener"));
  assert.ok(cleanNoRel.includes("noreferrer"));

  const htmlUnsafeRel = `<a href="https://hirenix.dev" target="_blank" rel="nofollow">Site</a>`;
  const cleanUnsafeRel = sanitize(htmlUnsafeRel);
  assert.ok(cleanUnsafeRel.includes("nofollow"));
  assert.ok(cleanUnsafeRel.includes("noopener"));
  assert.ok(cleanUnsafeRel.includes("noreferrer"));

  // Repeated sanitize() calls must not duplicate tokens or re-register hooks destructively
  const secondPass = sanitize(cleanNoRel);
  assert.equal(secondPass, cleanNoRel);

  // mailto and relative links without target="_blank" remain untouched
  const mailHtml = `<a href="mailto:dev@hirenix.dev">Email</a>`;
  assert.equal(sanitize(mailHtml), mailHtml);
});

test("isSafeLinkUrl and buildSafeLinkAttrs validate schemes and enforce safe editor link attributes", () => {
  assert.equal(isSafeLinkUrl("https://hirenix.dev"), true);
  assert.equal(isSafeLinkUrl("http://localhost:3000"), true);
  assert.equal(isSafeLinkUrl("mailto:dev@hirenix.dev"), true);
  assert.equal(isSafeLinkUrl("/dashboard"), true);
  assert.equal(isSafeLinkUrl("javascript:alert(1)"), false);
  assert.equal(isSafeLinkUrl("data:text/html,<script>alert(1)</script>"), false);
  assert.equal(isSafeLinkUrl("vbscript:msgbox(1)"), false);

  assert.deepEqual(buildSafeLinkAttrs("  https://hirenix.dev  "), {
    href: "https://hirenix.dev",
    rel: "noopener noreferrer",
  });
  assert.equal(buildSafeLinkAttrs("javascript:alert(1)"), null);
});
