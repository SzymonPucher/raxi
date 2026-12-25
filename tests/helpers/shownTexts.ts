import ts from 'typescript';
import { PASSENGER_TYPES } from '../../src/gameplay/Passenger';
import { BUILDS, PAIRS } from '../../src/powers/builds';
import { NUMBERS } from '../../src/powers/numbers';
import { ALL_POWERS } from '../../src/powers/PowerRegistry';

const SOURCES = import.meta.glob<string>('../../src/**/*.ts', {
  query: '?raw',
  import: 'default',
  eager: true,
});

/** Every text that the code hands to `t()` or `msg()` word for word. */
function textsInCode(): string[] {
  const texts: string[] = [];
  for (const [path, code] of Object.entries(SOURCES)) {
    if (!/\b(t|msg)\(/.test(code)) continue;
    const collect = (node: ts.Node): void => {
      if (ts.isStringLiteralLike(node)) texts.push(node.text);
      else if (ts.isConditionalExpression(node)) [node.whenTrue, node.whenFalse].forEach(collect);
    };
    const visit = (node: ts.Node): void => {
      if (ts.isCallExpression(node) && ts.isIdentifier(node.expression)) {
        if (['t', 'msg'].includes(node.expression.text) && node.arguments[0])
          collect(node.arguments[0]);
      }
      ts.forEachChild(node, visit);
    };
    visit(ts.createSourceFile(path, code, ts.ScriptTarget.Latest));
  }
  return texts;
}

/** Texts from the tables of the game, which are translated where they are shown. */
function textsInTables(): string[] {
  return [
    ...ALL_POWERS.flatMap((p) => [p.name, p.description, p.rarity, p.curse?.description ?? '']),
    ...PAIRS.flatMap((p) => [p.name, p.text]),
    ...Object.values(BUILDS).map((b) => b.name),
    ...NUMBERS.flatMap((n) => [n.name, n.text]),
    ...Object.values(PASSENGER_TYPES).flatMap((p) => [
      p.name,
      p.tagline,
      ...Object.values(p.lines).flat(),
    ]),
  ];
}

export function shownTexts(): string[] {
  return [...new Set([...textsInCode(), ...textsInTables()])].filter((text) => /\p{L}/u.test(text));
}
