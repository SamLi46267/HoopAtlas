import assert from 'node:assert/strict';
import { test } from 'node:test';
import { splitInches, joinInches, fromCentimeters, CM_PER_INCH } from './src/api/measurements.ts';

test('imperial and metric measurements preserve the same canonical inches', () => {
  assert.deepEqual(splitInches(82), { feet: 6, inches: 10 });
  assert.deepEqual(splitInches(83.999), { feet: 7, inches: 0 });
  assert.equal(joinInches('6', '10.5'), 82.5);
  assert.equal(fromCentimeters(String(82.5 * CM_PER_INCH)), 82.5);
  assert.equal(fromCentimeters(''), '');
  assert.equal(joinInches('', '10'), '');
  assert.equal(joinInches('6', '12'), '');
  assert.equal(joinInches('6.5', '4'), '');
});
