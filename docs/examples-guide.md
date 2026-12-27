# OAIF examples

The files under `examples/` are synthetic contract documents used to illustrate
the OAIF language. They are not runtime configurations, product claims, or
interoperability evidence.

Validate a contract with:

```sh
python -m oaif validate examples/temperature.yaml
```

Use `normalize` to produce canonical JSON. Binding examples describe declared
mapping scope only; they do not prove that a named technology or implementation
supports the mapping.

Composition examples are reviewed offline with the `composition` command and a
declared flow model when one is supplied. This checks contract declarations only.
