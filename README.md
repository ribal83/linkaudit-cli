# linkaudit-cli

`linkaudit` walks a tree without following symlinks and reports links that are broken or point at absolute paths. Built for quick checks on shared storage, deploy trees, and NFS mounts where a stale link can break a job.

## Behavior
- Walks directories with `os.walk(..., followlinks=False)`.
- Inspects every symlink file and symlink directory.
- Reports `broken`, `absolute`, and both flags in one record.
- Skips relative links that resolve.
- `--json` prints a single JSON object with `root`, `count`, and `links`.
- `--csv PATH` writes the same records as CSV.
- Exit code is `1` when findings exist, `0` when clean, `2` on bad input.

## Usage
```sh
python -m linkaudit /srv --json
python -m linkaudit /srv --csv /tmp/symlinks.csv
```
Sample JSON:
```json
{
  "root": "/srv",
  "count": 1,
  "links": [
    {"path": "/srv/app/current", "target": "/opt/releases/42", "absolute": true, "broken": false}
  ]
}
```

## Edge cases
- A link can be both absolute and broken.
- Permission errors while reading a target are treated as broken.
- The root itself is checked when it is a symlink.
- CSV fields are quoted by the stdlib writer; no manual escaping.

## Tests
```sh
python -m unittest discover -s tests -v
```
Caveat: paths are reported as found; the tool does not canonicalize or rewrite links.
