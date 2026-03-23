# IR Multisite Downloader

Standalone, YAML-driven acquisition utility for public Investor Relations websites.

The acquisition layer supports both explicit `seed_urls` and lighter historical mode via `entry_site` plus `target_years`.
In historical mode, the crawler prioritizes archive-like IR sections, detects year cues in URLs/page content, and emits coverage-oriented reports.
It also supports per-company checkpoints/resume and an optional Selenium fallback for JS-hidden archive surfaces.

## Usage

```bash
python scripts/external/ir_multisite_downloader.py discover --config scripts/external/sample_majors.yaml
python scripts/external/ir_multisite_downloader.py full-run --config scripts/external/sample_majors.yaml
python scripts/external/ir_multisite_downloader.py full-run --config scripts/external/sample_majors.yaml --dry-run
python scripts/external/ir_multisite_downloader.py full-run --config scripts/external/sample_majors_historical_recovery.yaml --company petrobras
python scripts/external/ir_multisite_downloader.py full-run --config scripts/external/sample_majors_historical_recovery.yaml --company bp --only-missing-years
python scripts/external/ir_multisite_downloader.py full-run --config scripts/external/sample_majors_historical_recovery.yaml --company totalenergies --year 2024 --section results
python scripts/external/ir_multisite_downloader.py full-run --config scripts/external/sample_majors_historical_ultrafast.yaml
bash scripts/external/run_historical_parallel.sh scripts/external/sample_majors_historical_ultrafast.yaml
python scripts/external/normalize_ir_corpus.py --input-root data/ir_corpora/oil_majors_ir_validation --output-root data/normalized_corpora/oil_majors_ir_validation
```

Docker build and run:

```bash
docker build -t ir-normalizer -f scripts/external/Dockerfile .
docker run --rm \
  -v "$(pwd)/data:/app/data" \
  -v "$(pwd)/scripts/external:/app/scripts/external" \
  ir-normalizer \
  --input-root data/ir_corpora/oil_majors_ir_validation \
  --output-root data/normalized_corpora/oil_majors_ir_validation
```

Docker Compose:

```bash
docker compose -f scripts/external/docker-compose.yml build
docker compose -f scripts/external/docker-compose.yml run --rm normalizer
```

Acquisition dependencies:

```bash
pip install -r scripts/external/requirements_acquisition.txt
```

`.env` support for LLM-guided discovery:

```bash
EXTERNAL_IR_LLM_PROVIDER=chatollama
EXTERNAL_IR_OLLAMA_MODEL=llama3.1
OLLAMA_HOST=http://127.0.0.1:11434

# or

EXTERNAL_IR_LLM_PROVIDER=openai
EXTERNAL_IR_OPENAI_MODEL=gpt-4.1-mini
OPENAI_API_KEY=your_key_here
```

- `chatollama` and `openai` are both supported through `.env`.
- When enabled and reachable, the LLM is used to prune suspicious discovery pages, not to replace the heuristic crawler.

Browser-backed fallback:

- Selenium is optional and only used for likely under-harvested archive pages.
- Local validation works with a real browser runtime such as macOS `Google Chrome.app`.
- In lightweight mode, the acquisition stack still runs without Selenium.
- If you want containerized Selenium later, add Chromium plus a matching driver as an explicit runtime profile instead of making browser automation the default path.
- Terminal runs now show `tqdm` progress bars for companies, pages, and document downloads unless `--no-progress` is passed.
- Targeted reruns are available with `--company`, `--year`, `--section`, `--only-missing-years`, and `--only-under-harvested`.
- Document downloads can now run in parallel via `defaults.download_workers` in the YAML. Keep this modest, for example `4` to `8`.
- For maximum throughput, use the `ultrafast` config and run one process per company with [`run_historical_parallel.sh`](/Users/robinsongarcia/projects/dynamic-semantic-graph-exploration/scripts/external/run_historical_parallel.sh).

Extraction notes:

- PDF extraction uses `pypdf` first and falls back to `pdftotext` inside Docker when parser-level failures occur.
- Legacy `.doc` extraction uses `antiword` and `catdoc` in the container image.
- OCR is not implemented. For image-only PDFs, the code exposes a future-facing hook named `answer_prompt_about_pdf_page_image(...)` so a vision-capable implementation can later answer prompts about rasterized PDF pages without changing the normalization contract.

## Outputs

- `data/ir_corpora/<dataset>/<company>/<section>/<year>/<document_type>/...`
- `data/ir_corpora/<dataset>/<company>/_manifests/manifest.json`
- `data/ir_corpora/<dataset>/<company>/_checkpoints/*.json`
- `data/ir_corpora/<dataset>/global_manifests/global_manifest.json`
- `data/ir_corpora/<dataset>/global_manifests/discovery_report.json`
- `data/ir_corpora/<dataset>/global_manifests/site_discovery_report.json`
- `data/ir_corpora/<dataset>/global_manifests/historical_coverage_report.json`
- `data/ir_corpora/<dataset>/global_manifests/completeness_diagnostics.json`
- `data/ir_corpora/<dataset>/global_manifests/robustness_report.json`
- `data/normalized_corpora/<dataset>/documents/*.json`
- `data/normalized_corpora/<dataset>/extracted/*.txt`
- `data/normalized_corpora/<dataset>/expanded_archives/...`
- `data/normalized_corpora/<dataset>/manifests/corpus_manifest.json`

## Notes

- No imports from `src/dsge/`.
- LLM classification is optional and degrades gracefully when provider access is unavailable.
- Discovery is domain-restricted and prioritizes IR-relevant sections using heuristics before optional LLM refinement.
- Per-company summaries now include requested years, detected years, covered years, missing years, and document counts by year/section/type.
- Selenium fallback is optional and only triggered for likely under-harvested archive pages.
- The normalization image is the lightweight mode: no Selenium fallback is enabled.
- If Selenium is added later, Chromium and a matching driver should be installed as an explicit optional mode instead of making the default image browser-heavy.
