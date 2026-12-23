# Marked

`ziran/marked` provides the Marked 18.4.1 parser, lexer, tokenizers,
renderers, hooks and extension API. All three frontends call the same portable
C implementation. The npm package is used only for differential testing.

For an editor, keep one `createDocument()` result per Markdown source. Each
`parse` receives the entire current source, so callers need no edit offsets.
The document reuses settled blocks and their HTML, rechecks links and inline
state, and invalidates the cache on dialect changes. `stats()` reports block
count and reuse. `parseInline` caches identical synchronous input. Custom
renderers, hooks, tokenizers and token walkers run on every parse so their
side effects remain observable.

```ts
import { createDocument } from "ziran/marked";

const document = createDocument();
const first = document.parse("# Notes\n\nOne");
const edited = document.parse("# Notes\n\nTwo");
```

```ts
import { Marked, parseInline } from "ziran/marked";

const html = new Marked({ breaks: true }).parse("one\ntwo");
const inline = parseInline("**hello**");
```

```lua
local md = require("ziran/marked")
local html = md.parse("one\ntwo", table.torecord({breaks = true}))
local tokens = md.member(md.Lexer, "lexInline")("**hello**")
```

```c
#include <ziran_value.h>

zx_value render_hello(void) {
  return zxv_call1(zxv_import("ziran/marked", "parse"),
                   zxv_string("**hello**"));
}
```

Use `member` in Lua to read properties of callable exports and named fields
on arrays, such as `md.member(tokens, "links")` on a block token list. `Lexer.rules`
exposes regular expression sources, flags, `lastIndex`, `exec` and `test`
through ZX objects. Parsing itself uses C scanners. The renderer preserves
raw HTML, so treat output from untrusted Markdown as untrusted HTML.
See `MARKED-LICENSE.txt` for upstream attribution.

The Markdown grammar itself is in `ziran/text` (`markdown_parser.h`). The public
rules in `Lexer.rules` are JavaScript patterns, compiled with
`ziran/javascript/regexp` on their first `exec` or `test`.

Check from the SDK root: `python3 modules/marked/tests/rules.py` and
`npm run coverage:marked`.
