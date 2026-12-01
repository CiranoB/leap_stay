# Feature Specifications

Store each feature specification in its own folder:

```text
specs/
  <ID>_<feature-name>/
    spec.md
    mockup.html   # when the feature changes the frontend
```

Use a five-digit, zero-padded sequential ID followed by an underscore and a short lowercase kebab-case feature name, such as `00001_devcontainer`. Assign the next ID after the highest existing specification ID; do not reuse IDs. Start from `TEMPLATE.md` and keep approved and completed specifications here as the project record.

The specification describes expected behavior; the code defines exact technical details. Link to code for values such as enum members, constants, routes, and data shapes instead of maintaining a second copy in the spec.