"""Read-only dialect 4 migration analysis. No automatic semantic promotion."""
import json

from inventory import read
from composition import digest
from model import require


def closure(types, root):
    pending, visited, gaps = [root], set(), set()
    while pending:
        name = pending.pop()
        if name in visited:
            continue
        visited.add(name)
        if name not in types:
            if name != "uint32":
                gaps.add("external or unsupported primitive " + name)
            continue
        typ = types[name]
        form = typ["form"]
        if form == "struct":
            for field in typ["fields"].values():
                pending.append(field["type"])
                if field["presence"] != "required":
                    gaps.add("optional field presence")
        elif form == "choice":
            pending.extend(typ["alternatives"].values())
            gaps.add("tagged alternative")
        elif form == "list":
            pending.append(typ["element"])
            gaps.add("list bound review")
        elif form == "enum":
            gaps.add("numeric enum codes")
        else:
            gaps.add("review type form " + form)
    return sorted(visited), sorted(gaps)


def analyze(doc, path):
    require(doc["format"] == "oaif/4.0.0", "E_SOURCE_FORMAT")
    source = doc["identity"] + "@" + doc["revision"]
    members = doc["interactions"]
    topics, consumed = {}, set()
    for name, obs in sorted(members.items()):
        if obs["interaction"] != "observation":
            continue
        event = name + "_event"
        note = members.get(event)
        require(note and note["interaction"] == "notification" and
                note["value"] == obs["value"], "E_TOPIC_PAIR " + name)
        require(obs["value"] in doc["types"], "E_TOPIC_TYPE")
        dependencies, gaps = closure(doc["types"], obs["value"])
        key = doc["identity"] + "/" + name
        topics["5/topic/" + key] = dict(
            observation=source + "/" + name, notification=source + "/" + event,
            source_path=path, observation_availability=obs["availability"],
            notification_availability=note["availability"], purpose=obs["purpose"],
            notification_semantics=note["purpose"], value=obs["value"],
            dependencies=dependencies, gaps=gaps, disposition="domain-review-required",
            proposed_roles=["observation provider", "notification consumer"],
            admitted=False)
        consumed.update((name, event))
    require(consumed == members.keys(), "E_UNPAIRED_MEMBER")
    return topics


def report():
    root = "collection/dialect4/"
    docs, groups, topics = {}, {}, {}
    for entry in read(root + "collection-index.json")["documents"]:
        path = root + entry["source"]
        doc = read(path)
        require(doc["identity"] == entry["identity"] and path not in docs, "E_SOURCE")
        rows = analyze(doc, path)
        require(topics.keys().isdisjoint(rows), "E_TOPIC_COLLISION")
        topics.update(rows)
        docs[path] = dict(canonical_digest=digest(doc), topic_count=len(rows))
        for name, body in doc["types"].items():
            groups.setdefault(digest(body), []).append(doc["identity"] + "/" + name)
    repeats = {k: sorted(v) for k, v in groups.items() if len(v) > 1}
    return dict(documents=docs, topics=topics, duplicate_body_candidates=repeats,
                policy="Equal local bodies require resolved dependency and ownership review.")


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, sort_keys=True))
