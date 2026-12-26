#!/bin/sh
# 예시 입력으로 출생 차트를 계산합니다. 설치 없이 표준 라이브러리만으로 동작합니다.
#   ./examples/run.sh                 # 2000-01-01 서울, 출생 시각 모름
#   ./examples/run.sh my_input.json   # 다른 입력
cd "$(dirname "$0")/.." || exit 1
PYTHONPATH=src exec python3 -m astro_engine --file "${1:-examples/seoul_2000-01-01.json}"
