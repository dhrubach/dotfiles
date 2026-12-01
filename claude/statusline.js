const { execSync } = require('child_process');

let input = '';
process.stdin.on('data', (chunk) => { input += chunk; });
process.stdin.on('end', () => {
  let dir = process.cwd();
  let parsedData = null;

  try {
    parsedData = JSON.parse(input);
    dir = (parsedData.workspace && parsedData.workspace.current_dir) || parsedData.cwd || dir;
  } catch {
    // fall back to process.cwd() above
  }
  const name = dir.split(/[\\/]/).filter(Boolean).pop() || dir;

  // PCT (British Columbia) is UTC-7 all year. Compute from UTC with a fixed
  // offset; Node's bundled tz data may still apply the old UTC-8 winter rule.
  const pct = new Date(Date.now() - 7 * 60 * 60 * 1000);
  const time = [pct.getUTCHours(), pct.getUTCMinutes(), pct.getUTCSeconds()]
    .map((n) => String(n).padStart(2, '0'))
    .join(':') + ' PCT';

  const sessionTimer = formatDuration(parsedData?.cost?.total_duration_ms);

  const esc = String.fromCharCode(27);
  const dim = (s) => `${esc}[2m${s}${esc}[0m`;
  const cyan = (s) => `${esc}[2;36m${s}${esc}[0m`;
  const yellow = (s) => `${esc}[2;33m${s}${esc}[0m`;
  const green = (s) => `${esc}[2;32m${s}${esc}[0m`;

  const gitInfo = getGitStatus(dir);
  const usageInfo = getClaudeUsage(parsedData);

  const parts = [cyan(name), dim(time)];
  if (sessionTimer) parts.push(dim(`Session: ${sessionTimer}`));

  if (gitInfo) parts.push(gitInfo);
  if (usageInfo) parts.push(dim(usageInfo));

  process.stdout.write(parts.join(dim(' | ')));
});

function formatDuration(ms) {
  if (typeof ms !== 'number' || !Number.isFinite(ms) || ms < 0) return null;
  const totalSec = Math.floor(ms / 1000);
  const h = Math.floor(totalSec / 3600);
  const m = Math.floor((totalSec % 3600) / 60);
  const s = totalSec % 60;
  return `${h}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;
}

function getGitStatus(dir) {
  const run = (cmd) => execSync(cmd, { cwd: dir, stdio: ['ignore', 'pipe', 'ignore'] }).toString().trim();
  try {
    run('git rev-parse --is-inside-work-tree');
  } catch {
    return null;
  }

  let branch;
  try {
    branch = run('git symbolic-ref --short HEAD');
  } catch {
    try {
      branch = run('git rev-parse --short HEAD');
    } catch {
      branch = '?';
    }
  }

  let porcelain = '';
  try {
    porcelain = run('git status --porcelain');
  } catch {
    porcelain = '';
  }

  const esc = String.fromCharCode(27);
  const yellow = (s) => `${esc}[2;33m${s}${esc}[0m`;
  const green = (s) => `${esc}[2;32m${s}${esc}[0m`;

  if (!porcelain) {
    return green(branch);
  }

  const lines = porcelain.split('\n').filter(Boolean);
  return yellow(`${branch} *${lines.length}`);
}

function getClaudeUsage(data) {
  if (!data) return null;

  const model = data.model?.display_name || 'Claude';
  const totalCost = data.cost?.total_cost_usd ?? 0;
  const cost = `$${Number(totalCost).toFixed(2)}`;
  const contextPct = data.context_window?.used_percentage ?? 0;
  const rateLimit5h = data.rate_limits?.five_hour?.used_percentage;

  const limitText = rateLimit5h !== undefined && rateLimit5h !== null ? `${rateLimit5h}%` : 'N/A';

  return `[${model}] Cost: ${cost} | Context: ${contextPct}% | 5h Limit: ${limitText}`;
}