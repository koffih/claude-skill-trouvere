# Licences: what may come into the project

Check the LICENSE file of the clone, not only the GitHub badge. A subfolder or a vendored file may carry its own
licence (common: an open core with an `ee/` folder under commercial terms).

| Licence of the source | Copy code | What to do |
|---|---|---|
| MIT, BSD, ISC, Zlib, 0BSD, Unlicense, CC0 | yes | keep the copyright notice; note it in `THIRD_PARTY_NOTICES.md` |
| Apache-2.0 | yes | same, plus keep the NOTICE file and mark modified files |
| MPL-2.0 | by whole file | the copied files stay MPL and their changes are published |
| LGPL | as a dependency | link it, do not paste its code |
| GPL, AGPL | no, unless our project uses the same licence | ideas only, rewritten without the source open beside you |
| SSPL, BUSL, Elastic, "source available" | no | ideas only |
| No licence | no | all rights reserved: ideas only |

Ideas, behaviour, data models in outline and known edge cases are free to learn from. Text, code, images and design
assets are not, unless the licence says so.
