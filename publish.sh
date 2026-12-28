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
for f in TiviMate_Playlist.m3u REPORT.md EPG.md; do if [ -f $f ]; then git add $f; fi; done
git diff --cached --quiet || { git commit -q -m "$1 $(date -u +%F)"; git pull -q --rebase; git push -q; }
