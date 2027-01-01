#!/bin/bash
# Saves the playlist and reports to main. The guide goes to its own branch, replaced each time so the repository stays small.
set -e
git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
if [ -f guide.xml.gz ] && [ -f mapping.json ]; then
  l=$(for f in guide.xml.gz mapping.json; do printf '100644 blob %s\t%s\n' "$(git hash-object -w $f)" $f; done
      if [ -f /tmp/sources.tsv ]; then gzip -9nc /tmp/sources.tsv > sources.tsv.gz; printf '100644 blob %s\tsources.tsv.gz\n' "$(git hash-object -w sources.tsv.gz)"; fi)
  c=$(git commit-tree "$(echo "$l" | git mktree)" -m "TV guide $(date -u '+%F %H:%M')")
  git push -q -f origin "$c:refs/heads/epg"
fi
# Put the results on top of the newest main, so a change made while the test was running is never lost or in conflict.
# Only files this run changed: a guide refresh must never put an older playlist back.
changed=$(git diff --name-only HEAD -- TiviMate_Playlist.m3u REPORT.md EPG.md)
if [ -z "$changed" ]; then exit 0; fi
for try in 1 2 3; do
  rm -rf /tmp/out; mkdir -p /tmp/out
  cp $changed /tmp/out/ 2>/dev/null || true
  git fetch -q origin main
  git checkout -q -f -B main FETCH_HEAD
  cp /tmp/out/* .
  git add TiviMate_Playlist.m3u REPORT.md EPG.md
  if git diff --cached --quiet; then exit 0; fi
  git commit -q -m "$1 $(date -u +%F)"
  if git push -q origin main; then exit 0; fi
  sleep 10
done
exit 1
