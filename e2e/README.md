# End-to-end tests

    ./run.sh                          # headless
    ./run.sh --headed --slowmo 700    # watch it click and type
    ./run.sh --pdb                    # pause at the first failure

Uses its own database (`smart_library_test`, recreated on each run) and ports 8001 and 3001.
Stop your own `npm run dev` first. Videos, failure screenshots and server logs are in `results/`.
