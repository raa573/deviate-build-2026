#!/bin/sh
# Publish the Food Scout website to Vercel.
# The engine lives in ../scout.py and the checked fees in ../../deviate/plan.json.
# This copies both next to the web function first.
set -e
cd "$(dirname "$0")"
cp ../scout.py api/_scout.py
cp ../../deviate/plan.json api/_plan.json
vercel deploy --prod --yes
