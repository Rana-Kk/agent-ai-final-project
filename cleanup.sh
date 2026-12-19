#!/usr/bin/env bash
# Removes leftover files from the early prototype and tidies the tests.
# Run from the project folder:  bash cleanup.sh
set -e

cd "$(dirname "$0")"

if [ ! -f app.py ]; then
    echo "app.py not found. Run this script from the project folder."
    exit 1
fi

# Old manual scripts (they call the live APIs with a hard-coded
# repository), the old command-line prototype and the files only they
# used. Everything they did is now covered by the tests in tests/.
DELETE=(
    agentaifinal.py
    repository_data.json
    services/evaluation_service.py
    test_client.py
    test_criteria_service.py
    test_evaluation_service.py
    test_file_filter.py
    test_full_evaluation.py
    test_repository.py
    test_requirement_service.py
    test_review_service.py
    tests/test_github.py
)

echo "These files will be DELETED:"
for file in "${DELETE[@]}"; do
    if [ -e "$file" ]; then
        echo "  $file"
    fi
done

echo
echo "These files will be MOVED:"
echo "  test_workflow.py -> tests/test_workflow.py"
echo "  test_gemini.py   -> scripts/check_gemini.py"
echo
echo "Also: agents/__init__.py is emptied (it holds an old duplicate of"
echo "requirement_agent), pydantic and httpx are added to requirements.txt"
echo "if missing, and __pycache__ / .pytest_cache folders are removed."
echo

read -p "Continue? (y/N) " answer

case "$answer" in
    y|Y) ;;
    *) echo "Nothing was changed."; exit 0 ;;
esac

for file in "${DELETE[@]}"; do
    if [ -e "$file" ]; then
        rm -- "$file"
    fi
done

if [ -e test_workflow.py ]; then
    mv test_workflow.py tests/test_workflow.py
fi

if [ -e test_gemini.py ]; then
    mkdir -p scripts
    mv test_gemini.py scripts/check_gemini.py
fi

: > agents/__init__.py

for package in pydantic httpx; do
    if ! grep -qi "^${package}" requirements.txt; then
        # make sure the last line ends with a newline first
        if [ -n "$(tail -c1 requirements.txt)" ]; then
            echo >> requirements.txt
        fi
        echo "$package" >> requirements.txt
    fi
done

find . -path ./venv -prune -o -type d -name __pycache__ -print |
    while IFS= read -r folder; do rm -rf "$folder"; done
rm -rf .pytest_cache

echo
echo "Done. Check with:  python -m pytest tests -q"
