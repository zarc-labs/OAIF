"""Gate for the shared native slice ceremony folded out of twenty slices (audit item D1).

A fold is inert only if every folded slice keeps its signature, its refusal categories and its
result document, so this reads the native lane back instead of trusting the declaration table. Each
table row must name a live public slice that dispatches with exactly its own profile, the table
plus the explicit slices must account for every slice that runs the plan ceremony, and no slice
that is nothing but the ceremony may stay spelled out. The behavioural cases substitute a recorder
for each pinned exchange, so the plan, value and result refusals of every folded profile are
re-run on a host where no native library is installed, which is the only place the shared
sequence can be compared with the per-slice sequence it replaced.

The lane is a facade over per-domain modules since the 3.0.0 split, so the census below walks all
of them. Reading only ``tools/native.py`` would shrink this gate to the four slices that stay there
while still reporting itself as covering fifty. The observation ledger is held to the same standard:
``_result`` refuses a document with no recorded read-back, so every pinned profile must reach a
``measured`` or ``blocked`` call, not merely the folded rows.
"""
import ast
import unittest

from oaif.artifacts import REVIEW_VALUE_FORMAT
from oaif.contract import ROOT, load, InvalidContract
from tools import native

NATIVE_MODULES = sorted((ROOT/"tools").glob("native*.py"))
# Anti-vacuity pin (lane G-3b, 2026-12-23), the same failure this census existed to prevent: the
# glob named oaif/ after owner decision G-3 moved the lane, so it returned an empty list and the
# slice census below would have reported fifty profiles while reading no module at all. The
# destination root carries exactly 22 native modules -- the 21 quarantined slices plus
# tools/native_headers.py, which already lived there. Asserted before the census is walked.
NATIVE_MODULE_COUNT = 22
if len(NATIVE_MODULES) != NATIVE_MODULE_COUNT:
    raise RuntimeError(f"the native lane census is {len(NATIVE_MODULES)} modules, not the pinned "
                       f"{NATIVE_MODULE_COUNT}: {[p.name for p in NATIVE_MODULES]}")
DOC = load(ROOT/"examples/bindings/observation.yaml")
VALUES = ("0", "1", "305419896", "4294967295")
CEREMONY = ("check_plan", "checked_value", "_result", "_exchange_slice")
STEP_NAMES = ("check_plan", "checked_value")
RETURN_NAMES = ("_result", "_exchange_slice")
PLAN_REFUSAL = "plan: exact native plan or profile mismatch"
VALUE_REFUSAL = "$.value: range not representable by uint32"
FOREIGN = "c_abi_u32"


def name_of(call):
    """The bare function name a call site invokes, or None for a method or a computed callable."""
    return getattr(call.func, "id", None) if isinstance(call, ast.Call) else None


# name -> (module, FunctionDef) for every module-level function across the lane. A name defined
# twice is refused rather than silently attributed to whichever module sorted first.
MODULE_FUNCS = {}
# Coroutine bodies are recorded separately: the dispatcher can only call a synchronous exchange, so
# an ``async def`` is never a slice, but a recording inside one must still reach the census below.
ASYNC_FUNCS = {}
for _path in NATIVE_MODULES:
    for _node in ast.parse(_path.read_text(encoding="utf-8")).body:
        if isinstance(_node, ast.AsyncFunctionDef):
            ASYNC_FUNCS[_node.name] = (_path.name, _node)
            continue
        if isinstance(_node, ast.FunctionDef):
            if _node.name in MODULE_FUNCS:
                raise AssertionError(f"{_node.name} is a module-level function in both "
                                     f"{MODULE_FUNCS[_node.name][0]} and {_path.name}")
            MODULE_FUNCS[_node.name] = (_path.name, _node)


def statements(node):
    """A function body without its docstring."""
    body = list(node.body)
    if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
        body = body[1:]
    return body


def runs_ceremony(node):
    """True for a function that invokes the plan ceremony, so a slice and not a helper."""
    return any(name_of(call) in CEREMONY for call in ast.walk(node) if isinstance(call, ast.Call))


def slice_functions():
    """Every module-level function in the native lane that runs the plan ceremony."""
    return {name: node for (name, (_, node)) in MODULE_FUNCS.items()
            if name != "_exchange_slice" and runs_ceremony(node)}


def dispatches(name):
    """True when the slice body is the single dispatcher call naming its own profile."""
    node = MODULE_FUNCS[name][1]
    if [arg.arg for arg in node.args.args] != ["contract", "p", "value"]:
        return False
    body = statements(node)
    if len(body) != 1 or not isinstance(body[0], ast.Return) or name_of(body[0].value) != "_exchange_slice":
        return False
    call = body[0].value
    if [arg.id if isinstance(arg, ast.Name) else None for arg in call.args[:3]] != ["contract", "p", "value"]:
        return False
    profile = call.args[3]
    return isinstance(profile, ast.Constant) and profile.value == name


def spells_ceremony(node):
    """True when a function body is exactly the sequence ``_exchange_slice`` now holds.

    Accepted statements: the plan check, the value check, one bare call to a function this module
    itself defines (the pinned library's own exchange), and one return of the shared result
    builder. An extra parameter, a second return, an inline guard, an assignment of anything else
    or a returned value that is not the checked observation all refuse the shape, because the
    dispatcher cannot host them without a slice deciding something of its own.
    """
    if [arg.arg for arg in node.args.args] != ["contract", "p", "value"]:
        return False
    body = statements(node)
    if not body:
        return False
    steps = set()
    for statement in body:
        if isinstance(statement, ast.Assign) and isinstance(statement.value, ast.Call) \
                and name_of(statement.value) in STEP_NAMES:
            steps.add(name_of(statement.value))
            continue
        if isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Call) \
                and name_of(statement.value) in MODULE_FUNCS and name_of(statement.value) not in RETURN_NAMES:
            continue
        if isinstance(statement, ast.Return) and name_of(statement.value) == "_result":
            steps.add("_result")
            continue
        return False
    return steps == set(STEP_NAMES) | {"_result"}


def folded_profiles():
    return sorted(native.EXCHANGE_SLICES)


RECORDING_SINKS = ("measured", "blocked")


def lane_function(name):
    """The (module, node) pair a lane-wide name resolves to, synchronous or coroutine."""
    return MODULE_FUNCS.get(name) or ASYNC_FUNCS.get(name)


def recording_reachable(name, limit=24):
    """``measured``/``blocked`` call sites this slice can reach, as ``(where, profile_literal)``.

    A slice may delegate the recording to a helper it calls, and a folded slice delegates it to the
    pinned exchange its table row names, because the dispatcher reaches that exchange only through
    the dict and no static call. Names are unique across the lane, which ``MODULE_FUNCS`` already
    refuses, and the walk is capped so a cycle cannot hang the gate.
    """
    sites, seen, queue = [], set(), []
    # A profile's slice may be spelled differently from the profile (``arrow_c_data`` serves
    # ``arrow_c_data_u32``), so start from the function the dispatch table actually names.
    for start in (getattr(native.NATIVE_SLICES.get(name), "__name__", None),
                  getattr(native.EXCHANGE_SLICES.get(name), "__name__", None), name):
        if lane_function(start) and start not in seen:
            seen.add(start)
            queue.append(start)
    while queue and len(seen) <= limit:
        owner = queue.pop(0)
        module, node = lane_function(owner)
        for call in ast.walk(node):
            if not isinstance(call, ast.Call):
                continue
            callee = name_of(call)
            if callee in RECORDING_SINKS:
                literal = call.args[0].value if call.args and isinstance(call.args[0], ast.Constant) else None
                sites.append((f"{module}:{owner}->{callee}:{call.lineno}", literal))
            elif lane_function(callee) and callee not in seen and callee != "_exchange_slice":
                seen.add(callee)
                queue.append(callee)
    return sites, sorted(seen)


class NativeSliceCeremony(unittest.TestCase):
    def stub_exchange(self, profile):
        """Swap one row's pinned exchange for a recorder, restored whichever way the case ends.

        The double does what a real exchange does, which is more than append: it records an
        observation. ``_result`` refuses a value document that names nothing read back off an
        artifact, so a double that only collected the integer would make this module measure the
        ledger instead of the folded sequence it exists to pin. What it records is labelled a double,
        because the honest claim here is about order and shape, not about any library's behaviour.
        """
        seen = []
        recorded = dict(native.RECORDS)

        def exchange(n):
            seen.append(n)
            native.measured(profile, "test double standing in for the pinned exchange", n,
                            double_carried_octets=len(n.to_bytes(4, "big")))

        self.addCleanup(native.EXCHANGE_SLICES.__setitem__, profile, native.EXCHANGE_SLICES[profile])
        self.addCleanup(native.RECORDS.clear)
        self.addCleanup(native.RECORDS.update, recorded)
        native.EXCHANGE_SLICES[profile] = exchange
        return seen

    def test_native_ceremony_rows_name_live_owning_slices(self):
        """Each row dispatches a public slice of its own name to a pinned exchange that exists."""
        self.assertTrue(folded_profiles(), "the ceremony table is empty, so the fold reads as inert")
        for profile in folded_profiles():
            with self.subTest(profile=profile):
                self.assertIn(profile, native.PROFILES, "a row names no pinned profile")
                self.assertIn(profile, slice_functions(), "a row names no slice that runs the ceremony")
                self.assertTrue(dispatches(profile), f"{profile} does not dispatch to its own row")
                exchange = native.EXCHANGE_SLICES[profile]
                self.assertIn(getattr(exchange, "__name__", ""), MODULE_FUNCS,
                              "a row's exchange is not a function the native lane defines")
        slices = {name for name in slice_functions() if dispatches(name)}
        self.assertEqual(slices, set(native.EXCHANGE_SLICES),
                         "a slice dispatches to the ceremony without a row, or a row owns no slice")

    def test_native_ceremony_table_covers_the_pinned_slice_surface(self):
        """Rows, dispatched slices and spelled-out slices account for every ceremony caller."""
        slices = slice_functions()
        explicit = sorted(name for name in slices if not dispatches(name))
        self.assertEqual(len(slices), len(explicit) + len(native.EXCHANGE_SLICES),
                         "the two declarations overlap, so a profile is stated twice")
        self.assertTrue(explicit, "every slice folded, which the audit item does not claim")
        for name in explicit:
            with self.subTest(slice=name):
                self.assertFalse(spells_ceremony(slices[name]),
                                 f"{name} is nothing but the ceremony and should hold a row")
        # Positive control: the detector recognises the shape the fold removed, so the loop above
        # reports a real boundary rather than a reader that rejects every body it is handed. The
        # body is rebuilt from a live row, which is exactly what each folded slice used to spell.
        profile = folded_profiles()[0]
        exchange = native.EXCHANGE_SLICES[profile].__name__
        probe = ast.parse(f"def {profile}(contract,p,value):\n"
                          f"    p=check_plan(contract,p,{profile!r})\n"
                          f"    n=checked_value(contract,p,value)\n"
                          f"    {exchange}(n)\n"
                          f"    return _result(contract,p,n)\n")
        self.assertTrue(spells_ceremony(probe.body[0]),
                        "positive control: the spelled-out ceremony is not recognised as foldable")
        guard = ast.parse(f"def {profile}(contract,p,value):\n"
                          f"    p=check_plan(contract,p,{profile!r})\n"
                          f"    n=checked_value(contract,p,value)\n"
                          f"    if n>1:fail('native','refused')\n"
                          f"    return _result(contract,p,n)\n")
        self.assertFalse(spells_ceremony(guard.body[0]),
                         "positive control: a slice with its own guard reads as ceremony-only")

    def test_native_ceremony_refusals_stay_before_the_exchange(self):
        """A bad plan and a bad value refuse without touching the pinned library, per profile."""
        self.assertIn(FOREIGN, native.PROFILES, "the borrowed plan names no pinned profile")
        self.assertNotIn(FOREIGN, native.EXCHANGE_SLICES, "the borrowed plan names a folded profile")
        for profile in folded_profiles():
            plan = native.plan(DOC, "count", profile)
            foreign = native.plan(DOC, "count", FOREIGN)
            for label, handed, refusal in (("plan", (DOC, foreign, "1"), PLAN_REFUSAL),
                                           ("value", (DOC, plan, "4294967296"), VALUE_REFUSAL)):
                with self.subTest(profile=profile, refusal=label):
                    seen = self.stub_exchange(profile)
                    with self.assertRaises(InvalidContract) as caught:
                        getattr(native, profile)(*handed)
                    self.assertEqual(str(caught.exception), refusal)
                    self.assertEqual(seen, [], f"the {label} refusal ran the pinned exchange anyway")

    def test_native_ceremony_success_matches_the_result_builder(self):
        """The dispatcher returns the document the per-slice ceremony returned, and nothing else."""
        for profile in folded_profiles():
            plan = native.plan(DOC, "count", profile)
            for value in VALUES:
                with self.subTest(profile=profile, value=value):
                    seen = self.stub_exchange(profile)
                    outcome = getattr(native, profile)(DOC, plan, value)
                    self.assertEqual(seen, [int(value)], "the exchange did not receive the checked int")
                    self.assertEqual(outcome, native._result(DOC, plan, int(value)))
                    self.assertEqual(outcome, {"format": REVIEW_VALUE_FORMAT, "member": "count",
                                               "value": value})
        # Both cases are self-proving: a recorder the dispatcher never reads leaves the success
        # list empty, and a recorder it runs too early fills the refusal list.

    def test_native_ceremony_every_profile_records_an_observation(self):
        """No slice may reach a result document without recording what it read back.

        ``_result`` refuses a value document with no measured observation, so a profile that records
        nothing is not merely unreported: it cannot run. The ledger was added as a consumer without
        producers, which is the same unfinished-mechanism defect the ceremony fold closed, so this
        census holds every pinned profile to it instead of only the folded rows.
        """
        silent, mismatched = [], []
        for profile in sorted(native.PROFILES):
            sites, _ = recording_reachable(profile)
            if not sites:
                silent.append(profile)
                continue
            for where, literal in sites:
                if literal is not None and literal != profile:
                    mismatched.append(f"{where} names {literal!r}")
        self.assertEqual(silent, [], f"slices reach the result builder with no recording: {silent}")
        self.assertEqual(mismatched, [],
                         f"a recording is filed under a profile its slice does not run: {mismatched}")
        # Positive control: the walk distinguishes a recorder from a non-recorder, so the census above
        # measures reachability rather than rejecting every function it is handed.
        self.assertTrue(recording_reachable("_ble_att_exchange")[0],
                        "positive control: an exchange that records is not seen as recording")
        self.assertEqual(recording_reachable("plan")[0],
                         [], "positive control: a function that records nothing reports a recording")

    def test_native_ceremony_dispatcher_decides_nothing(self):
        """The shared sequence holds no branch of its own beyond the fail-closed row guard."""
        node = MODULE_FUNCS["_exchange_slice"][1]
        strays = [item for item in ast.walk(node)
                  if isinstance(item, (ast.Try, ast.For, ast.While, ast.With, ast.Raise, ast.Yield))]
        self.assertEqual(strays, [], "the ceremony dispatcher gained control flow of its own")
        branches = [item for item in ast.walk(node) if isinstance(item, ast.If)]
        self.assertEqual(len(branches), 1, "only the missing-row guard may branch")
        returns = [statement for statement in statements(node) if isinstance(statement, ast.Return)]
        self.assertEqual([name_of(r.value) for r in returns], ["_result"],
                         "the dispatcher must return the shared result document and nothing else")
        labels = [call.args[0].value for call in ast.walk(node)
                  if isinstance(call, ast.Call) and name_of(call) == "fail"]
        self.assertEqual(labels, ["native"], "the dispatcher introduced a refusal category")
        with self.assertRaises(InvalidContract) as caught:
            native._exchange_slice(DOC, native.plan(DOC, "count", "amqp1_message_u32"), "1", "no_row_u32")
        self.assertEqual(str(caught.exception),
                         "native: no pinned exchange is declared for profile no_row_u32")


if __name__ == "__main__":
    unittest.main()
