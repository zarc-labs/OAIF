// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
import {readFileSync} from "node:fs";
import {verify} from "./publication_subscription_model.mjs";
const load=name=>JSON.parse(readFileSync(new URL("./publication-subscription-review-01/"+name,import.meta.url),"utf8"));
const m=load("model.json"),f=load("vectors.json");
if(m.status!=="REVIEW_ONLY"||m.normative_admission!==false||f.status!=="REVIEW_ONLY")throw Error("scope");
console.log(JSON.stringify(verify(f)));