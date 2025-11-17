.PHONY: help sync test check format

# Variables
PYTHON := uv run python
UV := uv
DOCKER_IMAGE := 3dbag-runner
DOCKER_TAG := latest
SRC_DIR := src
TEST_DIR := tests

# Default target
help:
	@echo "Available targets:"
	@echo "  sync          Install dependencies using uv"
	@echo "  test          Run tests with coverage report"
	@echo "  check         Check formatting of all files"
	@echo "  format        Autoformat all files"

# Package management
sync:
	$(UV) sync --group dev

# Testing

test:
	PYTHONPATH=$(SRC_DIR) $(UV) run pytest $(TEST_DIR) --cov=$(SRC_DIR) --cov-report=html --cov-report=term-missing --cov-report=xml -v

# Code quality
check:
	@echo "Run flake8"
	$(UV) run flake8 $(SRC_DIR) $(TEST_DIR)

	@echo "Run mypy"
	$(UV) run mypy $(SRC_DIR)
	$(UV) run mypy $(TEST_DIR)

format:
	$(UV) run autoflake --remove-all-unused-imports --recursive --remove-unused-variables --in-place $(SRC_DIR) $(TEST_DIR)
	$(UV) run autopep8 --in-place --aggressive --max-line-length=9999 --recursive $(SRC_DIR) $(TEST_DIR)

