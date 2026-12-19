"""Offline checks for the CycloneDDS review declaration's IDL identity.

``oaif/dds_types.py`` imports the pinned middleware at module level, so this suite never
imports it: the declared identifiers are read out of the module's syntax tree instead. The
guard each identifier is checked against is the same ``oaif.models.check_idl_identifier`` the
declaration calls at import time, so a rename to a reserved IDL word is refused here in the
same way it would be refused on the runner. Nothing in this file exercises a DDS peer.
"""
import ast
import re
import unittest

from oaif import models
from oaif.contract import ROOT, InvalidContract

DECLARATION = ROOT / "oaif" / "dds_types.py"


def declared_identifiers():
    """(location, name) for the IDL identifiers the dataclass registers.

    The typename keyword is resolved through the module's string constants rather than
    accepting a redeclared literal, so the value under test is the one the code uses.
    """
    tree = ast.parse(DECLARATION.read_text(encoding="utf-8"))
    constants = {target.id: node.value.value
                 for node in tree.body if isinstance(node, ast.Assign)
                 for target in node.targets
                 if isinstance(target, ast.Name) and isinstance(node.value, ast.Constant)
                 and isinstance(node.value.value, str)}
    klass = next((node for node in tree.body
                  if isinstance(node, ast.ClassDef) and node.name == "Observation"), None)
    if klass is None:
        raise AssertionError("oaif/dds_types.py declares no Observation dataclass")
    keyword = next((k.value for k in klass.keywords if k.arg == "typename"), None)
    if isinstance(keyword, ast.Constant):
        typename = keyword.value
    elif isinstance(keyword, ast.Name):
        typename = constants.get(keyword.id)
        if typename is None:
            raise AssertionError(
                f"typename binds {keyword.id!r}, which the module never assigns a string to")
    else:
        raise AssertionError("the Observation typename is not a resolvable string")
    fields = [statement.target.id for statement in klass.body
              if isinstance(statement, ast.AnnAssign) and isinstance(statement.target, ast.Name)]
    return (("typename", typename), *[(f"field.{name}", name) for name in fields])


class DdsDeclarationIdentity(unittest.TestCase):
    def test_dds_declared_names_are_legal_unreserved_idl_identifiers(self):
        names = declared_identifiers()
        self.assertEqual([where for where, _ in names], ["typename", "field.count"],
                         f"unexpected identifier set: {names}")
        for where, name in names:
            with self.subTest(identifier=where):
                self.assertIsNotNone(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name),
                                     f"{where}={name!r} is not an IDL identifier")
                self.assertNotIn(name.lower(), models.IDL_RESERVED,
                                 f"{where}={name!r} collides with a reserved IDL word")
                models.check_idl_identifier(name, "dds_types." + where)

    def test_dds_guard_refuses_a_reserved_field_name_with_a_field_level_reason(self):
        for name in ("sequence", "observation", "OaifReview"):
            with self.subTest(name=name):
                with self.assertRaises(InvalidContract) as caught:
                    models.check_idl_identifier(name, "dds_types.field." + name)
                message = str(caught.exception)
                self.assertTrue(message.startswith("dds_types.field." + name + ":"),
                                f"refusal did not name the declaration field: {message}")
                self.assertIn("reserved or enclosing IDL identifier", message)

    def test_dds_declaration_guard_covers_every_declared_identifier(self):
        source = DECLARATION.read_text(encoding="utf-8")
        self.assertRegex(source, r"(?m)^from \.models import check_idl_identifier$",
                         "the DDS declaration must use the shared IDL guard, not its own copy")
        self.assertRegex(source, r"(?m)^def idl_identifiers\(\)",
                         "the declared identifiers are not enumerable")
        self.assertRegex(source, r"(?m)^def check_declaration\(\)",
                         "no import-time declaration guard exists")
        self.assertRegex(source, r"(?m)^check_declaration\(\)$",
                         "the declaration guard is never run at import time")
        self.assertIn('check_idl_identifier(name, "dds_types." + where)', source,
                      "the guard does not report which declared identifier collided")
        for where, name in declared_identifiers():
            with self.subTest(identifier=where):
                self.assertIn(name, source, f"{where} is not declared in the module text")


if __name__ == "__main__":
    unittest.main()
