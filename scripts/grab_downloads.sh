#!/usr/bin/env bash
# grab_downloads.sh
# Helper script to copy the latest downloaded finance export files from the
# Windows Downloads folder into the local ``exports/inbox`` directory.
#
# Usage: ./scripts/grab_downloads.sh

# Adjust this to the actual Windows Downloads path mounted in WSL.
# Override with the WIN_DOWNLOADS environment variable, e.g.:
#   WIN_DOWNLOADS=/mnt/c/Users/<your-user>/Downloads ./scripts/grab_downloads.sh
: \"${WIN_DOWNLOADS:=/mnt/c/Users/<windows-username>/Downloads}\"

# Destination folder (must exist)
DEST_DIR=\"$(pwd)/exports/inbox\"

# Create destination if missing
mkdir -p \"$DEST_DIR\"

# Find the most recent files that match the expected prefixes
for prefix in ing_ ibkr_ revolut_ finpension_ mapfre_; do
    latest=$(find \"$WIN_DOWNLOADS\" -maxdepth 1 -type f -name \"${prefix}*\" -printf \"%T@ %p\\n\" | sort -k1nr | head -n1 | cut -d' ' -f2-)
    if [[ -n \"$latest\" ]]; then
        cp \"$latest\" \"$DEST_DIR/\"
        echo \"Copied $(basename \"$latest\") to inbox\"
    else
        echo \"No new files found for prefix $prefix\"
    fi
done