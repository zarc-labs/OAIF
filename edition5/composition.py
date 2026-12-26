"""Check explicit member connections and lock their dependency closure."""
import hashlib
import json

from model import NAME, match, require, shape, validate


def digest(value):
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def compose(bundle, view, lock=None):
    validate(bundle)
    shape(view, "instances connections")
    instances, links = view["instances"], view["connections"]
    require(type(instances) is dict and instances and type(links) is list, "E_VIEW")
    modules = bundle["modules"]
    offered, needed, used = {}, {}, set()
    for instance, ports in instances.items():
        match(NAME, instance)
        shape(ports, "requires provides")
        require(ports["requires"] or ports["provides"], "E_EMPTY_INSTANCE")
        for role, table in (("requires", needed), ("provides", offered)):
            require(type(ports[role]) is dict, "E_PORTS")
            for alias, ref in ports[role].items():
                match(NAME, alias)
                require(type(ref) is str and ref.count("/") == 1, "E_PORT")
                module, member = ref.split("/")
                require(module in modules, "E_MODULE")
                definition = modules[module]
                require(member in definition["properties"] or
                        member in definition.get("interactions", {}) or member in definition.get("streams", {}) or
                        member in definition.get("observations", {}).get("members", {}), "E_MEMBER")
                used.add(module)
                table[instance + "/" + alias] = ref
    require(needed and offered and needed.keys().isdisjoint(offered), "E_ROLES")
    resolved = {}
    for link in links:
        shape(link, "consumer provider")
        source, target = link["provider"], link["consumer"]
        require(type(source) is type(target) is str and
                source in offered and target in needed, "E_ENDPOINT")
        require(source.split("/")[0] != target.split("/")[0], "E_SELF")
        require(target not in resolved, "E_MULTIPLE")
        require(offered[source] == needed[target], "E_CONTRACT")
        resolved[target] = source
    require(resolved.keys() == needed.keys(), "E_UNSATISFIED")
    pending = list(used)
    while pending:
        for dependency in modules[pending.pop()]["imports"]:
            if dependency not in used:
                used.add(dependency)
                pending.append(dependency)
    result = {"format": bundle["format"], "instances": digest(instances),
              "connections": resolved,
              "modules": {key: digest(modules[key]) for key in sorted(used)}}
    require(lock is None or lock == result, "E_LOCK")
    return result
