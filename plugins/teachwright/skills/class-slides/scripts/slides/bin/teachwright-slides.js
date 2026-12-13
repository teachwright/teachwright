#!/usr/bin/env node
/* teachwright-slides 명령 (Node 18 이상, 외부 패키지 없음): render(HTML) · pptx(PowerPoint) · validate · schema · designs */
import { run } from "../src/cli.js";

/* 출력을 head 같은 명령에 넘겨 일찍 닫혀도 오류 없이 끝낸다 */
process.stdout.on("error", (e) => { if (e && e.code === "EPIPE") process.exit(0); throw e; });
process.exitCode = run(process.argv.slice(2));
