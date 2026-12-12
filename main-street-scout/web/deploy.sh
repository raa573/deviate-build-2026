#!/bin/sh
# Publish the Food Scout website to Vercel.
# The engine lives in ../scout.py and the checked fees in ../../deviate/plan.json.
# This copies both next to the web function first, plus the About page and team photos
# from ../../deviate/static so both sites show the same one.
set -e
cd "$(dirname "$0")"
cp ../scout.py api/_scout.py
cp ../../deviate/plan.json api/_plan.json
cp ../../deviate/static/about.html about.html
mkdir -p static && rm -rf static/team && cp -R ../../deviate/static/team static/team
vercel deploy --prod --yes
