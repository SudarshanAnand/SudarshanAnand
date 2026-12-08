import fs from 'node:fs/promises';
import path from 'node:path';

const README_PATH = path.resolve(process.cwd(), 'README.md');
const START_MARKER = '<!-- PULSE:START -->';
const END_MARKER = '<!-- PULSE:END -->';

async function fetchJson(url) {
  const headers = {
    Accept: 'application/vnd.github+json',
    'User-Agent': 'SudarshanAnand-Profile-Pulse',
  };
  if (process.env.GITHUB_TOKEN) {
    headers.Authorization = `Bearer ${process.env.GITHUB_TOKEN}`;
  }
  const res = await fetch(url, { headers });
  if (!res.ok) {
    throw new Error(`GitHub API ${res.status} for ${url}`);
  }
  return res.json();
}

function formatRepoLinks(repos) {
  return repos
    .filter((r) => !r.fork && !r.archived)
    .sort((a, b) => new Date(b.pushed_at).getTime() - new Date(a.pushed_at).getTime())
    .slice(0, 6)
    .map((r) => `[<code>${r.name.replace(/-/g, '&#8209;')}</code>](${r.html_url})`)
    .join(' &bull; ');
}

async function main() {
  const [userRepos, orgRepos] = await Promise.all([
    fetchJson('https://api.github.com/users/SudarshanAnand/repos?per_page=100&type=owner'),
    fetchJson('https://api.github.com/orgs/AnalogousColors/repos?per_page=100'),
  ]);

  const allRepos = [...userRepos, ...orgRepos].filter((r) => !r.fork);
  const totalStars = allRepos.reduce((acc, r) => acc + (r.stargazers_count || 0), 0);
  const latest = [...allRepos].sort(
    (a, b) => new Date(b.pushed_at).getTime() - new Date(a.pushed_at).getTime()
  )[0];
  const timestamp = new Date().toISOString().slice(0, 10);

  const pulseTable = [
    '| Scope | Public Repositories &amp; Live Telemetry |',
    '| :--- | :--- |',
    `| **Personal (\`@SudarshanAnand\`)** | ${formatRepoLinks(userRepos) || '_None_'} &mdash; Latest push: [\`${latest?.name || 'analogouscolors'}\`](${latest?.html_url || 'https://github.com/SudarshanAnand'}) |`,
    `| **Org (\`@AnalogousColors\`)** | ${formatRepoLinks(orgRepos) || '_None_'} &mdash; **${totalStars}** stars &bull; Synced \`${timestamp}\` |`,
  ].join('\n');

  const readme = await fs.readFile(README_PATH, 'utf8');
  const startIdx = readme.indexOf(START_MARKER);
  const endIdx = readme.indexOf(END_MARKER);
  if (startIdx === -1 || endIdx === -1 || endIdx <= startIdx) {
    throw new Error('PULSE markers not found in README.md');
  }

  const updated =
    readme.slice(0, startIdx + START_MARKER.length) +
    '\n' +
    pulseTable +
    '\n' +
    readme.slice(endIdx);

  if (updated !== readme) {
    await fs.writeFile(README_PATH, updated, 'utf8');
    console.log('Updated README.md pulse section.');
  } else {
    console.log('README.md pulse section already up to date.');
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
