import test from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const { CHECKS, makeRecord } = require('../checks.js');
test('has eight checks', () => assert.equal(CHECKS.length, 8));
test('record marks completed checks', () => { const state = {}; for (const c of CHECKS) state[c.id] = false; state.crs_declared = true; const r = makeRecord(state); assert.match(r, /\[x\] CRS declared/); assert.match(r, /Completed: 1 \/ 8/); });
