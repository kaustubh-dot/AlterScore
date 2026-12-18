import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const frontendRoot = path.resolve(here, '..');
const read = (relativePath) => fs.readFileSync(path.join(frontendRoot, relativePath), 'utf8');

test('research and admin routes are absent from the public app', () => {
  const app = read('src/App.jsx');

  assert.doesNotMatch(app, /ResearchLab|path="\/(research|admin)"/);
});

test('legacy client question data is absent from the active frontend graph', () => {
  const sourceFiles = [];
  const walk = (directory) => {
    for (const entry of fs.readdirSync(directory, { withFileTypes: true })) {
      const fullPath = path.join(directory, entry.name);
      if (entry.isDirectory()) walk(fullPath);
      else if (/\.(js|jsx|mjs)$/.test(entry.name)) sourceFiles.push(fullPath);
    }
  };
  walk(path.join(frontendRoot, 'src'));
  const combined = sourceFiles.map((filePath) => fs.readFileSync(filePath, 'utf8')).join('\n');
  assert.doesNotMatch(combined, /data[\\/]questions\.js/);
  assert.doesNotMatch(combined, /VITE_ADMIN_PASSCODE/);
});

test('frontend package keeps the research dependency surface out of serving', () => {
  const packageJson = JSON.parse(read('package.json'));
  const dependencies = Object.keys(packageJson.dependencies || {});
  for (const forbidden of ['recharts', 'xgboost', 'shap', 'torch', 'tensorflow']) {
    assert.ok(!dependencies.includes(forbidden), `${forbidden} must not be a frontend dependency`);
  }
});
