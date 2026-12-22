#!/usr/bin/env bash
# Saves the raw NuGet API answers behind the numbers in the package-comparison table of /csharp/.
# Download counts change daily, so each file is stamped with the time it was fetched.
set -eu
cd "$(dirname "$0")"; mkdir -p results/nuget
stamp=$(date -u +%FT%TZ)
for id in tesseractocr tesseract; do
  curl -sSL --compressed "https://api.nuget.org/v3/registration5-gz-semver2/$id/index.json" -o results/nuget/registration-$id.json
  curl -sSL "https://api.nuget.org/v3-flatcontainer/$id/index.json" -o results/nuget/versions-$id.json
  curl -sSL "https://azuresearch-usnc.nuget.org/query?q=packageid:$id&take=1&prerelease=false&semVerLevel=2.0.0" -o results/nuget/search-$id.json
done
echo "fetched_utc=$stamp" > results/nuget/FETCHED.txt
python3 - <<'PY'
import json
out=["package\tversion\tpublished_utc\tauthors"]
for pid in ("tesseractocr","tesseract"):
    d=json.load(open(f"results/nuget/registration-{pid}.json"))
    for page in d["items"]:
        for it in page.get("items",[]):
            c=it["catalogEntry"]; out.append(f'{c["id"]}\t{c["version"]}\t{c.get("published","")}\t{c.get("authors","")}')
open("results/nuget/versions-published.tsv","w").write("\n".join(out)+"\n")
for pid in ("tesseractocr","tesseract"):
    s=json.load(open(f"results/nuget/search-{pid}.json"))["data"][0]
    print(pid, s["version"], "downloads", s["totalDownloads"], "authors", s["authors"])
PY
