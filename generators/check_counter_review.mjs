// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
import {readFileSync,writeFileSync} from "node:fs";
import {createHash} from "node:crypto";
import {generate} from "./counter_review.mjs";
const root=new URL("../",import.meta.url);
const bytes=readFileSync(new URL("metamodel/representation-review-01/model.json",root));
const sourceBlob=createHash("sha1").update("blob "+bytes.length+"\0").update(bytes).digest("hex");
const outputs=generate(JSON.parse(bytes.toString("utf8")),sourceBlob);
for(const [path,value] of Object.entries(outputs)){
  const file=new URL("sdk/review-counter/"+path,root);
  if(process.argv.includes("--check")){
    if(readFileSync(file,"utf8")!==value)throw Error("generated mismatch "+path);
  }else writeFileSync(file,value,"utf8");
}
console.log("Counter review metadata artifacts: "+Object.keys(outputs).length);
