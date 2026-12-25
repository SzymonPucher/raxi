import { afterEach, describe, expect, it } from 'vitest';
import { Language, buildWords, num, polishFor, setLanguage, t } from '../src/i18n';
import { PL } from '../src/i18n/pl';
import { PL_HOW_TO } from '../src/i18n/plHowTo';
import { PL_POWERS } from '../src/i18n/plPowers';
import { BUILDS, BuildId } from '../src/powers/builds';
import { ALL_POWERS, defaultPowerRegistry } from '../src/powers/PowerRegistry';
import { highlightWords } from '../src/ui/screens/PowerCard';
import { shownTexts } from './helpers/shownTexts';

const matches = (text: string, pattern: RegExp): string[] => (text.match(pattern) ?? []).sort();

describe('Polish version', () => {
  afterEach(() => setLanguage('en'));

  const texts = shownTexts();

  it('finds the texts of the game', () => {
    expect(texts.length).toBeGreaterThan(700);
    expect(texts).toContain('🚖 NEW SHIFT');
    expect(texts).toContain('Turbocharger');
  });

  it('has a translation for every text', () => {
    expect(texts.filter((text) => !polishFor(text))).toEqual([]);
  });

  it('has no translation left over from a text that is gone', () => {
    const shown = new Set(texts);
    expect(
      Object.keys({ ...PL, ...PL_HOW_TO, ...PL_POWERS }).filter((text) => !shown.has(text))
    ).toEqual([]);
  });

  it('keeps every placeholder and every tag', () => {
    for (const text of texts) {
      const polish = polishFor(text)!;
      expect(matches(polish, /\{\w+\}/g), text).toEqual(matches(text, /\{\w+\}/g));
      expect(matches(polish, /<[^>]*>/g), text).toEqual(matches(text, /<[^>]*>/g));
    }
  });

  it('keeps the numbers of every card', () => {
    // "half", "double" and the like are written out in one language or the other
    const written = new Set(['50', '2', '3', '1', '4']);
    const numbers = (text: string): string[] =>
      matches(text.replace(/(\d),(\d)/g, '$1.$2'), /\d+(\.\d+)?/g).filter((n) => !written.has(n));
    for (const { name, description, curse } of ALL_POWERS) {
      for (const text of [description, curse?.description ?? '']) {
        expect(numbers(polishFor(text) ?? ''), name).toEqual(numbers(text));
      }
    }
  });

  it('fills in values and writes decimals with a comma', () => {
    setLanguage('pl');
    expect(t('AIRTIME {airtime}s', { airtime: '1.4' })).toBe('LOT 1,4 s');
    expect(num(1.5)).toBe('1,5');
    setLanguage('en');
    expect(t('AIRTIME {airtime}s', { airtime: '1.4' })).toBe('AIRTIME 1.4s');
  });

  it('colors the words of a build in Polish wherever it does in English', () => {
    const named = (language: Language, text: string, id: BuildId): boolean => {
      setLanguage(language);
      return buildWords(id, BUILDS[id].words).test(t(text));
    };
    for (const power of ALL_POWERS) {
      const words = (power.builds ?? []).filter((id) => named('en', power.description, id));
      expect(
        words.filter((id) => !named('pl', power.description, id)),
        power.name
      ).toEqual([]);
    }
    setLanguage('pl');
    expect(highlightWords(defaultPowerRegistry.get('hot_rims')!)).toMatch(
      /<b style="color:#ff7043">Żar<\/b>/
    );
  });
});
