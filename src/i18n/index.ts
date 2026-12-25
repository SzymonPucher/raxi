import { BuildId } from '../powers/builds';
import { PL } from './pl';
import { PL_HOW_TO } from './plHowTo';
import { PL_BUILD_STEMS, PL_POWERS } from './plPowers';

/**
 * Texts in two languages, done the way PodMania does it: English stays in the code and is the key
 * of its own translation. A text without a translation shows in English. `tests/I18n.test.ts`
 * fails if one is missing, or if an English text was changed and its translation was not.
 */
export type Language = 'en' | 'pl';

export const LANGUAGES: ReadonlyArray<{ id: Language; label: string }> = [
  { id: 'en', label: 'English' },
  { id: 'pl', label: 'Polski' },
];

export type TextParams = Record<string, string | number>;

const POLISH: Readonly<Record<string, string>> = { ...PL, ...PL_POWERS, ...PL_HOW_TO };

let language: Language = 'en';

export function isLanguage(value: unknown): value is Language {
  return LANGUAGES.some(({ id }) => id === value);
}

/** The language for someone who has not picked one yet: Polish if the browser asks for it. */
export function preferredLanguage(): Language {
  if (typeof navigator === 'undefined') return 'en';
  const wanted = navigator.languages?.length ? navigator.languages : [navigator.language];
  return wanted.some((l) => l?.toLowerCase().startsWith('pl')) ? 'pl' : 'en';
}

export function getLanguage(): Language {
  return language;
}

export function setLanguage(next: Language): void {
  language = next;
  if (typeof document === 'undefined') return;
  document.documentElement.lang = next;
  document.title = t('RAXI — Roguelike Arcade Taxi');
}

export function polishFor(source: string): string | undefined {
  return POLISH[source];
}

/** A number the way the current language writes it: 1.5, or 1,5 in Polish. Other texts stay as they are. */
export function num(value: string | number): string {
  return language === 'pl' ? String(value).replace(/^(\d+)\.(\d+)$/, '$1,$2') : String(value);
}

function fill(text: string, params: TextParams): string {
  return text.replace(/\{(\w+)\}/g, (hole, key: string) => {
    if (!(key in params)) return hole;
    return num(params[key]);
  });
}

/** The text in the current language, with `{name}` filled in from `params`. */
export function t(source: string, params?: TextParams): string {
  const text = language === 'pl' ? (POLISH[source] ?? source) : source;
  return params ? fill(text, params) : text;
}

/** Matches the words of a build in card texts, in the current language. Polish words come with all their endings. */
export function buildWords(id: BuildId, english: readonly string[]): RegExp {
  const words = language === 'pl' ? PL_BUILD_STEMS[id].map((stem) => `${stem}\\p{L}*`) : english;
  // Not inside a tag that an earlier build has put there
  return new RegExp(`(?<!\\p{L})(${words.join('|')})(?!\\p{L})(?![^<]*>|[^<]*</b>)`, 'gu');
}

/** Marks a text that is kept somewhere and translated later, where it is shown. */
export function msg(source: string): string {
  return source;
}
