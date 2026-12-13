/* @teachwright/slides 라이브러리 입구 (명령줄은 bin/teachwright-slides.js) */
export { buildHtml, prepareDeck } from "./html.js";
export { validateDeck, TYPES } from "./validate.js";
export { listDesigns, resolveDesign, isDesign, chooseDesign, findDesigns, pickDesigns } from "./designs.js";
export { studentCopy } from "./student.js";
export { buildPptx, subjectDesign } from "./pptx.js";
export { run } from "./cli.js";
