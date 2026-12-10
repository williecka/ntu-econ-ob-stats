const {test} = require('node:test');
const assert = require('node:assert/strict');
const {waitForArtifact} = require('../scripts/wait_pages_artifact.cjs');
const artifact = {id: 123, name: 'github-pages', size_in_bytes: 100, expired: false};
function options(responses, attempts = responses.length) {
  let calls = 0;
  return {api: 'https://api.github.com', repository: 'owner/repo', runId: 456,
    artifactId: 123, token: 'test-only', attempts, sleep: async () => {},
    fetcher: async url => {
      assert.match(url, /\/actions\/runs\/456\/artifacts/);
      const item = responses[calls++];
      return typeof item === 'number' ? {ok: false, status: item} :
        {ok: true, json: async () => ({artifacts: item})};
    }};
}
test('eventual visibility requires two matching confirmations', async () => {
  await waitForArtifact(options([[], [], [artifact], [artifact]]));
});
test('missing, wrong, empty, expired and duplicate artifacts block deployment', async () => {
  for (const list of [[], [{...artifact, id: 99}], [{...artifact, size_in_bytes: 0}],
    [{...artifact, expired: true}], [artifact, {...artifact, id: 99}]]) {
    await assert.rejects(waitForArtifact(options([list, list])));
  }
});
test('transient service error can recover; permission error fails', async () => {
  await waitForArtifact(options([503, [artifact], [artifact]]));
  await assert.rejects(waitForArtifact(options([403])), /HTTP 403/);
});
test('one observation is insufficient', async () => {
  await assert.rejects(waitForArtifact(options([[artifact]])), /blocked/);
});
