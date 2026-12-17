// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
import {readFileSync} from "node:fs";
import {verify} from "./behavior_review.mjs";
const load = name => JSON.parse(readFileSync(new URL("./behavior-review-01/" + name, import.meta.url), "utf8"));
const model=load("models.json"), fixture=load("vectors.json");
if(model.status!=="REVIEW_ONLY"||model.normative_admission!==false||fixture.status!=="REVIEW_ONLY")throw Error("scope");
console.log(JSON.stringify(verify(model,fixture)));
