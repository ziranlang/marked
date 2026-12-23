#!/usr/bin/env python3
"""Marked's public rules match in programs that never mention RegExp."""
import argparse
import os
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(os.environ.get('ZIRAN_ROOT') or Path(__file__).resolve().parents[3])
RULES = '''import { Lexer, parse } from "ziran/marked";
const heading = Lexer.rules.block.normal.heading;
const found = heading.exec("## two\\n");
console.log(found[0].length, found[1], found[2].trim(), heading.test("no"));
console.log(heading.source.length > 0, heading.flags === "", parse("**b**").trim());
'''
EXPECTED = '7 ## two false\ntrue true <p><strong>b</strong></p>\n'
PROGRAMS = {
    'rules': (RULES, EXPECTED),
    # The program's own patterns share the class with the rules.
    'rules and patterns': (RULES + 'console.log("a1b2".replace(/\\d/g, "-"));\n', EXPECTED + 'a-b-\n'),
}


DRIVER = '''import fs from "node:fs";
import {decode} from "./src/zx/format.ts";
import {installReader} from "./src/zx/reader.ts";
import reader from "./tools/web/zx-reader.wasm";
import {Runtime} from "./src/platform/web/runtime.ts";
installReader(reader);
const output = [];
const runtime = new Runtime(decode(fs.readFileSync(process.argv[2])), {
  write(text, kind) {output.push(kind === "line" ? text + "\\n" : text);}
});
await runtime.start();
process.stdout.write(output.join(""));
'''


def run(*command, input=None):
    result = subprocess.run([str(part) for part in command], cwd=ROOT, input=input, capture_output=True, text=True,
                            env={**os.environ, 'ZIRAN_ROOT': str(ROOT)})
    assert result.returncode == 0, (command, result.stdout[-2000:], result.stderr[-4000:])
    return result.stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--no-web', action='store_true')
    options = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='ziran-marked-') as work:
        work = Path(work)
        for name, (source, expected) in PROGRAMS.items():
            (work / 'main.js').write_text(source)
            image, native = work / 'main.zx', work / 'main'
            run('build/ziran-compile', 'build', work / 'main.js', '-o', image)
            run('build/ziran-compile', 'build', image, '--target', 'native', '-o', native)
            answers = {'runner': run('build/ziran-run', image), 'native': run(native)}
            if not options.no_web:
                driver = work / 'driver.mjs'
                run('node_modules/.bin/esbuild', '--bundle', '--platform=node', '--format=esm',
                    '--target=es2022', '--loader:.wasm=binary', '--sourcefile=marked-driver.ts',
                    f'--outfile={driver}', input=DRIVER)
                answers['web'] = run('node', driver, image)
            for target, answer in answers.items():
                assert answer == expected, (name, target, answer)
                print(f'PASS {name}: {target}')


if __name__ == '__main__':
    main()
