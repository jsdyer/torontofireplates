import test from 'node:test';
import assert from 'node:assert/strict';
import { splitState } from '../web/model.mjs';

test('endpoints expose a single edition and valid percentages always sum to 100', () => {
  for (const [input, early] of [[-23,0], [104,100], ['34.8',35], ['broken',50], [37,37]]) {
    const state = splitState(input);
    assert.equal(state.early, early);
    assert.equal(state.early + state.late, 100);
    assert.equal(state.description, `${early}% 1884, ${100-early}% 1890`);
  }
});
