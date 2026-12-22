// EIT Puzzle R02 | Standalone, offline reference. Input is a JSON array.
import { readFileSync } from 'node:fs';

class Invalid extends Error {}
function requireValid(ok) {
  if (!ok) throw new Invalid();
}

function fields(obj, ...names) {
  requireValid(obj !== null && typeof obj === 'object' && !Array.isArray(obj)
    && Object.keys(obj).length === names.length
    && names.every(k => Object.hasOwn(obj, k)));
}

// A vertex (i,j) records consumed prefixes. Traverse zero-cost edges at
// the front of the queue and unit-cost edges at the back (0-1 BFS).
function distance(a, b) {
  const width = b.length + 1;
  const cost = Array((a.length + 1) * width).fill(Infinity);
  const queue = [0];
  cost[0] = 0;
  while (queue.length) {
    const v = queue.shift();
    const i = Math.floor(v / width), j = v % width;
    const relax = (next, weight) => {
      const offer = cost[v] + weight;
      if (offer >= cost[next]) return;
      cost[next] = offer;
      if (weight === 0) queue.unshift(next);
      else queue.push(next);
    };
    if (i < a.length) relax(v + width, 1);
    if (j < b.length) relax(v + 1, 1);
    if (i < a.length && j < b.length) {
      relax(v + width + 1, Number(a[i] !== b[j]));
    }
  }
  return cost.at(-1);
}

function spell(data) {
  fields(data, 'word', 'choices');
  const {word, choices} = data;
  const valid = s => typeof s === 'string' && s.length <= 12 && !/[^a-z]/.test(s);
  requireValid(valid(word) && Array.isArray(choices)
    && choices.length >= 2 && choices.length <= 6
    && choices.every(valid) && new Set(choices).size === choices.length);
  const distances = choices.map(other => distance(word, other));
  const best = Math.min(...distances);
  const answer = distances.flatMap((n, i) => n === best ? [i] : []).join(',');
  return {answer, distances};
}

function caps(data) {
  fields(data, 'text');
  requireValid(typeof data.text === 'string');
  // Spread by Unicode code point so an astral symbol advances one position.
  const chars = [...data.text];
  requireValid(chars.length <= 200 && chars.every(c => {
    const n = c.codePointAt(0);
    return n < 0xd800 || n > 0xdfff;
  }));
  const upper = c => 'A' <= c && c <= 'Z';
  const letter = c => upper(c) || ('a' <= c && c <= 'z');
  const words = [], spans = [];
  let i = 0;
  while (i < chars.length) {
    const start = i++;
    if (!letter(chars[start])) continue;
    while (i < chars.length && letter(chars[i])) ++i;
    if (upper(chars[start])) {
      words.push(chars.slice(start, i).join(''));
      spans.push([start, i]);
    }
  }
  return {answer: words.join(' '), spans};
}

// Recursive descent over a single expression. The only skipped character
// is ASCII space, and every literal and intermediate value is a BigInt.
function math(data) {
  fields(data, 'expr');
  const s = data.expr;
  requireValid(typeof s === 'string' && s.length > 0 && s.length <= 120);
  let i = 0;
  function peek() {
    while (s[i] === ' ') ++i;
    return s[i];
  }
  function atom() {
    if (peek() === '(') {
      ++i;
      const v = sum();
      requireValid(peek() === ')');
      ++i;
      return v;
    }
    const start = i;
    while (i < s.length && '0' <= s[i] && s[i] <= '9') ++i;
    requireValid(i > start && (i === start + 1 || s[start] !== '0'));
    return BigInt(s.slice(start, i));
  }
  function product() {
    let v = atom();
    while (peek() === '*') {
      ++i;
      v *= atom();
    }
    return v;
  }
  function sum() {
    let v = product();
    while (peek() === '+' || peek() === '-') {
      const sign = s[i++];
      const rhs = product();
      v = sign === '+' ? v + rhs : v - rhs;
    }
    return v;
  }
  const result = sum();
  requireValid(peek() === undefined);
  return {answer: String(result)};
}

function base(data) {
  fields(data, 'base', 'numeral');
  const {base, numeral} = data;
  requireValid(Number.isInteger(base) && base >= 2 && base <= 36
    && typeof numeral === 'string' && numeral.length >= 1 && numeral.length <= 64);
  let value = 0n;
  for (const [i, symbol] of [...numeral].reverse().entries()) {
    const digit = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ'.indexOf(symbol);
    requireValid(digit >= 0 && digit < base);
    value += BigInt(digit) * BigInt(base) ** BigInt(i);
  }
  return {answer: String(value)};
}

function series(data) {
  fields(data, 'order', 'terms');
  const {order, terms} = data;
  requireValid(Number.isInteger(order) && order >= 0 && order <= 5
    && Array.isArray(terms) && terms.length >= order + 2 && terms.length <= 12
    && terms.every(v => Number.isInteger(v) && Math.abs(v) <= 1000000));
  // Interpolate the first order+1 samples at positions 0..order.
  // At the following integer positions all Lagrange weights are integers.
  function at(x) {
    let result = 0n;
    for (let j = 0; j <= order; ++j) {
      let top = 1n, bottom = 1n;
      for (let k = 0; k <= order; ++k) {
        if (j === k) continue;
        top *= BigInt(x - k);
        bottom *= BigInt(j - k);
      }
      if (top % bottom !== 0n) throw new Error('nonintegral interpolation weight');
      result += BigInt(terms[j]) * (top / bottom);
    }
    return result;
  }
  for (let i = order + 1; i < terms.length; ++i) {
    requireValid(at(i) === BigInt(terms[i]));
  }
  return {answer: String(at(terms.length))};
}

const methods = new Map([
  ['SPELL', spell], ['CAPS', caps], ['MATH', math], ['BASE', base], ['SERIES', series]
]);

if (process.argv.length !== 3) throw new Error('Usage: node oracle.mjs INPUT.json');
const cases = JSON.parse(readFileSync(process.argv[2], 'utf8'));
requireValid(Array.isArray(cases));
const results = Object.create(null);
for (const item of cases) {
  requireValid(typeof item?.id === 'string' && !Object.hasOwn(results, item.id));
  try {
    fields(item, 'id', 'family', 'data');
    requireValid(methods.has(item.family));
    results[item.id] = methods.get(item.family)(item.data);
  } catch (err) {
    if (!(err instanceof Invalid)) throw err;
    results[item.id] = {error: 'INVALID'};
  }
}
process.stdout.write(JSON.stringify(results) + '\n');
