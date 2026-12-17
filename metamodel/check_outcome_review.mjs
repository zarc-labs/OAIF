// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
import { readFileSync } from "node:fs";
import { runVectors } from "./outcome_review.mjs";
const load = name => JSON.parse(readFileSync(new URL("./outcome-review-01/" + name, import.meta.url), "utf8"));
const catalog = load("catalog.json"), fixture = load("vectors.json");
if (catalog.status !== "REVIEW_ONLY" || catalog.normative_admission !== false || fixture.status !== "REVIEW_ONLY") {
  throw new Error("invalid review scope");
}
console.log(JSON.stringify(runVectors(catalog, fixture)));
