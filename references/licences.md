# Licences: take the code, or redevelop it

A licence never excludes a repository. Everything public is downloaded, read and dissected in full. The licence only
answers one question: do we take this code as it is, or do we write our own version of it?

Check the LICENSE file of the clone, not only the GitHub badge. A subfolder or a vendored file may carry its own
licence (common: an open core with an `ee/` folder under commercial terms).

| Licence of the source | Take as is | What to do |
|---|---|---|
| MIT, BSD, ISC, Zlib, 0BSD, Unlicense, CC0 | yes | keep the copyright notice; note it in `THIRD_PARTY_NOTICES.md` |
| Apache-2.0 | yes | same, plus keep the NOTICE file and mark modified files |
| MPL-2.0 | by whole file | the copied files stay MPL and their changes are published |
| LGPL | as a dependency | link it, do not paste its code |
| GPL, AGPL | no, unless our project uses the same licence | redevelop from the specification |
| SSPL, BUSL, Elastic, "source available" | no | redevelop from the specification |
| No licence | no | public does not mean free to copy: redevelop from the specification |

Behaviour, features, algorithms, architecture and known edge cases are free to rebuild in full. What stays with the
author is the text of the code, its wording, images and design assets.
