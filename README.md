# speaker-opportunity-finder

**Automatically find conference speaking opportunities and open Calls for Papers (CFPs).**

`speaker-opportunity-finder` sweeps the public web and social platforms to surface places where you can apply to speak, then dedupes and exports a clean, dated shortlist. It ships tuned for the **Salesforce Agentforce / World Tour** ecosystem and the broader **agentic AI** conference circuit, and the query matrix is easy to retarget to any topic.

## What it does

- **Search sweep (`serper_sweep.py`)**: runs a matrix of `event x CFP term x platform` Google queries (via the Serper API), with and without date-range filters, then dedupes by URL.
- **Social sweep (`apify_sweep.py`)**: pulls LinkedIn and X/Twitter posts that announce speaker calls, using Apify actors with real date windows.
- **Parse + report (`scripts/cfsparse.py`, `md2pdf.py`)**: turns raw hits into a ranked Markdown shortlist and a shareable PDF.

## Quick start

```bash
pip install -r requirements.txt
export SERPER_API_KEY=your_serper_key      # https://serper.dev
export APIFY_TOKEN=your_apify_token        # https://apify.com

python3 serper_sweep.py serper.json --days 75
python3 apify_sweep.py  apify.json  --days 75 --max 40
python3 scripts/cfsparse.py                # parse + shortlist
```

## Retarget to your niche

Edit the event names, CFP terms, and platforms in `serper_sweep.py` to match your topic (DevOps, data, security, any ecosystem). The sweep logic stays the same.

## Notes

- Bring your own Serper and Apify keys (read from environment, nothing is committed).
- No scraped results or contact data ship with this repo. Use within each platform's terms of service.

## License

MIT
