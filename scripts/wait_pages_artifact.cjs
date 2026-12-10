'use strict';

// Wait for visibility before a single deploy-pages call; never retry a deployment POST.
async function waitForArtifact({api, repository, runId, artifactId, token,
  fetcher = fetch, sleep = ms => new Promise(resolve => setTimeout(resolve, ms)), attempts = 12}) {
  if (!/^\d+$/.test(String(artifactId)) || !/^\d+$/.test(String(runId)) || !token)
    throw new Error('Missing run ID, uploaded artifact ID or GitHub token');
  let confirmations = 0;
  for (let attempt = 0; attempt < attempts; attempt++) {
    const response = await fetcher(`${api}/repos/${repository}/actions/runs/${runId}/artifacts?per_page=100`, {
      headers: {Authorization: `Bearer ${token}`, Accept: 'application/vnd.github+json',
        'X-GitHub-Api-Version': '2022-11-28'}, signal: AbortSignal.timeout(15000)
    });
    if (!response.ok) {
      if (response.status < 500 && response.status !== 429)
        throw new Error(`Artifact visibility check failed: HTTP ${response.status}`);
      confirmations = 0;
    } else {
      const result = await response.json();
      const matches = result.artifacts.filter(a => a.name === 'github-pages' && !a.expired);
      if (matches.length > 1) throw new Error('Ambiguous github-pages artifacts in this run');
      const visible = matches.length === 1 && String(matches[0].id) === String(artifactId) && matches[0].size_in_bytes > 0;
      confirmations = visible ? confirmations + 1 : 0;
      if (confirmations === 2) {
        console.log(`Confirmed github-pages artifact ${artifactId} in run ${runId}`);
        return;
      }
    }
    if (attempt + 1 < attempts) await sleep(5000);
  }
  throw new Error('Uploaded github-pages artifact did not become visible; deployment blocked');
}

module.exports = {waitForArtifact};
if (require.main === module) {
  waitForArtifact({api: process.env.GITHUB_API_URL || 'https://api.github.com',
    repository: process.env.GITHUB_REPOSITORY, runId: process.env.GITHUB_RUN_ID,
    artifactId: process.env.PAGES_ARTIFACT_ID, token: process.env.GH_TOKEN})
    .catch(error => { console.error(error.message); process.exitCode = 1; });
}
