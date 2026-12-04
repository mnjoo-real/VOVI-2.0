#!/bin/sh
# 공모전 첨부용 요약 기술설계서: md -> docx/html -> PDF (~/Downloads)
#   NODE_PATH=<docx node_modules> sh doctorsign/brief/build.sh
set -e
cd "$(dirname "$0")"
node ../build_doc.js 닥터SIGN_기술설계서_요약.md
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless --no-pdf-header-footer \
  --print-to-pdf="$HOME/Downloads/닥터SIGN_기술설계서.pdf" "file://$PWD/닥터SIGN_기술설계서_요약.html" 2>/dev/null
