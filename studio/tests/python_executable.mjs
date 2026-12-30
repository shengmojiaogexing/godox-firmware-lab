// Match the active CI interpreter and Windows or POSIX virtual environments.
import fs from 'node:fs';
import path from 'node:path';

export function pythonExecutable(repo) {
  if (process.env.PYTHON) return process.env.PYTHON;
  const win = process.platform === 'win32';
  for (const root of [repo, path.dirname(repo)]) {
    const file = path.join(root, '.venv', win ? 'Scripts/python.exe' : 'bin/python');
    if (fs.statSync(file, {throwIfNoEntry:false})?.isFile()) return file;
  }
  return win ? 'python' : 'python3';
}
