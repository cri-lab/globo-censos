import { test } from "node:test";
import assert from "node:assert/strict";
import { supportUrl } from "../src/support.ts";

test("supportUrl accepts only an https donation page; empty means no support link", () => {
  assert.equal(supportUrl(""), null);
  assert.equal(supportUrl("   "), null);
  assert.equal(supportUrl("http://ko-fi.com/example"), null);
  assert.equal(supportUrl("javascript:alert(1)"), null);
  assert.equal(supportUrl(" https://ko-fi.com/example "), "https://ko-fi.com/example");
});

test("the published config has no donation page yet", () => {
  assert.equal(supportUrl(), null);
});
