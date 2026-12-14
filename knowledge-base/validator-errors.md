# Validator errors

What Studio showed after pasting our YAML, and what we think caused it. Add one dated entry per problem, then the fix once confirmed.

## 2026-12-09, Login.pa.yaml, first paste

Observed in Studio (screenshot from the user):

- Left panel background (`HtmlViewer@2.1.0`) rendered nothing: the panel showed only its flat fill color. Suspected cause: `width:100%;height:100%` in the HTML collapses because the control gives no height to its root. Fix under test: pixel size from `Self.Width` and `Self.Height`.
- A `GroupContainer` with `Height: =20` or `=28` rendered about 100 px tall, and the three avatar containers stacked into one tall block. Suspected cause: containers have a large default `LayoutMinHeight`. Fix under test: `LayoutMinHeight: =0` and `LayoutMinWidth: =0` on every container.
- Right form showed logo, title and subtitle, but the email label, input, button and privacy text were missing. Suspected cause: the form container had no explicit height and the tall logo used up the space. Fix under test: `Height: =Parent.Height` with content centered.
- Worked: containers side by side, panel radius and fill, `ModernText` sizes, colors and weights, the translucent stat card, overlay of text on a `ManualLayout` container.

## Result of the fixes (2026-12-09)

All four items above are resolved. The user confirmed the third paste looks the same as the mock. Causes and fixes are in `controls-reference.md`. Extra error: accents pasted as `sesi√≥n` because `pbcopy` had no UTF-8 locale; see `findings.md`, "Clipboard encoding".
