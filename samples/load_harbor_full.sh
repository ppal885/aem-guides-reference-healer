#!/bin/zsh
# Puts samples/harbor-full into the local demo AEM in its broken state: one folder per kind of broken
# reference, and folders for Schematron findings, copied text, images without alt text and names, under
# one root map. Local author on 127.0.0.1 with its default login only. Run again to reset.
#   .venv/bin/python samples/gen_harbor_full.py samples/harbor-full
#   ./samples/load_harbor_full.sh
# The healthy set (v1) goes in first, so that AEM stores every reference by GUID and keeps a version of
# each file; the changes (v2) go in after, as new versions, so the agents can read what a target was.
set -e
A=http://127.0.0.1:4502
AUTH=admin:admin
ROOT=${ROOT:-/content/dam/harbor-full}
MAP=harbor_full.ditamap
FOLDERS=(id-missing wrong-content target-not-found keyref-broken conkeyref-broken reused-content schematron copied-text
  alt-text names images)
cd "$(dirname "$0")/harbor-full"

up() {  # version folder, relative file
  local dir=$(dirname "$2"); local target="$ROOT/$dir"; [ "$dir" = "." ] && target="$ROOT"
  local type=application/xml; [[ "$2" == *.png ]] && type=image/png
  curl -s -o /dev/null -u $AUTH -F "file=@$1/$2;type=$type" --form-string "fileName=$(basename $2)" \
    "$A$target.createasset.html"
}
stored() { curl -s -u $AUTH "$A$ROOT/$1/jcr:content/renditions/original/jcr:content/jcr:data"; }
state() { curl -s -u $AUTH "$A$ROOT/$1/jcr:content.json" | python3 -c "import json,sys; print(json.load(sys.stdin).get('guides:assetState',''))" 2>/dev/null; }
wait_for() {  # file, text it must hold[, version folder to upload it from again]
  # AEM's post-processing sometimes fails on a file uploaded a moment ago ("Node ... is not versionable",
  # 1 Dec 2026) and then never turns its references into GUIDs: that file is uploaded once more.
  local n=0 again=0
  until stored $1 | grep -q -- "$2"; do
    n=$((n + 1)); [ $n -gt 40 ] && { echo "timed out: $1" >&2; exit 1; }
    if [ -n "$3" ] && [ "$(state $1)" = FAILURE ]; then
      # Twice at most: a file AEM refuses each time is invalid (see error.log), not unlucky.
      again=$((again + 1)); [ $again -gt 2 ] && { echo "AEM refuses $1: see crx-quickstart/logs/error.log" >&2; exit 1; }
      echo "  AEM failed to process $1; uploading it again"; up $3 $1; sleep 5
    fi
    sleep 3
  done
}

# AEM rebuilds a map's key space when the map is saved through the Guides asset API, not when it is
# overwritten by an upload; and its key cache lives 10 minutes. Same as load_large_demo.sh.
save_map() {
  curl -s -u $AUTH "$A/bin/guides/v1/asset?path=$ROOT/$MAP" \
    | python3 -c "import json,sys,gzip; sys.stdout.buffer.write(gzip.compress(json.load(sys.stdin)['content'].encode('utf-8')))" > /tmp/harbor_map.$$.gz
  curl -s -o /dev/null -u $AUTH -F "file=@/tmp/harbor_map.$$.gz;type=application/gzip" -F "resourceType=GUIDES_RESOURCE" \
    --form-string "path=$ROOT/$MAP" "$A/bin/guides/v1/asset/update"
  rm -f /tmp/harbor_map.$$.gz
  curl -s -o /dev/null -u $AUTH "$A/bin/guides/v1/map/keys/space?rootMapPath=$ROOT/$MAP"
}

curl -s -o /dev/null -u $AUTH -X DELETE $A$ROOT
sleep 8
curl -s -o /dev/null -u $AUTH -F "jcr:primaryType=sling:Folder" -F "jcr:title=Harbor Backup: every case" $A$ROOT
for d in $FOLDERS; do curl -s -o /dev/null -u $AUTH -F "jcr:primaryType=sling:Folder" $A$ROOT/$d; done

echo "1/2 the healthy set (v1): images and targets first, then the topics that use them, then the map"
for f in $(cd v1 && ls images/*.png) schematron/rules.sch; do up v1 $f; done
TARGETS=(id-missing/install.dita id-missing/schedule.dita wrong-content/limits.dita target-not-found/restore_old.dita
  target-not-found/legacy_agent.dita keyref-broken/support.dita conkeyref-broken/notes.dita reused-content/common.dita)
for f in $TARGETS; do up v1 $f; done
sleep 15
for f in $(cd v1 && ls */*.dita); do (( ${TARGETS[(Ie)$f]} )) || up v1 $f; done
sleep 5
up v1 $MAP
wait_for $MAP 'href="GUID-' v1
for f in id-missing/quick_start.dita id-missing/set_up_mac.dita target-not-found/recover.dita target-not-found/migrate.dita \
  alt-text/console_home.dita; do wait_for $f 'href="GUID-' v1; done
for f in wrong-content/plan_backup.dita wrong-content/plan_media.dita reused-content/prepare.dita reused-content/prepare_vm.dita; do
  wait_for $f 'conref="GUID-' v1
done
save_map
sleep 10

echo "2/2 the changes (v2): renamed ids and keys, reworded text, a piece moved, files removed"
for f in $(cd v2 && ls */*.dita); do [ -f v1/$f ] && cmp -s v1/$f v2/$f || up v2 $f; done
for f in $(cd v1 && ls */*.dita); do [ -f v2/$f ] || curl -s -o /dev/null -u $AUTH -X DELETE $A$ROOT/$f; done
sleep 10
up v2 $MAP
wait_for $MAP 'keys="help-center"'
wait_for id-missing/install.dita 'id="start-installer"'
save_map
sleep 5
echo "done. Open $ROOT/$MAP and run Health check (Broken links, and Schematron with $ROOT/schematron/rules.sch)."
echo "What a right answer is: harbor-full/expected.json"
