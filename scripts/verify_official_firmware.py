"""Check every registered Godox mirror without replacing the user's stock files.

From the repository root run:
    python scripts/verify_official_firmware.py --out work/official-check
Add --vectors to prepare the optional Android FirmwareArchiveRunner input.
The destination contains manufacturer files. Keep it local.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import sys
import tempfile
from urllib.parse import urlsplit, unquote

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from studio import fw_fetcher as fetcher  # noqa: E402
import common  # noqa: E402


def digest(data):
    return hashlib.sha256(data).hexdigest()


def inspect_url(job, replay):
    url, models = job
    with tempfile.TemporaryDirectory(prefix="openflash-official-") as tmp:
        if replay is None:
            filename, final = fetcher._download_to_temp(url, tmp)
            path = Path(filename)
        else:
            path = replay / (digest(url.encode()) + ".archive")
            final = url
        if not 0 < path.stat().st_size <= fetcher.MAX_ARCHIVE_BYTES:
            raise ValueError("unexpected archive size")
        data = path.read_bytes()
        sha = digest(data)
        name = Path(unquote(urlsplit(final).path)).name
        matches = []
        for model, source in models:
            if fetcher._is_rar_head(data[:16], name) and not source.get("rar_sha256"):
                raise ValueError(f"{model}: unregistered RAR archive")
            payload, member = fetcher.read_official_archive(
                str(path), name, source, source["sha256"], source["expected_filename"], tmp)
            if digest(payload) != source["sha256"]:
                raise ValueError(f"{model}: firmware digest mismatch")
            matches.append({"model": model, "member": member, "sha256": digest(payload),
                            "size": len(payload)})
        return data, {"url": url, "final": final, "archive_sha256": sha, "matches": matches}


def build_outputs(root, vectors):
    """Build desktop references for every source and both versions of dual inputs."""
    import antireplay
    import container

    rows = []
    key = 0x6B21
    for model in sorted(fetcher._device_ids()):
        mod = fetcher._load_device(model)
        info = mod.DEVICE
        path = root / info["image"]
        for sha in dict.fromkeys(filter(None, [info["sha256"], info.get("alternate_sha256")])):
            candidates = (path, path.parent / "revisions" / sha / path.name)
            for candidate in candidates:
                if candidate.is_file():
                    stock = candidate.read_bytes()
                    if digest(stock) == sha:
                        break
            else:
                raise FileNotFoundError(f"missing {model} {sha[:12]} in {path.parent}")
            profile = common.stock_profile(info, sha)
            opts = common.normalize_options(profile, {})
            with antireplay.ar_secret_context(antireplay.normalize_ar_secret("")):
                patched, _ = common.call_with_options(mod.apply, stock, key, options=opts or None)
            filename, wrapper = common.format_output_names(
                profile, key, opts, antireplay.classify_ar_secret("")["fingerprint"])
            raw = sha + ".raw"
            (vectors / raw).write_bytes(stock)
            rows.append((model, raw, "0", digest(patched), filename))
            if wrapper:
                rows.append((model, raw, "1", digest(container.build(patched, wrapper)), wrapper))
    write_index(vectors / "outputs.tsv", rows)
    return len(rows)


def write_index(path, rows):
    path.write_text("".join("\t".join(row) + "\n" for row in sorted(rows)), encoding="utf8", newline="\n")


def check_pages(sources):
    pages = sorted({src["page_url"] for src in sources.values()})
    def links(url):
        items, _ = fetcher._fetch_listing_cached(url)
        return {row["download_url"] for row in items}

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = dict(zip(pages, pool.map(links, pages)))
    return [model for model, src in sources.items() if src["urls"][0] not in results[src["page_url"]]]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="new local directory for the report and replay files")
    parser.add_argument("--replay", type=Path, help="offline replay from the archives folder of a trusted earlier run")
    parser.add_argument("--check-pages", action="store_true", help="check the live primary listing of each model")
    parser.add_argument("--vectors", action="store_true", help="prepare Android inputs using all registered stock files")
    parser.add_argument("--stock-root", type=Path, default=ROOT, help="root containing devices/ and revision backups")
    args = parser.parse_args()
    if args.replay and args.check_pages:
        parser.error("--replay is offline. Use --check-pages during a live download.")
    sources = fetcher.get_sources()
    jobs = {}
    for model, src in sorted(sources.items()):
        info = fetcher._load_device(model).DEVICE
        if not src["urls"] or src["sha256"] not in (info["sha256"], info.get("alternate_sha256")):
            raise ValueError(f"{model}: invalid official source")
        for url in src["urls"]:
            fetcher._encode_url(url)
            jobs.setdefault(url, []).append((model, src))
    out = args.out
    out.mkdir(parents=True, exist_ok=False)
    archives = out / "archives"
    archives.mkdir()
    vectors = out / "vectors"
    if args.vectors:
        vectors.mkdir()
    reports, errors, rows = [], [], []
    with ThreadPoolExecutor(max_workers=4) as pool:
        tasks = [(url, pool.submit(inspect_url, (url, models), args.replay)) for url, models in jobs.items()]
        for url, task in tasks:
            try:
                data, entry = task.result()
            except Exception as exc:
                errors.append({"url": url, "error": str(exc)})
                print(f"FAILED {url} {exc}", file=sys.stderr)
                continue
            reports.append(entry)
            (archives / (digest(url.encode()) + ".archive")).write_bytes(data)
            filename = entry["archive_sha256"] + ".pkg"
            if args.vectors:
                (vectors / filename).write_bytes(data)
            for match in entry["matches"]:
                rows.append((match["model"], filename, match["sha256"], urlsplit(url).hostname))
    report = {"mode": "replay" if args.replay else "download", "sources": reports, "errors": errors,
              "manual": sorted(set(fetcher._device_ids()) - sources.keys())}
    if args.check_pages:
        report["stale_pages"] = check_pages(sources)
        print("Outdated listing pages", report["stale_pages"])
    (out / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf8")
    print(f"Mirrors {len(reports)}/{len(jobs)}, matched inputs {len(rows)}, manual {report['manual']}")
    if errors or report.get("stale_pages"):
        return 1
    if args.vectors:
        write_index(vectors / "archives.tsv", rows)
        print("Android export references", build_outputs(args.stock_root, vectors))
    return 0


if __name__ == "__main__":
    sys.exit(main())
