import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';

// Keep this standalone so the checks also run on Node 16 without extra packages.
function test(name, check) {
  check();
  console.log(`PASS ${name}`);
}

const source = readFileSync(new URL('../src/rhythm_toy/keyboard.js', import.meta.url), 'utf8');

function browser() {
  const events = [];
  const handlers = [];
  let unlocks = 0;
  const context = vm.createContext({
    window: {rhythmToy: {unlock: () => unlocks++}},
    document: {addEventListener: (_, handler) => handlers.push(handler)},
    emitEvent: (name, args) => events.push({name, action: args.action}),
  });
  vm.runInContext(source, context);
  return {
    events,
    handlers,
    context,
    unlocks: () => unlocks,
    key(key, options = {}) {
      let prevented = false;
      const event = {
        key, code: key === ' ' ? 'Space' : key,
        target: {closest: () => null},
        preventDefault: () => { prevented = true; },
        ...options,
      };
      handlers[0](event);
      return prevented;
    },
  };
}

test('Space toggles once, unlocks audio, and prevents page scrolling', () => {
  const page = browser();
  assert.equal(page.key(' '), true);
  assert.equal(page.key(' ', {repeat: true}), true);
  assert.deepEqual(page.events, [{name: 'rhythm-shortcut', action: 'toggle'}]);
  assert.equal(page.unlocks(), 1);
});

test('all four arrows adjust tempo and prevent page scrolling', () => {
  const page = browser();
  for (const key of ['ArrowUp', 'ArrowRight', 'ArrowDown', 'ArrowLeft']) {
    assert.equal(page.key(key), true);
  }
  assert.deepEqual(page.events.map(event => event.action), ['faster', 'faster', 'slower', 'slower']);
});

test('typing, editing tempo, modifier shortcuts, and composition keep native behavior', () => {
  const page = browser();
  const editable = {closest: () => ({})};
  assert.equal(page.key(' ', {target: editable}), false);
  assert.equal(page.key('ArrowUp', {target: editable}), false);
  assert.equal(page.key('ArrowLeft', {ctrlKey: true}), false);
  assert.equal(page.key(' ', {altKey: true}), false);
  assert.equal(page.key(' ', {metaKey: true}), false);
  assert.equal(page.key(' ', {isComposing: true}), false);
  assert.equal(page.key('a'), false);
  assert.equal(page.events.length, 0);
});

test('Space on a focused button lets its native click fire without a second toggle', () => {
  const page = browser();
  const button = {closest: selector => selector.startsWith('button') ? {} : null};
  assert.equal(page.key(' ', {target: button}), false);
  assert.equal(page.events.length, 0);
});

test('reloading the script does not install duplicate keyboard listeners', () => {
  const page = browser();
  vm.runInContext(source, page.context);
  assert.equal(page.handlers.length, 1);
});
