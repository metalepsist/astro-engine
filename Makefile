# 한 줄 설치: make setup   (uv 가 있으면 uv, 없으면 python3 -m venv + pip)
PYTHON ?= python3
VENV   ?= .venv
BIN     = $(VENV)/bin

.PHONY: setup test lint run mcp api smoke clean

setup:
	@if command -v uv >/dev/null 2>&1; then \
		uv venv $(VENV) --python ">=3.10" && uv pip install --python $(BIN)/python -e ".[mcp,api,dev]"; \
	else \
		$(PYTHON) -m venv $(VENV) && $(BIN)/pip install -q -e ".[mcp,api,dev]"; \
	fi
	@echo "ready: $(BIN)/astro-engine, $(BIN)/astro-engine-mcp, $(BIN)/astro-engine-api"

test:
	$(BIN)/python -m pytest

lint:
	$(BIN)/ruff format --check src tests examples
	$(BIN)/ruff check src tests examples
	$(BIN)/mypy

run:            ## 예시 입력(2000-01-01 서울)으로 출생 차트 계산
	$(BIN)/astro-engine --file examples/seoul_2000-01-01.json

mcp:            ## MCP 서버 (stdio)
	$(BIN)/astro-engine-mcp

api:            ## REST 서버 (http://localhost:8000/docs)
	$(BIN)/astro-engine-api

smoke:          ## MCP 서버에 initialize → tools/list → tools/call 를 보내 결과 출력
	$(BIN)/python examples/mcp_smoke.py

clean:
	rm -rf $(VENV) build dist src/*.egg-info .pytest_cache .mypy_cache .ruff_cache
